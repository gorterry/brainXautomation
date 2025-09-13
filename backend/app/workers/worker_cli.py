"""
CLI for starting RQ workers
"""
import sys
import logging
from rq import Worker, Connection
from .redis_client import redis_client, queues

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def start_worker(queue_names: list = None, burst: bool = False):
    """
    Start an RQ worker
    
    Args:
        queue_names: List of queue names to listen to
        burst: If True, worker will exit when queues are empty
    """
    if not redis_client:
        logger.error("Redis client not available")
        sys.exit(1)
    
    if not queue_names:
        queue_names = ["default"]
    
    # Get queue objects
    worker_queues = []
    for queue_name in queue_names:
        queue = queues.get(queue_name)
        if queue:
            worker_queues.append(queue)
            logger.info(f"Added queue '{queue_name}' to worker")
        else:
            logger.warning(f"Queue '{queue_name}' not found")
    
    if not worker_queues:
        logger.error("No valid queues found")
        sys.exit(1)
    
    # Create and start worker
    worker = Worker(worker_queues, connection=redis_client)
    
    logger.info(f"Starting worker for queues: {[q.name for q in worker_queues]}")
    logger.info(f"Worker mode: {'burst' if burst else 'continuous'}")
    
    try:
        with Connection(redis_client):
            worker.work(burst=burst, logging_level='INFO')
    except KeyboardInterrupt:
        logger.info("Worker interrupted by user")
    except Exception as e:
        logger.error(f"Worker error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Start RQ worker for Enterprise AI Automation")
    parser.add_argument(
        "--queues", 
        nargs="+", 
        default=["default"],
        help="Queue names to listen to"
    )
    parser.add_argument(
        "--burst", 
        action="store_true",
        help="Run in burst mode (exit when queues are empty)"
    )
    
    args = parser.parse_args()
    start_worker(args.queues, args.burst)
