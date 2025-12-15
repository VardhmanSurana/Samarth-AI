"""
Session storage with Redis support
"""
import json
import pickle
from typing import Optional, Dict
from abc import ABC, abstractmethod
from utils.session_memory import SessionMemory
from config import settings
import logging

logger = logging.getLogger(__name__)


class SessionStore(ABC):
    """Abstract base class for session storage"""
    
    @abstractmethod
    def get(self, session_id: str) -> Optional[SessionMemory]:
        """Get session by ID"""
        pass
    
    @abstractmethod
    def set(self, session_id: str, session: SessionMemory) -> None:
        """Store session"""
        pass
    
    @abstractmethod
    def delete(self, session_id: str) -> bool:
        """Delete session"""
        pass
    
    @abstractmethod
    def list_all(self) -> Dict[str, SessionMemory]:
        """List all sessions"""
        pass
    
    @abstractmethod
    def clear(self) -> int:
        """Clear all sessions"""
        pass


class MemorySessionStore(SessionStore):
    """In-memory session storage (for development)"""
    
    def __init__(self):
        self._sessions: Dict[str, SessionMemory] = {}
    
    def get(self, session_id: str) -> Optional[SessionMemory]:
        return self._sessions.get(session_id)
    
    def set(self, session_id: str, session: SessionMemory) -> None:
        self._sessions[session_id] = session
    
    def delete(self, session_id: str) -> bool:
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False
    
    def list_all(self) -> Dict[str, SessionMemory]:
        return self._sessions.copy()
    
    def clear(self) -> int:
        count = len(self._sessions)
        self._sessions.clear()
        return count


class RedisSessionStore(SessionStore):
    """Redis-based session storage (for production)"""
    
    def __init__(self, redis_url: str, ttl: int = 3600):
        try:
            import redis
            self.redis_client = redis.from_url(redis_url, decode_responses=False)
            self.ttl = ttl
            # Test connection
            self.redis_client.ping()
            logger.info(f"Connected to Redis at {redis_url}")
        except ImportError:
            logger.error("Redis package not installed. Install with: pip install redis")
            raise
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    def _key(self, session_id: str) -> str:
        """Generate Redis key for session"""
        return f"session:{session_id}"
    
    def get(self, session_id: str) -> Optional[SessionMemory]:
        try:
            data = self.redis_client.get(self._key(session_id))
            if data:
                return pickle.loads(data)
            return None
        except Exception as e:
            logger.error(f"Error getting session {session_id}: {e}")
            return None
    
    def set(self, session_id: str, session: SessionMemory) -> None:
        try:
            data = pickle.dumps(session)
            self.redis_client.setex(self._key(session_id), self.ttl, data)
        except Exception as e:
            logger.error(f"Error setting session {session_id}: {e}")
            raise
    
    def delete(self, session_id: str) -> bool:
        try:
            result = self.redis_client.delete(self._key(session_id))
            return result > 0
        except Exception as e:
            logger.error(f"Error deleting session {session_id}: {e}")
            return False
    
    def list_all(self) -> Dict[str, SessionMemory]:
        try:
            sessions = {}
            for key in self.redis_client.scan_iter(match="session:*"):
                session_id = key.decode('utf-8').replace("session:", "")
                session = self.get(session_id)
                if session:
                    sessions[session_id] = session
            return sessions
        except Exception as e:
            logger.error(f"Error listing sessions: {e}")
            return {}
    
    def clear(self) -> int:
        try:
            keys = list(self.redis_client.scan_iter(match="session:*"))
            if keys:
                return self.redis_client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Error clearing sessions: {e}")
            return 0


def get_session_store() -> SessionStore:
    """
    Factory function to get appropriate session store based on configuration
    """
    if settings.session_backend == "redis":
        try:
            return RedisSessionStore(settings.redis_url, settings.session_ttl)
        except Exception as e:
            logger.warning(f"Failed to initialize Redis, falling back to memory store: {e}")
            return MemorySessionStore()
    else:
        return MemorySessionStore()
