import logging
import asyncio
import json
from datetime import datetime
from typing import Dict, Optional, Any
from app.models.session import Session

logger = logging.getLogger(__name__)

from app.services.redis_service import redis_service

class SessionManager:
    """
    Manages call sessions with Redis backing for distributed scalability.
    """
    def __init__(self):
        self.sessions: Dict[str, Session] = {}
        self.lock = asyncio.Lock()

    async def create_session(self, call_sid: str, phone_number: str) -> Session:
        """
        Initialize and store a new session in Redis and local memory.
        """
        async with self.lock:
            session = Session(call_id=call_sid, phone_number=phone_number)
            self.sessions[call_sid] = session
            # Persist to Redis
            await redis_service.set(f"session:{call_sid}", session.model_dump_json(), expire=1800)
            logger.info(f"Session created: {call_sid}")
            return session

    async def get_session(self, call_sid: str) -> Optional[Session]:
        """
        Retrieve session from memory or Redis.
        """
        # async with self.lock: # Lock might be too aggressive for reads if we trust atomic redis
        # Check memory first
        if call_sid in self.sessions:
            logger.debug(f"[Memory] Hit for {call_sid}")
            return self.sessions[call_sid]
        
        # Fallback to Redis
        try:
            data = await redis_service.get(f"session:{call_sid}")
            if data:
                logger.debug(f"[Redis] Hit for {call_sid}")
                session_data = json.loads(data)
                session = Session(**session_data)
                # Re-populate memory cache
                self.sessions[call_sid] = session
                return session
        except Exception as e:
            logger.error(f"Redis error getting session {call_sid}: {e}")
            
        logger.debug(f"[Session] Miss for {call_sid}")
        return None

    async def update_session(self, call_sid: str, **kwargs) -> Optional[Session]:
        """
        Update session attributes dynamically and sync to Redis.
        """
        async with self.lock:
            session = self.sessions.get(call_sid)
            if session:
                for key, value in kwargs.items():
                    if hasattr(session, key):
                        setattr(session, key, value)
                session.update_activity()
                # Sync to Redis
                await redis_service.set(f"session:{call_sid}", session.model_dump_json(), expire=1800)
                logger.debug(f"Session updated: {call_sid}")
                return session
            return None

    async def update_last_activity(self, call_sid: str):
        """
        Manually update the last activity timestamp.
        """
        async with self.lock:
            session = self.sessions.get(call_sid)
            if session:
                session.update_activity()

    async def destroy_session(self, call_sid: str):
        """
        Remove a session from memory and Redis.
        """
        async with self.lock:
            if call_sid in self.sessions:
                del self.sessions[call_sid]
            # Always try to delete from Redis
            await redis_service.delete(f"session:{call_sid}")
            logger.info(f"Session destroyed: {call_sid}")

    async def cleanup_stale_sessions(self, timeout_seconds: int = 300):
        """
        Remove sessions that have been inactive for longer than timeout_seconds.
        """
        async with self.lock:
            now = datetime.now()
            stale_ids = [
                cid for cid, session in self.sessions.items()
                if (now - session.last_activity).total_seconds() > timeout_seconds
            ]
            for cid in stale_ids:
                del self.sessions[cid]
                logger.info(f"Cleaned up stale session: {cid}")
            
            if stale_ids:
                logger.info(f"Total stale sessions cleaned: {len(stale_ids)}")

# Singleton instance
session_manager = SessionManager()
