import logging
import asyncio
import re
from typing import List, Dict, Any, Optional
from tenacity import retry, stop_after_attempt, wait_exponential
from app.middleware.twilio_error_middleware import sarvam_circuit_breaker
from app.utils.http_pool import http_pool
from app.utils.mock_data import format_phone_number

logger = logging.getLogger(__name__)

class SarvamConversationClient:
    """
    Client for Sarvam's Conversation API.
    Refactored for pooling and high performance.
    """
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.url = "https://api.sarvam.ai/conversation"
        self.headers = {"api-subscription-key": self.api_key}

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def infer_intent(self, text: str, context: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Classify user intent with resilience and pooling.
        """
        if not sarvam_circuit_breaker.can_execute():
            return {"intent": "UNCLEAR", "confidence": 0.0, "error": "circuit_breaker_open"}

        try:
            client = await http_pool.get_client()
            response = await client.post(
                f"{self.url}/infer-intent",
                headers=self.headers,
                json={"text": text, "context": context}
            )
            response.raise_for_status()
            sarvam_circuit_breaker.record_success()
            return response.json()
        except Exception as e:
            sarvam_circuit_breaker.record_failure()
            logger.error(f"Intent inference failed: {str(e)}")
            return self._mock_infer_intent(text)

    def _mock_infer_intent(self, text: str) -> Dict[str, Any]:
        """Local fallback for intent inference."""
        text_lower = text.lower()
        if any(w in text_lower for w in ["book", "appointment"]): return {"intent": "BOOK_APPOINTMENT", "confidence": 0.9}
        if any(w in text_lower for w in ["cancel"]): return {"intent": "CANCEL_APPOINTMENT", "confidence": 0.9}
        return {"intent": "UNCLEAR", "confidence": 0.5}

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def extract_entities(self, text: str) -> Dict[str, Any]:
        """Extract entities (currently mocked)."""
        logger.info(f"Extracting entities: {text}")
        await asyncio.sleep(0.1)
        entities = {}
        if "tomorrow" in text.lower(): entities["date"] = "tomorrow"
        return entities

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def generate_response(self, context: List[Dict[str, str]], intent: str, entities: Dict[str, Any]) -> str:
        """Generate response (currently mocked)."""
        logger.info(f"Generating response for: {intent}")
        await asyncio.sleep(0.1)
        return "How can I help you with that?"
