import logging
import time
from typing import Dict, Any, Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from twilio.twiml.voice_response import VoiceResponse

logger = logging.getLogger(__name__)

class TwilioError(Exception):
    """Base class for Twilio-related errors."""
    def __init__(self, message: str, call_sid: Optional[str] = None):
        super().__init__(message)
        self.call_sid = call_sid

class TwilioWebhookError(TwilioError):
    """Raised when a Twilio webhook fails to process."""
    pass

class MediaStreamError(TwilioError):
    """Raised when the WebSocket media stream encounters a failure."""
    pass

class AudioProcessingError(TwilioError):
    """Raised when audio conversion or VAD fails."""
    pass

class CircuitBreaker:
    """A simple circuit breaker implementation."""
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 30):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failures = 0
        self.last_failure_time = 0
        self.state = "CLOSED" # CLOSED, OPEN, HALF-OPEN

    def record_failure(self):
        self.failures += 1
        self.last_failure_time = time.time()
        if self.failures >= self.failure_threshold:
            self.state = "OPEN"
            logger.warning("Circuit breaker opened due to multiple failures.")

    def record_success(self):
        self.failures = 0
        self.state = "CLOSED"

    def can_execute(self) -> bool:
        if self.state == "CLOSED":
            return True
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "HALF-OPEN"
                return True
            return False
        if self.state == "HALF-OPEN":
            return True
        return False

# Circuit Breakers for different services
sarvam_circuit_breaker = CircuitBreaker()

async def twilio_exception_handler(request: Request, exc: Exception) -> Response:
    """
    Global exception handler for Twilio-related errors.
    Returns TwiML instead of JSON.
    """
    call_sid = getattr(exc, "call_sid", "unknown")
    logger.error(f"Twilio error encountered for call {call_sid}: {str(exc)}", exc_info=True)

    response = VoiceResponse()
    
    if isinstance(exc, MediaStreamError):
        # Graceful degradation for stream failure: Fallback to Gather
        response.say("I'm having some trouble with our high-quality connection. Let me switch to a standard line.")
        response.gather(input="speech", action="/twilio/gather", speech_timeout="auto")
    elif isinstance(exc, TwilioWebhookError):
        response.say("I apologize, but I'm having trouble processing your request right now. Please try calling back in a few minutes.")
        response.hangup()
    else:
        # Generic professional apology
        response.say("I'm sorry, I've encountered an unexpected issue. One of our human assistants will be notified. Thank you for your patience.")
        response.hangup()

    return Response(content=str(response), media_type="application/xml")

class TwilioErrorMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except TwilioError as e:
            return await twilio_exception_handler(request, e)
        except Exception as e:
            # Check if this is a Twilio route
            if "/twilio/" in request.url.path:
                return await twilio_exception_handler(request, e)
            raise e
