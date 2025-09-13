"""
Base connector class with retry and deduplication logic
"""
import hashlib
import time
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json

logger = logging.getLogger(__name__)

class ConnectorStatus(Enum):
    """Connector status enumeration"""
    IDLE = "idle"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    PROCESSING = "processing"
    ERROR = "error"
    DISCONNECTED = "disconnected"

class ConnectorError(Exception):
    """Base connector exception"""
    pass

class RetryableError(ConnectorError):
    """Exception that can be retried"""
    pass

class NonRetryableError(ConnectorError):
    """Exception that should not be retried"""
    pass

@dataclass
class RetryConfig:
    """Retry configuration"""
    max_attempts: int = 3
    initial_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True

@dataclass
class ConnectorMetrics:
    """Connector performance metrics"""
    total_processed: int = 0
    total_errors: int = 0
    total_duplicates: int = 0
    total_retries: int = 0
    processing_time: float = 0.0
    last_processed: Optional[str] = None
    last_error: Optional[str] = None

class BaseConnector(ABC):
    """
    Base connector class with common functionality
    """
    
    def __init__(self, source_config: Dict[str, Any], retry_config: Optional[RetryConfig] = None):
        self.source_config = source_config
        self.retry_config = retry_config or RetryConfig()
        self.status = ConnectorStatus.IDLE
        self.metrics = ConnectorMetrics()
        self.processed_hashes = set()  # Simple in-memory dedup cache
        self.max_cache_size = 10000  # Prevent memory issues
        
    @abstractmethod
    async def connect(self) -> bool:
        """Connect to the data source"""
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from the data source"""
        pass
    
    @abstractmethod
    async def fetch_data(self, **kwargs) -> List[Dict[str, Any]]:
        """Fetch data from the source"""
        pass
    
    @abstractmethod
    def validate_config(self) -> Tuple[bool, Optional[str]]:
        """Validate connector configuration"""
        pass
    
    def generate_content_hash(self, content: str, metadata: Dict[str, Any] = None) -> str:
        """
        Generate SHA-256 hash for content deduplication
        
        Args:
            content: Content to hash
            metadata: Additional metadata to include in hash
            
        Returns:
            SHA-256 hash string
        """
        hasher = hashlib.sha256()
        hasher.update(content.encode('utf-8'))
        
        if metadata:
            # Include relevant metadata in hash for better dedup
            relevant_fields = ['subject', 'from', 'date', 'message_id']
            metadata_str = json.dumps(
                {k: v for k, v in metadata.items() if k in relevant_fields},
                sort_keys=True
            )
            hasher.update(metadata_str.encode('utf-8'))
        
        return hasher.hexdigest()
    
    def is_duplicate(self, content_hash: str) -> bool:
        """
        Check if content is a duplicate
        
        Args:
            content_hash: Content hash to check
            
        Returns:
            True if duplicate, False otherwise
        """
        if content_hash in self.processed_hashes:
            self.metrics.total_duplicates += 1
            logger.debug(f"Duplicate content detected: {content_hash[:8]}...")
            return True
        
        # Add to cache and manage size
        self.processed_hashes.add(content_hash)
        if len(self.processed_hashes) > self.max_cache_size:
            # Remove oldest entries (simple FIFO)
            oldest_hashes = list(self.processed_hashes)[:1000]
            for old_hash in oldest_hashes:
                self.processed_hashes.discard(old_hash)
        
        return False
    
    async def execute_with_retry(self, operation, *args, **kwargs):
        """
        Execute operation with retry logic
        
        Args:
            operation: Function to execute
            *args: Operation arguments
            **kwargs: Operation keyword arguments
            
        Returns:
            Operation result
            
        Raises:
            ConnectorError: If all retry attempts fail
        """
        last_exception = None
        delay = self.retry_config.initial_delay
        
        for attempt in range(self.retry_config.max_attempts):
            try:
                logger.debug(f"Executing {operation.__name__}, attempt {attempt + 1}")
                result = await operation(*args, **kwargs)
                
                if attempt > 0:
                    logger.info(f"Operation succeeded on attempt {attempt + 1}")
                
                return result
                
            except NonRetryableError:
                # Don't retry non-retryable errors
                raise
                
            except Exception as e:
                last_exception = e
                self.metrics.total_retries += 1
                
                if attempt < self.retry_config.max_attempts - 1:
                    # Add jitter to prevent thundering herd
                    actual_delay = delay
                    if self.retry_config.jitter:
                        import random
                        actual_delay *= (0.5 + random.random())
                    
                    logger.warning(
                        f"Operation {operation.__name__} failed (attempt {attempt + 1}): {e}. "
                        f"Retrying in {actual_delay:.1f}s..."
                    )
                    
                    await self._async_sleep(actual_delay)
                    delay = min(delay * self.retry_config.exponential_base, self.retry_config.max_delay)
                else:
                    logger.error(f"Operation {operation.__name__} failed after {self.retry_config.max_attempts} attempts")
        
        self.metrics.total_errors += 1
        self.metrics.last_error = str(last_exception)
        raise ConnectorError(f"Operation failed after {self.retry_config.max_attempts} attempts: {last_exception}")
    
    async def _async_sleep(self, seconds: float) -> None:
        """Async sleep helper"""
        import asyncio
        await asyncio.sleep(seconds)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get connector metrics"""
        return {
            "status": self.status.value,
            "total_processed": self.metrics.total_processed,
            "total_errors": self.metrics.total_errors,
            "total_duplicates": self.metrics.total_duplicates,
            "total_retries": self.metrics.total_retries,
            "processing_time": self.metrics.processing_time,
            "last_processed": self.metrics.last_processed,
            "last_error": self.metrics.last_error,
            "cache_size": len(self.processed_hashes)
        }
    
    def reset_metrics(self) -> None:
        """Reset connector metrics"""
        self.metrics = ConnectorMetrics()
        self.processed_hashes.clear()
        
    async def health_check(self) -> Dict[str, Any]:
        """Perform connector health check"""
        try:
            config_valid, config_error = self.validate_config()
            
            health_status = {
                "status": self.status.value,
                "config_valid": config_valid,
                "config_error": config_error,
                "metrics": self.get_metrics(),
                "last_check": time.time()
            }
            
            return health_status
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "last_check": time.time()
            }
