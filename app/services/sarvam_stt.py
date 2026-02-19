import logging
import asyncio
import base64
from typing import AsyncGenerator, Dict, Any, Optional
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
from app.middleware.twilio_error_middleware import sarvam_circuit_breaker
from app.utils.http_pool import http_pool

logger = logging.getLogger(__name__)

class SarvamSTTClient:
    """
    Client for Sarvam's Speech-to-Text API.
    Refactored to use global connection pooling and circuit breaking.
    """
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.url = "https://api.sarvam.ai/speech-to-text"
        self.headers = {"api-subscription-key": self.api_key}

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def transcribe(self, audio_content_b64: str) -> Dict[str, Any]:
        """
        Transcribe audio with resilience and connection pooling.
        """
        if not sarvam_circuit_breaker.can_execute():
            logger.warning("Sarvam STT circuit breaker open. Returning fallback.")
            return {"transcript": "", "confidence": 0.0, "error": "circuit_breaker_open"}

        try:
            client = await http_pool.get_client()
            response = await client.post(
                self.url,
                headers=self.headers,
                json={"audio_content": audio_content_b64}
            )
            response.raise_for_status()
            sarvam_circuit_breaker.record_success()
            return response.json()
        except Exception as e:
            sarvam_circuit_breaker.record_failure()
            logger.error(f"STT transcription failed: {str(e)}")
            raise

    async def stream_transcribe(self, audio_generator: AsyncGenerator[str, None]) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream transcription from an audio generator.
        Currently mocked for development.
        """
        if not sarvam_circuit_breaker.can_execute():
            yield {"transcript": "", "is_final": True, "error": "circuit_breaker_open"}
            return

        try:
            async for chunk in audio_generator:
                await asyncio.sleep(0.2)
                yield {
                    "transcript": "i would like to",
                    "is_final": False,
                    "confidence": 0.8
                }
            
            sarvam_circuit_breaker.record_success()
            yield {
                "transcript": "i would like to book an appointment",
                "is_final": True,
                "confidence": 0.95
            }
        except Exception as e:
            sarvam_circuit_breaker.record_failure()
            logger.error(f"STT streaming transcription failed: {str(e)}")
            yield {"transcript": "", "is_final": True, "error": str(e)}
