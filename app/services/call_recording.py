import logging
from datetime import datetime, timedelta
from typing import Optional
from app.config import settings

logger = logging.getLogger(__name__)

class CallRecordingService:
    """
    Manages optional Twilio call recording with privacy and consent logic.
    """
    def __init__(self):
        self.recordings = {} # In-memory map (CallSid -> Metadata)

    def should_record(self, consent_given: bool) -> bool:
        """Determines if recording should be active based on config and consent."""
        return settings.ENABLE_CALL_RECORDING and consent_given

    def track_recording(self, call_sid: str, recording_url: str):
        """Stores the recording URL and metadata for audit logging."""
        self.recordings[call_sid] = {
            "url": recording_url,
            "created_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(days=30),
            "status": "active"
        }
        logger.info(f"Recording tracked for {call_sid}: {recording_url}")
        # Note: In a real system, this would be persisted to a database with encryption at rest.

    def cleanup_expired_recordings(self):
        """Auto-deletes reference to recordings older than 30 days."""
        now = datetime.now()
        expired = [sid for sid, meta in self.recordings.items() if meta["expires_at"] < now]
        for sid in expired:
            del self.recordings[sid]
            logger.info(f"Purged expired recording metadata for {sid}")

# Singleton
recording_service = CallRecordingService()
