"""
IMAP-specific worker functions with PII redaction
"""
import logging
from typing import Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.database import SessionLocal
from app.models import Source, Task
from app.models.task import TaskStatus
from app.connectors import IMAPConnector
from app.services import PIIService, DocumentService
from .task_worker import update_task_status

logger = logging.getLogger(__name__)

async def process_imap_ingestion(task_id: str, source_id: int, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process IMAP email ingestion with PII redaction
    
    Args:
        task_id: Task identifier
        source_id: IMAP source ID
        parameters: Ingestion parameters
        
    Returns:
        Task result dictionary
    """
    logger.info(f"Starting IMAP ingestion task {task_id} for source {source_id}")
    
    db = SessionLocal()
    try:
        # Update task status
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=0)
        
        # Get source configuration
        source = db.query(Source).filter(Source.id == source_id).first()
        if not source:
            raise ValueError(f"Source {source_id} not found")
        
        if source.source_type.value not in ["email_imap", "email_exchange"]:
            raise ValueError(f"Invalid source type for IMAP ingestion: {source.source_type.value}")
        
        # Initialize services
        pii_service = PIIService()
        document_service = DocumentService(pii_service)
        
        # Create IMAP connector
        connector_config = source.connection_config.copy()
        connector_config.update(source.authentication_config)
        connector_config.update(parameters)  # Override with task parameters
        
        connector = IMAPConnector(connector_config)
        
        # Validate configuration
        config_valid, config_error = connector.validate_config()
        if not config_valid:
            raise ValueError(f"Invalid IMAP configuration: {config_error}")
        
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=10)
        
        # Connect to IMAP server with retry
        await connector.execute_with_retry(connector.connect)
        logger.info(f"Connected to IMAP server: {connector.server}")
        
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=25)
        
        # Fetch emails
        max_messages = parameters.get("max_messages", connector.max_messages)
        search_criteria = parameters.get("search_criteria", connector.search_criteria)
        
        email_documents = await connector.execute_with_retry(
            connector.fetch_data,
            max_messages=max_messages,
            search_criteria=search_criteria
        )
        
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=50)
        
        # Process each email document
        processed_documents = []
        processed_chunks = []
        pii_documents = 0
        
        total_emails = len(email_documents)
        logger.info(f"Processing {total_emails} email documents")
        
        for i, email_data in enumerate(email_documents):
            try:
                # Process document with PII detection
                document = await document_service.process_document(email_data, source_id)
                
                if document:
                    processed_documents.append(document)
                    
                    # Track PII statistics
                    if document.contains_pii == "true":
                        pii_documents += 1
                    
                    # Create chunks for the document
                    chunk_size = parameters.get("chunk_size", 1000)
                    overlap = parameters.get("chunk_overlap", 100)
                    
                    chunks = await document_service.create_chunks(
                        document, 
                        chunk_size=chunk_size, 
                        overlap=overlap
                    )
                    processed_chunks.extend(chunks)
                    
                    logger.debug(f"Processed email {i+1}/{total_emails}: {document.document_id}")
                
                # Update progress
                progress = 50 + int((i + 1) / total_emails * 40)
                update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=progress)
                
            except Exception as e:
                logger.error(f"Error processing email {i+1}: {e}")
                continue
        
        # Disconnect from IMAP server
        await connector.disconnect()
        
        # Update source statistics
        source.total_documents += len(processed_documents)
        source.total_chunks += len(processed_chunks)
        source.last_ingestion = datetime.now(timezone.utc).isoformat()
        
        if connector.metrics.total_errors > 0:
            source.error_count += connector.metrics.total_errors
            source.last_error = connector.metrics.last_error
        
        db.commit()
        
        # Compile results
        result = {
            "source_id": source_id,
            "source_type": source.source_type.value,
            "emails_fetched": total_emails,
            "documents_processed": len(processed_documents),
            "chunks_created": len(processed_chunks),
            "pii_documents": pii_documents,
            "duplicates_skipped": connector.metrics.total_duplicates,
            "processing_errors": connector.metrics.total_errors,
            "connector_metrics": connector.get_metrics(),
            "processing_time": connector.metrics.processing_time,
            "pii_detection_enabled": True,
            "status": "completed"
        }
        
        # Mark task as completed
        update_task_status(task_id, TaskStatus.COMPLETED, progress=100, result=result)
        
        logger.info(
            f"IMAP ingestion completed: {len(processed_documents)} documents, "
            f"{len(processed_chunks)} chunks, {pii_documents} with PII"
        )
        
        return result
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"IMAP ingestion task {task_id} failed: {error_msg}")
        
        # Try to disconnect connector
        try:
            if 'connector' in locals():
                await connector.disconnect()
        except:
            pass
        
        update_task_status(task_id, TaskStatus.FAILED, error_message=error_msg)
        raise
        
    finally:
        db.close()

async def test_imap_connection(task_id: str, source_id: int, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Test IMAP connection
    
    Args:
        task_id: Task identifier
        source_id: IMAP source ID
        parameters: Connection parameters
        
    Returns:
        Test result dictionary
    """
    logger.info(f"Testing IMAP connection for source {source_id}")
    
    db = SessionLocal()
    try:
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=0)
        
        # Get source configuration
        source = db.query(Source).filter(Source.id == source_id).first()
        if not source:
            raise ValueError(f"Source {source_id} not found")
        
        # Create connector
        connector_config = source.connection_config.copy()
        connector_config.update(source.authentication_config)
        connector_config.update(parameters)
        
        connector = IMAPConnector(connector_config)
        
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=50)
        
        # Test connection
        test_result = await connector.test_connection()
        
        result = {
            "source_id": source_id,
            "test_result": test_result,
            "connector_config": {
                "server": connector.server,
                "port": connector.port,
                "folder": connector.folder,
                "ssl_enabled": connector.use_ssl
            }
        }
        
        update_task_status(task_id, TaskStatus.COMPLETED, progress=100, result=result)
        
        logger.info(f"IMAP connection test completed for source {source_id}")
        return result
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"IMAP connection test failed: {error_msg}")
        update_task_status(task_id, TaskStatus.FAILED, error_message=error_msg)
        raise
        
    finally:
        db.close()
