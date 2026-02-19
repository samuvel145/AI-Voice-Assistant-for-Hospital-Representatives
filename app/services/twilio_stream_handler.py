import json
import time
import base64
import asyncio
import audioop
from typing import Optional, Dict, Any
from fastapi import WebSocket
from app.services.session_manager import session_manager
from app.services.conversation_handler import conversation_handler
from app.services.sarvam_stt import SarvamSTTClient
from app.services.sarvam_tts import SarvamTTSClient
from app.config import settings
from app.utils.logging_config import get_logger, metrics

logger = get_logger(__name__)

class TwilioStreamHandler:
    """
    WebSocket handler for real-time Twilio media streams.
    Handles start, media, and stop events.
    Now with structured logging and metrics tracking.
    """
    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
        self.stream_sid: Optional[str] = None
        self.call_sid: Optional[str] = None
        self.audio_buffer = bytearray()
        self.buffer_threshold = 2000 # ~125ms of audio
        
        # Clients (using singletons or new instances as needed)
        self.stt_client = SarvamSTTClient(api_key=settings.SARVAM_API_KEY)
        self.logger = logger.bind() # Base logger
        self.tts_client = SarvamTTSClient(api_key=settings.SARVAM_API_KEY)
        self.handler = conversation_handler

    async def handle_stream(self):
        """Main loop for WebSocket stream."""
        await self.websocket.accept()
        self.logger.info("WebSocket connection accepted.")
        metrics.active_calls.inc()

        try:
            while True:
                message = await self.websocket.receive_text()
                packet = json.loads(message)
                event = packet.get("event")

                if event == "connected":
                    self.logger.info("Twilio stream connected.")
                elif event == "start":
                    await self.on_start(packet["start"])
                elif event == "media":
                    await self.on_media(packet["media"])
                elif event == "stop":
                    self.logger.info("Twilio stream stopped.")
                    break
        except WebSocketDisconnect:
            self.logger.info("WebSocket disconnected.")
        except Exception as e:
            self.logger.error("Error in stream handler", error=str(e))
        finally:
            metrics.active_calls.dec()
            await self.handler.handle_twilio_call_end(self.call_sid, "websocket_close")

    async def on_start(self, start_data: Dict[str, Any]):
        """Handle the start event from Twilio."""
        self.call_sid = start_data["callSid"]
        self.stream_sid = start_data["streamSid"]
        self.logger = self.logger.bind(call_sid=self.call_sid, stream_sid=self.stream_sid)
        self.logger.info("Streaming started")
        metrics.total_calls.labels(status="started").inc()

    async def on_media(self, media_data: Dict[str, Any]):
        """Handle incoming media chunks."""
        # Record raw payload size for metrics
        payload_b64 = media_data["payload"]
        metrics.stream_bytes.inc(len(payload_b64))

        # 1. Decode mulaw from Twilio
        payload = base64.b64decode(payload_b64)
        
        # 2. Convert to linear PCM for processing (mock or real)
        pcm_data = audioop.ulaw2lin(payload, 2)
        self.audio_buffer.extend(pcm_data)
        
        # Process buffer if it exceeds threshold
        if len(self.audio_buffer) >= self.buffer_threshold:
            buffer_to_process = bytes(self.audio_buffer)
            self.audio_buffer = bytearray()
            
            # 1. Transcription (Using mock or real Sarvam STT)
            start_time = time.time()
            stt_result = await self.stt_client.transcribe(base64.b64encode(buffer_to_process).decode())
            transcript = stt_result.get("transcript", "")
            is_final = stt_result.get("is_final", True) 
            
            if transcript:
                self.logger.info("Transcript received", transcript=transcript, is_final=is_final)
                
                # 2. Process through conversation logic
                ai_response_text = await self.handler.process_stream_transcript(
                    self.call_sid, transcript, is_final
                )
                
                if ai_response_text:
                    latency = time.time() - start_time
                    metrics.response_latency.observe(latency)
                    self.logger.info("AI response generated", latency=latency)
                    # 3. Generate and send response audio (Mocked)
                    tts_result = await self.tts_client.synthesize(ai_response_text)
                    
                    # 4. Send back to Twilio
                    audio_payload = tts_result.get("audio_content")
                    if audio_payload:
                        await self.send_audio(base64.b64decode(audio_payload))


    async def on_stop(self, data: Dict[str, Any]):
        logger.info(f"Stream stopped for CallSid {self.call_sid}")

    async def send_audio(self, pcm_data: bytes):
        """Encode PCM audio to mulaw and send it back to Twilio."""
        if not self.stream_sid:
            return

        mulaw_data = self.pcm_to_mulaw(pcm_data)
        base64_payload = base64.b64encode(mulaw_data).decode()

        message = {
            "event": "media",
            "streamSid": self.stream_sid,
            "media": {
                "payload": base64_payload
            }
        }
        await self.websocket.send_text(json.dumps(message))

    # Audio conversion utilities
    def mulaw_to_pcm(self, mulaw_data: bytes) -> bytes:
        """Decode G.711 mulaw to 16-bit linear PCM."""
        return audioop.ulaw2lin(mulaw_data, 2)

    def pcm_to_mulaw(self, pcm_data: bytes) -> bytes:
        """Encode 16-bit linear PCM to G.711 mulaw."""
        return audioop.lin2ulaw(pcm_data, 2)

    def resample_audio(self, audio_data: bytes, from_rate: int, to_rate: int) -> bytes:
        """Resample audio data (mono 16-bit PCM)."""
        state = None
        resampled, state = audioop.ratecv(audio_data, 2, 1, from_rate, to_rate, state)
        return resampled
