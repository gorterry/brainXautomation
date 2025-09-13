"""
RQ Worker functions for processing different types of tasks
"""
import os
import json
import time
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

# Import models and database
from app.database import SessionLocal
from app.models import Task, AuditLog, Source, Document, Chunk
from app.models.task import TaskStatus, TaskType
from app.models.audit_log import AuditAction, AuditSeverity
from .redis_client import get_queue

logger = logging.getLogger(__name__)

def get_db_session() -> Session:
    """Get database session for worker tasks"""
    return SessionLocal()

def update_task_status(task_id: str, status: TaskStatus, progress: int = None, 
                      result: Dict = None, error_message: str = None) -> bool:
    """
    Update task status in database
    
    Args:
        task_id: Task ID to update
        status: New task status
        progress: Progress percentage (0-100)
        result: Task result data
        error_message: Error message if failed
        
    Returns:
        True if successful, False otherwise
    """
    try:
        db = get_db_session()
        task = db.query(Task).filter(Task.task_id == task_id).first()
        
        if not task:
            logger.error(f"Task {task_id} not found")
            return False
            
        task.status = status
        if progress is not None:
            task.progress = progress
        if result is not None:
            task.result = result
        if error_message is not None:
            task.error_message = error_message
            
        db.commit()
        
        # Create audit log
        audit_log = AuditLog(
            action=AuditAction.UPDATE,
            severity=AuditSeverity.INFO if status != TaskStatus.FAILED else AuditSeverity.ERROR,
            resource_type="task",
            resource_id=task_id,
            resource_name=task.name,
            task_id=task_id,
            description=f"Task status updated to {status.value}",
            details={"previous_status": task.status.value, "new_status": status.value}
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"Task {task_id} status updated to {status.value}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to update task {task_id}: {e}")
        return False
    finally:
        db.close()

async def process_data_ingestion(task_id: str, source_id: int, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process data ingestion from a source
    
    Args:
        task_id: Task identifier
        source_id: Source to ingest from
        parameters: Ingestion parameters
        
    Returns:
        Task result dictionary
    """
    logger.info(f"Starting data ingestion task {task_id} for source {source_id}")
    
    try:
        # Update task to in progress
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=0)
        
        db = get_db_session()
        source = db.query(Source).filter(Source.id == source_id).first()
        
        if not source:
            raise ValueError(f"Source {source_id} not found")
        
        # Route to appropriate connector based on source type
        if source.source_type.value in ["email_imap", "email_exchange"]:
            # Import here to avoid circular import
            from .imap_worker import process_imap_ingestion
            return await process_imap_ingestion(task_id, source_id, parameters)
            
        elif source.source_type.value == "microsoft_graph":
            # Microsoft Graph processing (placeholder for now)
            update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=50)
            time.sleep(3)  # Simulate processing
            
            documents_processed = parameters.get("document_count", 5)
            chunks_created = documents_processed * 5
            
            # Update source statistics
            source.total_documents += documents_processed
            source.total_chunks += chunks_created
            source.last_ingestion = datetime.now(timezone.utc).isoformat()
            db.commit()
            
            result = {
                "documents_processed": documents_processed,
                "chunks_created": chunks_created,
                "source_type": source.source_type.value,
                "processing_time": 3.0,
                "status": "completed"
            }
            
            update_task_status(task_id, TaskStatus.COMPLETED, progress=100, result=result)
            return result
            
        else:
            raise ValueError(f"Unsupported source type: {source.source_type.value}")
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Data ingestion task {task_id} failed: {error_msg}")
        update_task_status(task_id, TaskStatus.FAILED, error_message=error_msg)
        raise
    finally:
        db.close()

def process_email_task(task_id: str, email_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process email-related task
    
    Args:
        task_id: Task identifier
        email_data: Email processing parameters
        
    Returns:
        Task result dictionary
    """
    logger.info(f"Starting email processing task {task_id}")
    
    try:
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=0)
        
        # Simulate email processing
        email_count = email_data.get("count", 1)
        processed_emails = []
        
        for i in range(email_count):
            update_task_status(task_id, TaskStatus.IN_PROGRESS, 
                             progress=int((i + 1) / email_count * 100))
            
            # Simulate processing each email
            time.sleep(1)
            processed_emails.append({
                "email_id": f"email_{i+1}",
                "subject": f"Email Subject {i+1}",
                "processed_at": datetime.now(timezone.utc).isoformat(),
                "pii_detected": i % 3 == 0,  # Simulate PII detection
                "chunks_created": 2
            })
        
        result = {
            "emails_processed": email_count,
            "processed_emails": processed_emails,
            "total_chunks": email_count * 2,
            "pii_emails": len([e for e in processed_emails if e["pii_detected"]])
        }
        
        update_task_status(task_id, TaskStatus.COMPLETED, progress=100, result=result)
        logger.info(f"Email processing task {task_id} completed")
        return result
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Email processing task {task_id} failed: {error_msg}")
        update_task_status(task_id, TaskStatus.FAILED, error_message=error_msg)
        raise

