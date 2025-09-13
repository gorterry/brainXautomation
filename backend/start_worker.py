#!/usr/bin/env python3
"""
Start RQ worker for Enterprise AI Automation Platform
"""
import sys
import os

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.workers.worker_cli import start_worker

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Start RQ worker for Enterprise AI Automation")
    parser.add_argument(
        "--queues", 
        nargs="+", 
        default=["default"],
        choices=["high", "default", "low", "long", "email", "embedding", "workflow"],
        help="Queue names to listen to"
    )
    parser.add_argument(
        "--burst", 
        action="store_true",
        help="Run in burst mode (exit when queues are empty)"
    )
    
    args = parser.parse_args()
    
    print(f"🚀 Starting RQ worker for queues: {args.queues}")
    print(f"📊 Mode: {'Burst' if args.burst else 'Continuous'}")
    
    start_worker(args.queues, args.burst)
