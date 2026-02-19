import httpx
import asyncio
from typing import Optional

class HttpClientPool:
    """
    Global HTTP client pool to reuse TCP connections across services.
    """
    _instance: Optional[httpx.AsyncClient] = None
    _lock = asyncio.Lock()

    @classmethod
    async def get_client(cls) -> httpx.AsyncClient:
        if cls._instance is None:
            async with cls._lock:
                if cls._instance is None:
                    cls._instance = httpx.AsyncClient(
                        timeout=httpx.Timeout(30.0, connect=10.0),
                        limits=httpx.Limits(max_connections=100, max_keepalive_connections=20)
                    )
        return cls._instance

    @classmethod
    async def close_client(cls):
        if cls._instance:
            await cls._instance.aclose()
            cls._instance = None

http_pool = HttpClientPool()
