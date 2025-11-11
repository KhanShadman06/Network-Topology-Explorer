import redis
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis client singleton"""
    
    def __init__(self):
        self._client = None
    
    def get_client(self) -> redis.Redis:
        """Get Redis client instance"""
        if self._client is None:
            try:
                self._client = redis.from_url(
                    settings.REDIS_URL,
                    decode_responses=True,
                    socket_timeout=5,
                    socket_connect_timeout=5,
                    health_check_interval=30
                )
                self._client.ping()
                logger.info("Redis client connected successfully")
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {str(e)}")
                raise
        return self._client
    
    def ping(self) -> bool:
        """Check Redis connection"""
        try:
            return self.get_client().ping()
        except Exception:
            return False


# Global Redis client instance
redis_client_instance = RedisClient()
redis_client = redis_client_instance.get_client()
