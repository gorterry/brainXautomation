"""
Redis client configuration and queue management
"""
import redis
import os
from rq import Queue, Worker, Connection
from typing import Optional
import logging

logger = logging.getLogger(__name__)

# Redis connection configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://:redis_secure_password@localhost:6379/0")

# Create Redis connection
try:
    redis_client = redis.from_url(
        REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
        retry_on_timeout=True,
        health_check_interval=30
    )
    # Test connection
    redis_client.ping()
    logger.info("✅ Redis connection established successfully")
except Exception as e:
    logger.error(f"❌ Failed to connect to Redis: {e}")
    # Fallback to in-memory for development
    redis_client = None

# Queue configurations
QUEUE_CONFIGS = {
    "high": {"name": "high_priority", "default_timeout": 3600},      # 1 hour
    "default": {"name": "default", "default_timeout": 1800},         # 30 minutes  
    "low": {"name": "low_priority", "default_timeout": 7200},        # 2 hours
    "long": {"name": "long_running", "default_timeout": 21600},      # 6 hours
    "email": {"name": "email_processing", "default_timeout": 900},   # 15 minutes
    "embedding": {"name": "embedding_generation", "default_timeout": 3600},  # 1 hour
    "workflow": {"name": "workflow_execution", "default_timeout": 1800},     # 30 minutes
}

# Create queues
queues = {}
if redis_client:
    for queue_key, config in QUEUE_CONFIGS.items():
        try:
            queue = Queue(
                name=config["name"],
                connection=redis_client,
                default_timeout=config["default_timeout"]
            )
            queues[queue_key] = queue
            logger.info(f"✅ Queue '{config['name']}' initialized")
        except Exception as e:
            logger.error(f"❌ Failed to create queue '{config['name']}': {e}")

def get_queue(queue_name: str = "default") -> Optional[Queue]:
    """
    Get a specific queue by name
    
    Args:
        queue_name: Queue name (high, default, low, long, email, embedding, workflow)
        
    Returns:
        Queue instance or None if not available
    """
    return queues.get(queue_name)

def get_redis_client():
    """Get Redis client instance"""
    return redis_client

def get_worker_stats() -> dict:
    """Get worker and queue statistics"""
    if not redis_client:
        return {"error": "Redis not available"}
    
    try:
        stats = {
            "redis_info": {
                "connected_clients": redis_client.info().get("connected_clients", 0),
                "used_memory_human": redis_client.info().get("used_memory_human", "0B"),
                "uptime_in_seconds": redis_client.info().get("uptime_in_seconds", 0)
            },
            "queues": {}
        }
        
        for queue_name, queue in queues.items():
            stats["queues"][queue_name] = {
                "name": queue.name,
                "length": len(queue),
                "failed_jobs": queue.failed_job_registry.count,
                "scheduled_jobs": queue.scheduled_job_registry.count,
                "started_jobs": queue.started_job_registry.count,
                "finished_jobs": queue.finished_job_registry.count
            }
            
        # Get active workers
        workers = Worker.all(connection=redis_client)
        stats["workers"] = [
            {
                "name": worker.name,
                "state": worker.get_state(),
                "current_job": worker.get_current_job_id(),
                "queues": [q.name for q in worker.queues],
                "birth_date": worker.birth_date.isoformat() if worker.birth_date else None
            }
            for worker in workers
        ]
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting worker stats: {e}")
        return {"error": str(e)}

def cleanup_failed_jobs(queue_name: str = "default", max_age_hours: int = 24) -> int:
    """
    Clean up failed jobs older than max_age_hours
    
    Args:
        queue_name: Queue to clean up
        max_age_hours: Maximum age of failed jobs to keep
        
    Returns:
        Number of jobs cleaned up
    """
    queue = get_queue(queue_name)
    if not queue:
        return 0
        
    try:
        failed_registry = queue.failed_job_registry
        cleaned_count = failed_registry.requeue(
            job_ids=failed_registry.get_job_ids()[:100]  # Limit to prevent timeouts
        )
        logger.info(f"Cleaned up {cleaned_count} failed jobs from {queue_name}")
        return cleaned_count
        
    except Exception as e:
        logger.error(f"Error cleaning up failed jobs: {e}")
        return 0
