"""
Embedding generation worker functions
"""
import logging
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from backend.app.database import SessionLocal
from backend.app.models import Chunk
from backend.app.models.task import TaskStatus
from backend.app.services.rag_service import RAGService
from .task_worker import update_task_status

logger = logging.getLogger(__name__)

async def process_embedding_generation(task_id: str, chunk_ids: List[str]) -> Dict[str, Any]:
    """
    Generate embeddings for specified chunks
    
    Args:
        task_id: Task identifier
        chunk_ids: List of chunk IDs to process
        
    Returns:
        Task result dictionary
    """
    logger.info(f"Starting embedding generation task {task_id} for {len(chunk_ids)} chunks")
    
    try:
        # Update task status
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=0)
        
        # Initialize RAG service
        rag_service = RAGService()
        
        if not rag_service.embedding_model:
            raise ValueError("Embedding model not available")
        
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=10)
        
        # Update embeddings
        result = await rag_service.update_chunk_embeddings(chunk_ids)
        
        if "error" in result:
            raise ValueError(result["error"])
        
        # Mark task as completed
        update_task_status(task_id, TaskStatus.COMPLETED, progress=100, result=result)
        
        logger.info(f"Embedding generation task {task_id} completed: {result['chunks_processed']} chunks")
        return result
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Embedding generation task {task_id} failed: {error_msg}")
        update_task_status(task_id, TaskStatus.FAILED, error_message=error_msg)
        raise

async def process_bulk_embedding_update(task_id: str, source_ids: List[int] = None, batch_size: int = 100) -> Dict[str, Any]:
    """
    Generate embeddings for all chunks without embeddings
    
    Args:
        task_id: Task identifier
        source_ids: Optional source filtering
        batch_size: Batch size for processing
        
    Returns:
        Task result dictionary
    """
    logger.info(f"Starting bulk embedding update task {task_id}")
    
    db = SessionLocal()
    try:
        # Update task status
        update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=0)
        
        # Get chunks without embeddings
        query = db.query(Chunk).filter(Chunk.embedding_vector.is_(None))
        
        if source_ids:
            from backend.app.models import Document
            query = query.join(Document).filter(Document.source_id.in_(source_ids))
        
        total_chunks = query.count()
        
        if total_chunks == 0:
            result = {
                "message": "No chunks need embedding updates",
                "chunks_processed": 0,
                "total_chunks": 0,
                "processing_time": 0.0
            }
            update_task_status(task_id, TaskStatus.COMPLETED, progress=100, result=result)
            return result
        
        logger.info(f"Found {total_chunks} chunks without embeddings")
        
        # Initialize RAG service
        rag_service = RAGService()
        
        if not rag_service.embedding_model:
            raise ValueError("Embedding model not available")
        
        # Process in batches
        processed_count = 0
        batch_num = 0
        
        while processed_count < total_chunks:
            batch_chunks = query.offset(processed_count).limit(batch_size).all()
            
            if not batch_chunks:
                break
            
            batch_chunk_ids = [chunk.chunk_id for chunk in batch_chunks]
            
            try:
                # Generate embeddings for batch
                batch_result = await rag_service.update_chunk_embeddings(batch_chunk_ids)
                
                if "error" not in batch_result:
                    processed_count += batch_result.get("chunks_processed", 0)
                    batch_num += 1
                    
                    # Update progress
                    progress = min(int((processed_count / total_chunks) * 90), 90)
                    update_task_status(task_id, TaskStatus.IN_PROGRESS, progress=progress)
                    
                    logger.info(f"Processed batch {batch_num}: {processed_count}/{total_chunks} chunks")
                else:
                    logger.error(f"Batch {batch_num} failed: {batch_result['error']}")
                    
            except Exception as e:
                logger.error(f"Error processing batch {batch_num}: {e}")
                # Continue with next batch
                processed_count += len(batch_chunks)
                continue
        
        result = {
            "message": "Bulk embedding update completed",
            "chunks_processed": processed_count,
            "total_chunks": total_chunks,
            "batches_processed": batch_num,
            "embedding_model": rag_service.embedding_model_name,
            "processing_time": 0.0  # Will be updated by task system
        }
        
        # Mark task as completed
        update_task_status(task_id, TaskStatus.COMPLETED, progress=100, result=result)
        
        logger.info(f"Bulk embedding update completed: {processed_count}/{total_chunks} chunks")
        return result
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Bulk embedding update task {task_id} failed: {error_msg}")
        update_task_status(task_id, TaskStatus.FAILED, error_message=error_msg)
        raise
    finally:
        db.close()
