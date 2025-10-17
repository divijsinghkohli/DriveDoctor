"""
Redis client utilities for caching and session management
"""

import asyncio
import logging
import json
from typing import Optional, Any, Dict, List
import redis.asyncio as redis

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis client for caching and session management"""
    
    def __init__(self, connection_string: str = "redis://localhost:6379"):
        self.connection_string = connection_string
        self.client: Optional[redis.Redis] = None
    
    async def connect(self) -> None:
        """Connect to Redis"""
        try:
            self.client = redis.from_url(
                self.connection_string,
                encoding="utf-8",
                decode_responses=True
            )
            # Test connection
            await self.client.ping()
            logger.info("Redis connection established")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    async def close(self) -> None:
        """Close Redis connection"""
        if self.client:
            await self.client.close()
            logger.info("Redis connection closed")
    
    async def get(self, key: str) -> Optional[str]:
        """Get value from Redis"""
        try:
            if not self.client:
                await self.connect()
            return await self.client.get(key)
        except Exception as e:
            logger.error(f"Redis GET failed for key {key}: {e}")
            return None
    
    async def set(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        """Set value in Redis"""
        try:
            if not self.client:
                await self.connect()
            
            if ttl:
                await self.client.setex(key, ttl, value)
            else:
                await self.client.set(key, value)
            return True
        except Exception as e:
            logger.error(f"Redis SET failed for key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from Redis"""
        try:
            if not self.client:
                await self.connect()
            
            result = await self.client.delete(key)
            return result > 0
        except Exception as e:
            logger.error(f"Redis DELETE failed for key {key}: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in Redis"""
        try:
            if not self.client:
                await self.connect()
            
            result = await self.client.exists(key)
            return result > 0
        except Exception as e:
            logger.error(f"Redis EXISTS failed for key {key}: {e}")
            return False
    
    async def expire(self, key: str, ttl: int) -> bool:
        """Set expiration for key"""
        try:
            if not self.client:
                await self.connect()
            
            result = await self.client.expire(key, ttl)
            return result
        except Exception as e:
            logger.error(f"Redis EXPIRE failed for key {key}: {e}")
            return False
    
    async def get_json(self, key: str) -> Optional[Dict[str, Any]]:
        """Get JSON value from Redis"""
        try:
            value = await self.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Redis GET JSON failed for key {key}: {e}")
            return None
    
    async def set_json(self, key: str, value: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Set JSON value in Redis"""
        try:
            json_value = json.dumps(value)
            return await self.set(key, json_value, ttl)
        except Exception as e:
            logger.error(f"Redis SET JSON failed for key {key}: {e}")
            return False
    
    async def lpush(self, key: str, value: str) -> bool:
        """Push value to list"""
        try:
            if not self.client:
                await self.connect()
            
            await self.client.lpush(key, value)
            return True
        except Exception as e:
            logger.error(f"Redis LPUSH failed for key {key}: {e}")
            return False
    
    async def rpop(self, key: str) -> Optional[str]:
        """Pop value from list"""
        try:
            if not self.client:
                await self.connect()
            
            return await self.client.rpop(key)
        except Exception as e:
            logger.error(f"Redis RPOP failed for key {key}: {e}")
            return None
    
    async def lrange(self, key: str, start: int = 0, end: int = -1) -> List[str]:
        """Get range from list"""
        try:
            if not self.client:
                await self.connect()
            
            return await self.client.lrange(key, start, end)
        except Exception as e:
            logger.error(f"Redis LRANGE failed for key {key}: {e}")
            return []
    
    async def hget(self, key: str, field: str) -> Optional[str]:
        """Get hash field value"""
        try:
            if not self.client:
                await self.connect()
            
            return await self.client.hget(key, field)
        except Exception as e:
            logger.error(f"Redis HGET failed for key {key}: {e}")
            return None
    
    async def hset(self, key: str, field: str, value: str) -> bool:
        """Set hash field value"""
        try:
            if not self.client:
                await self.connect()
            
            await self.client.hset(key, field, value)
            return True
        except Exception as e:
            logger.error(f"Redis HSET failed for key {key}: {e}")
            return False
    
    async def hgetall(self, key: str) -> Dict[str, str]:
        """Get all hash fields"""
        try:
            if not self.client:
                await self.connect()
            
            return await self.client.hgetall(key)
        except Exception as e:
            logger.error(f"Redis HGETALL failed for key {key}: {e}")
            return {}
    
    async def sadd(self, key: str, value: str) -> bool:
        """Add value to set"""
        try:
            if not self.client:
                await self.connect()
            
            await self.client.sadd(key, value)
            return True
        except Exception as e:
            logger.error(f"Redis SADD failed for key {key}: {e}")
            return False
    
    async def smembers(self, key: str) -> List[str]:
        """Get set members"""
        try:
            if not self.client:
                await self.connect()
            
            return list(await self.client.smembers(key))
        except Exception as e:
            logger.error(f"Redis SMEMBERS failed for key {key}: {e}")
            return []
    
    async def srem(self, key: str, value: str) -> bool:
        """Remove value from set"""
        try:
            if not self.client:
                await self.connect()
            
            result = await self.client.srem(key, value)
            return result > 0
        except Exception as e:
            logger.error(f"Redis SREM failed for key {key}: {e}")
            return False
    
    async def incr(self, key: str) -> int:
        """Increment counter"""
        try:
            if not self.client:
                await self.connect()
            
            return await self.client.incr(key)
        except Exception as e:
            logger.error(f"Redis INCR failed for key {key}: {e}")
            return 0
    
    async def decr(self, key: str) -> int:
        """Decrement counter"""
        try:
            if not self.client:
                await self.connect()
            
            return await self.client.decr(key)
        except Exception as e:
            logger.error(f"Redis DECR failed for key {key}: {e}")
            return 0
    
    async def flushdb(self) -> bool:
        """Flush database"""
        try:
            if not self.client:
                await self.connect()
            
            await self.client.flushdb()
            return True
        except Exception as e:
            logger.error(f"Redis FLUSHDB failed: {e}")
            return False
    
    async def info(self) -> Dict[str, Any]:
        """Get Redis info"""
        try:
            if not self.client:
                await self.connect()
            
            info = await self.client.info()
            return info
        except Exception as e:
            logger.error(f"Redis INFO failed: {e}")
            return {}


# Global Redis client instance
_redis_client: Optional[RedisClient] = None


async def get_redis_client() -> RedisClient:
    """Get Redis client instance"""
    global _redis_client
    
    if _redis_client is None:
        _redis_client = RedisClient()
        await _redis_client.connect()
    
    return _redis_client
