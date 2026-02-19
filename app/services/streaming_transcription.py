import logging
import asyncio
import base64
from typing import Dict, Any, Optional, Callable
from app.services.sarvam_stt import SarvamSTTClient
from app.services.audio_processor import AudioBuffer
from app.config import settings

logger = logging.getLogger(__name__)

class StreamingTranscriptionService:
    """
    Manages continuous, real-time transcription sessions for multiple calls.
    Orchestrates audio buffering, debouncing, and STT client interactions.
    """
    def __init__(self):
        self.stt_client = SarvamSTTClient(api_key=settings.SARVAM_API_KEY)
        # call_sid -> {buffer: AudioBuffer, last_transcript: str, transcription_task: Task}
        self.sessions: Dict[str, Dict[str, Any]] = {}

    async def start_transcription(self, call_sid: str):
        """Initialize a new transcription session for a call."""
        if call_sid not in self.sessions:
            self.sessions[call_sid] = {
                "buffer": AudioBuffer(sample_rate=8000), # Twilio default
                "last_transcript": "",
                "is_processing": False
            }
            logger.info(f"Transcription session started for {call_sid}")

    async def add_audio_chunk(self, call_sid: str, audio_bytes: bytes, on_transcript: Optional[Callable] = None):
        """
        Add raw audio data to the buffer.
        Processes if buffer hits the 500ms threshold (debounced).
        """
        if call_sid not in self.sessions:
            await self.start_transcription(call_sid)
        
        session = self.sessions[call_sid]
        session["buffer"].accumulate(audio_bytes)

        # Threshold check (e.g., 500ms is ~8000 bytes at 8k 16bit)
        if session["buffer"].get_buffer_duration() >= 0.5 and not session["is_processing"]:
            session["is_processing"] = True
            try:
                # Flush buffer for processing
                audio_payload = session["buffer"].flush()
                
                # Encode to base64 for Sarvam STT
                b64_audio = base64.b64encode(audio_payload).decode('utf-8')
                
                # Call Sarvam STT (mocked logic for streaming events)
                stt_result = await self.stt_client.transcribe(b64_audio)
                
                transcript = stt_result.get("transcript", "")
                is_final = stt_result.get("is_final", True) # Defaulting to true in mock

                if transcript and on_transcript:
                    # Execute callback for routing (interim or final)
                    await on_transcript(transcript, is_final)
                    
            except Exception as e:
                logger.error(f"Error in streaming transcription for {call_sid}: {str(e)}")
            finally:
                session["is_processing"] = False

    async def get_transcript(self, call_sid: str, is_final: bool = False) -> str:
        """Retrieve the latest stabilized transcript."""
        session = self.sessions.get(call_sid)
        if not session:
            return ""
        
        transcript = session["last_transcript"]
        if is_final:
            session["last_transcript"] = "" # Clear after final
            
        return transcript

    async def stop_transcription(self, call_sid: str):
        """Flush remaining audio and cleanup session."""
        if call_sid in self.sessions:
            session = self.sessions.pop(call_sid)
            # Final flush attempt
            remaining = session["buffer"].flush()
            if remaining and len(remaining) > 0:
                logger.debug(f"Flushed final {len(remaining)} bytes for {call_sid}")
            logger.info(f"Transcription session stopped for {call_sid}")

# Singleton instance
streaming_transcription_service = StreamingTranscriptionService()
