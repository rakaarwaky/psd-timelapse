"""
Module: Lock_Distributed.py

Purpose:
    Redis-based Distributed Lock implementation.

Problem:
    In a multi-instance environment, certain tasks must not be run simultaneously to avoid race conditions or data inconsistency.

Solution:
    Uses Redis SET NX EX mechanism to acquire lock and Lua script for atomic and safe lock release (owner-only release).
"""
import time
import uuid
from contextlib import contextmanager
from typing import Optional
from redis import Redis
from src.infrastructure._01_platform._02_observability.Logger_Structured import Logger_Structured

class DistributedLock:
    """Distributed lock implementation using Redis"""
    
    def __init__(
        self, 
        redis_client: Redis, 
        lock_name: str, 
        timeout: int = 30,
        retry_interval: float = 0.1,
        max_retries: int = 30
    ):
        self.redis = redis_client
        self.lock_name = f"lock:{lock_name}"
        self.timeout = timeout
        self.retry_interval = retry_interval
        self.max_retries = max_retries
        self.lock_value = str(uuid.uuid4())
        self.logger = Logger_Structured(__name__)
    
    def acquire(self) -> bool:
        """Acquire distributed lock with retry mechanism"""
        for attempt in range(self.max_retries):
            if self.redis.set(
                self.lock_name, 
                self.lock_value, 
                nx=True, 
                ex=self.timeout
            ):
                self.logger.info(
                    f"Lock acquired successfully",
                    extra={
                        'lock_name': self.lock_name,
                        'lock_value': self.lock_value,
                        'attempt': attempt + 1,
                        'timeout': self.timeout
                    }
                )
                return True
            
            time.sleep(self.retry_interval)
        
        self.logger.warning(
            f"Failed to acquire lock after {self.max_retries} attempts",
            extra={
                'lock_name': self.lock_name,
                'max_retries': self.max_retries
            }
        )
        return False
    
    def release(self) -> bool:
        """Release distributed lock safely using Lua script"""
        lua_script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """
        
        result = self.redis.eval(lua_script, 1, self.lock_name, self.lock_value)
        if result:
            self.logger.info(
                f"Lock released successfully",
                extra={
                    'lock_name': self.lock_name,
                    'lock_value': self.lock_value
                }
            )
        else:
            self.logger.warning(
                f"Failed to release lock (lock expired or not owned)",
                extra={
                    'lock_name': self.lock_name,
                    'lock_value': self.lock_value
                }
            )
        
        return bool(result)
    
    @contextmanager
    def lock(self):
        """Context manager for distributed lock"""
        acquired = self.acquire()
        if not acquired:
            raise RuntimeError(f"Failed to acquire lock: {self.lock_name}")
        
        try:
            yield
        finally:
            self.release()


class LockManager:
    """Manager for distributed locks"""
    
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
        self.logger = Logger_Structured(__name__)
    
    @contextmanager
    def lock(
        self, 
        lock_name: str, 
        timeout: int = 30,
        retry_interval: float = 0.1,
        max_retries: int = 30
    ):
        """Context manager for distributed lock with simplified interface"""
        distributed_lock = DistributedLock(
            self.redis,
            lock_name,
            timeout,
            retry_interval,
            max_retries
        )
        
        with distributed_lock.lock():
            yield
