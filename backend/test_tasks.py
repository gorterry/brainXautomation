#!/usr/bin/env python3
"""
Test script for RQ task system
"""
import sys
import os
import time
import requests
import json

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.workers.redis_client import get_queue, get_worker_stats
from app.workers.task_worker import enqueue_task
from app.models.task import TaskType

def test_redis_connection():
    """Test Redis connection"""
    print("🔍 Testing Redis connection...")
    
    try:
        from app.workers.redis_client import redis_client
        if redis_client:
            redis_client.ping()
            print("✅ Redis connection successful")
            return True
        else:
            print("❌ Redis client not available")
            return False
    except Exception as e:
        print(f"❌ Redis connection failed: {e}")
        return False

def test_queue_operations():
    """Test queue operations"""
    print("\n🔍 Testing queue operations...")
    
    try:
        # Test getting queues
        default_queue = get_queue("default")
        high_queue = get_queue("high")
        
        if default_queue and high_queue:
            print(f"✅ Queues available: default={len(default_queue)}, high={len(high_queue)}")
            return True
        else:
            print("❌ Could not get queues")
            return False
    except Exception as e:
        print(f"❌ Queue operations failed: {e}")
        return False

def test_task_enqueue():
    """Test task enqueueing"""
    print("\n🔍 Testing task enqueueing...")
    
    try:
        # Test enqueuing different types of tasks
        test_tasks = [
            {
                "task_type": TaskType.EMAIL_PROCESSING,
                "task_id": "test_email_001",
                "queue_name": "email",
                "count": 5
            },
            {
                "task_type": TaskType.DATA_INGESTION,
                "task_id": "test_ingestion_001", 
                "queue_name": "long",
                "source_id": 1,
                "email_count": 10
            },
            {
                "task_type": TaskType.DOCUMENT_ANALYSIS,
                "task_id": "test_analysis_001",
                "queue_name": "default",
                "document_id": "doc_12345"
            }
        ]
        
        enqueued_jobs = []
        for task in test_tasks:
            job_id = enqueue_task(**task)
            if job_id:
                enqueued_jobs.append(job_id)
                print(f"✅ Enqueued {task['task_type'].value} task: {job_id}")
            else:
                print(f"❌ Failed to enqueue {task['task_type'].value} task")
        
        return len(enqueued_jobs) > 0
        
    except Exception as e:
        print(f"❌ Task enqueueing failed: {e}")
        return False

def test_worker_stats():
    """Test worker statistics"""
    print("\n🔍 Testing worker statistics...")
    
    try:
        stats = get_worker_stats()
        if "error" not in stats:
            print("✅ Worker stats retrieved successfully:")
            print(f"   Redis clients: {stats['redis_info']['connected_clients']}")
            print(f"   Memory usage: {stats['redis_info']['used_memory_human']}")
            print(f"   Active workers: {len(stats['workers'])}")
            print(f"   Queues: {len(stats['queues'])}")
            
            for queue_name, queue_info in stats['queues'].items():
                print(f"   - {queue_name}: {queue_info['length']} jobs")
            
            return True
        else:
            print(f"❌ Worker stats error: {stats['error']}")
            return False
            
    except Exception as e:
        print(f"❌ Worker stats failed: {e}")
        return False

def test_api_endpoints():
    """Test FastAPI task endpoints"""
    print("\n🔍 Testing API endpoints...")
    
    base_url = "http://localhost:8000"
    
    try:
        # Test health check
        response = requests.get(f"{base_url}/healthz", timeout=5)
        if response.status_code == 200:
            print("✅ Health check endpoint working")
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
        
        # Test worker stats endpoint
        response = requests.get(f"{base_url}/api/tasks/stats/workers", timeout=5)
        if response.status_code == 200:
            print("✅ Worker stats endpoint working")
        else:
            print(f"❌ Worker stats endpoint failed: {response.status_code}")
        
        # Test task creation
        task_data = {
            "name": "Test Email Processing",
            "description": "Test task created via API",
            "task_type": "EMAIL_PROCESSING",
            "priority": 3,
            "parameters": {"count": 3}
        }
        
        response = requests.post(
            f"{base_url}/api/tasks/",
            json=task_data,
            timeout=5
        )
        
        if response.status_code == 200:
            task = response.json()
            print(f"✅ Task created via API: {task['task_id']}")
            
            # Test task retrieval
            response = requests.get(f"{base_url}/api/tasks/{task['task_id']}", timeout=5)
            if response.status_code == 200:
                print("✅ Task retrieval working")
                return True
            else:
                print(f"❌ Task retrieval failed: {response.status_code}")
                
        else:
            print(f"❌ Task creation failed: {response.status_code}")
            print(f"   Response: {response.text}")
        
        return False
        
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to API - make sure FastAPI server is running")
        return False
    except Exception as e:
        print(f"❌ API test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Testing RQ Task System for Enterprise AI Automation Platform\n")
    
    tests = [
        ("Redis Connection", test_redis_connection),
        ("Queue Operations", test_queue_operations),
        ("Task Enqueueing", test_task_enqueue),
        ("Worker Statistics", test_worker_stats),
        ("API Endpoints", test_api_endpoints)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*50)
    print("📊 TEST RESULTS SUMMARY")
    print("="*50)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
        if result:
            passed += 1
    
    print(f"\n🎯 Overall: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 All tests passed! RQ task system is working correctly.")
        return 0
    else:
        print("⚠️ Some tests failed. Check the output above for details.")
        return 1

if __name__ == "__main__":
    exit(main())

