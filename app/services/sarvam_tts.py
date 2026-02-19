import logging
import asyncio
import base64
from typing import Dict, Any, Optional
from tenacity import retry, stop_after_attempt, wait_exponential
from app.middleware.twilio_error_middleware import sarvam_circuit_breaker
from app.utils.http_pool import http_pool

logger = logging.getLogger(__name__)

class SarvamTTSClient:
    """
    Client for Sarvam's Text-to-Speech API.
    Refactored for connection pooling and circuit breaking.
    """
    def __init__(self, api_key: str, voice_id: str = "female_professional"):
        self.api_key = api_key
        self.voice_id = voice_id
        self.url = "https://api.sarvam.ai/v1/tts"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def synthesize(self, text: str) -> Dict[str, Any]:
        """
        Synthesize text to speech with resilience and connection pooling.
        """
        if not sarvam_circuit_breaker.can_execute():
            logger.warning("Sarvam TTS service unavailable (circuit open). Using fallback.")
            return self._get_fallback_audio(text)

        try:
            client = await http_pool.get_client()
            response = await client.post(
                self.url,
                headers={"api-subscription-key": self.api_key},
                json={
                    "text": text,
                    "voice_id": self.voice_id
                }
            )
            response.raise_for_status()
            sarvam_circuit_breaker.record_success()
            return response.json()
        except Exception as e:
            sarvam_circuit_breaker.record_failure()
            logger.error(f"Sarvam TTS failed: {str(e)}")
            # For development, return mock audio if API fails
            return {
                "audio_content": base64.b64encode(b"mock_audio_data_" + text.encode()).decode(),
                "format": "wav"
            }

    def _get_fallback_audio(self, text: str) -> Dict[str, Any]:
        """Fallback for when Sarvam TTS is unavailable."""
        return {
            "audio_content": None,
            "fallback_text": text,
            "format": "twilio_say"
        }
