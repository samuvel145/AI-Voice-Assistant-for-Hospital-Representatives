import redis.asyncio as redis
from app.config import settings
from app.utils.logging_config import get_logger

logger = get_logger(__name__)

class RedisService:
    """
    Redis service for session storage and data caching.
    """
    def __init__(self):
        self.client = None
        self.redis_url = f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}" if hasattr(settings, 'REDIS_HOST') else "redis://localhost:6379"

    async def connect(self):
        if not self.client:
            try:
                self.client = redis.from_url(self.redis_url, decode_responses=True)
                await self.client.ping()
                logger.info("Connected to Redis")
            except Exception as e:
                logger.error("Failed to connect to Redis", error=str(e))
                self.client = None

    async def get(self, key: str):
        if not self.client: await self.connect()
        if self.client:
            return await self.client.get(key)
        return None

    async def set(self, key: str, value: str, expire: int = 3600):
        if not self.client: await self.connect()
        if self.client:
            await self.client.set(key, value, ex=expire)

    async def delete(self, key: str):
        if not self.client: await self.connect()
        if self.client:
            await self.client.delete(key)

redis_service = RedisService()