def process_document_analysis(task_id: str, document_id: str) -> Dict[str, Any]:
    """
    Process document analysis task
    
    Args:
        task_id: Task identifier
        document_id: Document to analyze
        
    Returns:
        Task result dictionary
    """
    logger.info(f"Starting document analysis task {task_id} for document {document_id}")
    
    try:
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=0)
        
        # Simulate document analysis
        time.sleep(3)
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=50)
        
        # Simulate analysis results
        result = {
            "document_id": document_id,
            "analysis_type": "comprehensive",
            "keywords_extracted": ["automation", "enterprise", "AI", "workflow"],
            "entities_found": ["Organization", "Person", "Technology"],
            "pii_detected": True,
            "language": "en",
            "sentiment_score": 0.75,
            "topics": ["Business Process", "Technology Implementation"]
        }
        
        update_task_status(task_id, TaskStatus.COMPLETED, progress=100, result=result)
        logger.info(f"Document analysis task {task_id} completed")
        return result
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Document analysis task {task_id} failed: {error_msg}")
        update_task_status(task_id, TaskStatus.FAILED, error_message=error_msg)
        raise

def process_pii_redaction(task_id: str, document_id: str) -> Dict[str, Any]:
    """
    Process PII redaction task
    
    Args:
        task_id: Task identifier
        document_id: Document to redact
        
    Returns:
        Task result dictionary
    """
    logger.info(f"Starting PII redaction task {task_id} for document {document_id}")
    
    try:
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=0)
        
        # Simulate PII detection and redaction
        time.sleep(2)
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=75)
        
        result = {
            "document_id": document_id,
            "pii_entities_found": ["EMAIL_ADDRESS", "PHONE_NUMBER", "PERSON"],
            "entities_redacted": 3,
            "redaction_method": "replacement",
            "confidence_scores": [0.95, 0.87, 0.92]
        }
        
        update_task_status(task_id, TaskStatus.COMPLETED, progress=100, result=result)
        logger.info(f"PII redaction task {task_id} completed")
        return result
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"PII redaction task {task_id} failed: {error_msg}")
        update_task_status(task_id, TaskStatus.FAILED, error_message=error_msg)
        raise

async def process_embedding_generation_wrapper(task_id: str, chunk_ids: list) -> Dict[str, Any]:
    """
    Wrapper for embedding generation task
    """
    return await process_embedding_generation(task_id, chunk_ids)

def process_workflow_execution(task_id: str, workflow_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process workflow execution task
    
    Args:
        task_id: Task identifier
        workflow_id: n8n workflow ID
        parameters: Workflow parameters
        
    Returns:
        Task result dictionary
    """
    logger.info(f"Starting workflow execution task {task_id} for workflow {workflow_id}")
    
    try:
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=0)
        
        # Simulate workflow execution
        time.sleep(3)
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=50)
        
        result = {
            "workflow_id": workflow_id,
            "execution_id": f"exec_{int(time.time())}",
            "status": "completed",
            "steps_executed": 5,
            "execution_time": 3.0,
            "output": parameters.get("expected_output", "Workflow completed successfully")
        }
        
        update_task_status(task_id, TaskStatus.COMPLETED, progress=100, result=result)
        logger.info(f"Workflow execution task {task_id} completed")
        return result
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Workflow execution task {task_id} failed: {error_msg}")
        update_task_status(task_id, TaskStatus.FAILED, error_message=error_msg)
        raise

def enqueue_task(task_type: TaskType, task_id: str, queue_name: str = "default", 
                 delay: int = 0, **kwargs) -> Optional[str]:
    """
    Enqueue a task for processing
    
    Args:
        task_type: Type of task to enqueue
        task_id: Task identifier
        queue_name: Queue to use (high, default, low, long, email, embedding, workflow)
        delay: Delay in seconds before processing
        **kwargs: Task-specific parameters
        
    Returns:
        Job ID if successful, None otherwise
    """
    try:
        queue = get_queue(queue_name)
        if not queue:
            logger.error(f"Queue {queue_name} not available")
            return None
        
        # Map task types to worker functions
        task_functions = {
            TaskType.DATA_INGESTION: process_data_ingestion,
            TaskType.EMAIL_PROCESSING: process_email_task,
            TaskType.DOCUMENT_ANALYSIS: process_document_analysis,
            TaskType.PII_REDACTION: process_pii_redaction,
            TaskType.EMBEDDING_GENERATION: process_embedding_generation_wrapper,
            TaskType.WORKFLOW_EXECUTION: process_workflow_execution
        }
        
        worker_function = task_functions.get(task_type)
        if not worker_function:
            logger.error(f"No worker function for task type {task_type}")
            return None
        
        # Enqueue the job
        if delay > 0:
            job = queue.enqueue_in(delay, worker_function, task_id, **kwargs)
        else:
            job = queue.enqueue(worker_function, task_id, **kwargs)
        
        logger.info(f"Task {task_id} enqueued in {queue_name} queue with job ID {job.id}")
        return job.id
        
    except Exception as e:
        logger.error(f"Failed to enqueue task {task_id}: {e}")
        return None
