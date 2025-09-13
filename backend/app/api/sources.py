"""
Data source management API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import uuid

from app.database import get_db
from app.models import Source
from app.models.source import SourceType, SourceStatus
from app.workers.task_worker import enqueue_task
from app.models.task import TaskType

router = APIRouter(prefix="/api/sources", tags=["sources"])

# Pydantic models for API
class SourceCreate(BaseModel):
    name: str
    description: Optional[str] = None
    source_type: SourceType
    connection_config: dict = {}
    authentication_config: dict = {}
    ingestion_schedule: Optional[str] = None
    pii_detection_enabled: bool = True
    pii_redaction_enabled: bool = True
    data_retention_days: int = 365

class SourceResponse(BaseModel):
    id: int
    source_id: str
    name: str
    description: Optional[str]
    source_type: SourceType
    status: SourceStatus
    total_documents: int
    total_chunks: int
    last_ingestion: Optional[str]
    last_error: Optional[str]
    error_count: int
    pii_detection_enabled: bool
    pii_redaction_enabled: bool
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

class SourceUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[SourceStatus] = None
    connection_config: Optional[dict] = None
    authentication_config: Optional[dict] = None
    ingestion_schedule: Optional[str] = None
    pii_detection_enabled: Optional[bool] = None
    pii_redaction_enabled: Optional[bool] = None

class IMAPSourceCreate(BaseModel):
    name: str
    description: Optional[str] = None
    server: str
    port: int = 993
    username: str
    password: str
    use_ssl: bool = True
    folder: str = "INBOX"
    search_criteria: str = "ALL"
    max_messages: int = 100
    mark_as_read: bool = False
    extract_attachments: bool = False
    pii_detection_enabled: bool = True
    pii_redaction_enabled: bool = True

@router.post("/", response_model=SourceResponse)
async def create_source(source: SourceCreate, db: Session = Depends(get_db)):
    """Create a new data source"""
    try:
        db_source = Source(
            source_id=str(uuid.uuid4()),
            name=source.name,
            description=source.description,
            source_type=source.source_type,
            connection_config=source.connection_config,
            authentication_config=source.authentication_config,
            ingestion_schedule=source.ingestion_schedule,
            pii_detection_enabled=source.pii_detection_enabled,
            pii_redaction_enabled=source.pii_redaction_enabled,
            data_retention_days=source.data_retention_days,
            status=SourceStatus.CONFIGURING
        )
        
        db.add(db_source)
        db.commit()
        db.refresh(db_source)
        
        return db_source
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create source: {str(e)}")

@router.post("/imap", response_model=SourceResponse)
async def create_imap_source(imap_source: IMAPSourceCreate, db: Session = Depends(get_db)):
    """Create a new IMAP email source"""
    try:
        connection_config = {
            "server": imap_source.server,
            "port": imap_source.port,
            "use_ssl": imap_source.use_ssl,
            "folder": imap_source.folder,
            "search_criteria": imap_source.search_criteria,
            "max_messages": imap_source.max_messages,
            "mark_as_read": imap_source.mark_as_read,
            "extract_attachments": imap_source.extract_attachments
        }
        
        authentication_config = {
            "username": imap_source.username,
            "password": imap_source.password  # Should be encrypted in production
        }
        
        db_source = Source(
            source_id=str(uuid.uuid4()),
            name=imap_source.name,
            description=imap_source.description,
            source_type=SourceType.EMAIL_IMAP,
            connection_config=connection_config,
            authentication_config=authentication_config,
            pii_detection_enabled=imap_source.pii_detection_enabled,
            pii_redaction_enabled=imap_source.pii_redaction_enabled,
            status=SourceStatus.CONFIGURING
        )
        
        db.add(db_source)
        db.commit()
        db.refresh(db_source)
        
        return db_source
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create IMAP source: {str(e)}")

@router.get("/", response_model=List[SourceResponse])
async def list_sources(
    skip: int = 0,
    limit: int = 100,
    source_type: Optional[SourceType] = None,
    status: Optional[SourceStatus] = None,
    db: Session = Depends(get_db)
):
    """List data sources with optional filtering"""
    query = db.query(Source)
    
    if source_type:
        query = query.filter(Source.source_type == source_type)
    if status:
        query = query.filter(Source.status == status)
    
    sources = query.offset(skip).limit(limit).all()
    return sources

@router.get("/{source_id}", response_model=SourceResponse)
async def get_source(source_id: str, db: Session = Depends(get_db)):
    """Get a specific source by ID"""
    source = db.query(Source).filter(Source.source_id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return source

@router.put("/{source_id}", response_model=SourceResponse)
async def update_source(source_id: str, source_update: SourceUpdate, db: Session = Depends(get_db)):
    """Update a source"""
    source = db.query(Source).filter(Source.source_id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    
    # Update fields
    if source_update.name is not None:
        source.name = source_update.name
    if source_update.description is not None:
        source.description = source_update.description
    if source_update.status is not None:
        source.status = source_update.status
    if source_update.connection_config is not None:
        source.connection_config = source_update.connection_config
    if source_update.authentication_config is not None:
        source.authentication_config = source_update.authentication_config
    if source_update.ingestion_schedule is not None:
        source.ingestion_schedule = source_update.ingestion_schedule
    if source_update.pii_detection_enabled is not None:
        source.pii_detection_enabled = source_update.pii_detection_enabled
    if source_update.pii_redaction_enabled is not None:
        source.pii_redaction_enabled = source_update.pii_redaction_enabled
    
    db.commit()
    db.refresh(source)
    return source

@router.post("/{source_id}/test")
async def test_source_connection(source_id: str, db: Session = Depends(get_db)):
    """Test connection to a data source"""
    source = db.query(Source).filter(Source.source_id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    
    # Create test connection task
    task_id = str(uuid.uuid4())
    
    if source.source_type == SourceType.EMAIL_IMAP:
        job_id = enqueue_task(
            task_type=TaskType.DATA_INGESTION,  # We'll use a special test mode
            task_id=task_id,
            queue_name="high",
            source_id=source.id,
            test_mode=True
        )
    else:
        raise HTTPException(status_code=400, detail=f"Testing not supported for {source.source_type.value}")
    
    return {
        "message": "Connection test started",
        "task_id": task_id,
        "job_id": job_id
    }

@router.post("/{source_id}/ingest")
async def start_ingestion(
    source_id: str, 
    max_messages: Optional[int] = None,
    search_criteria: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Start data ingestion for a source"""
    source = db.query(Source).filter(Source.source_id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    
    if source.status != SourceStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Source is not active")
    
    # Create ingestion task
    task_id = str(uuid.uuid4())
    
    parameters = {}
    if max_messages:
        parameters["max_messages"] = max_messages
    if search_criteria:
        parameters["search_criteria"] = search_criteria
    
    job_id = enqueue_task(
        task_type=TaskType.DATA_INGESTION,
        task_id=task_id,
        queue_name="long",  # Use long-running queue for ingestion
        source_id=source.id,
        **parameters
    )
    
    return {
        "message": "Data ingestion started",
        "task_id": task_id,
        "job_id": job_id,
        "source_type": source.source_type.value
    }

@router.delete("/{source_id}")
async def delete_source(source_id: str, db: Session = Depends(get_db)):
    """Delete a data source"""
    source = db.query(Source).filter(Source.source_id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    
    if source.total_documents > 0:
        raise HTTPException(
            status_code=400, 
            detail="Cannot delete source with processed documents. Archive it instead."
        )
    
    db.delete(source)
    db.commit()
    
    return {"message": "Source deleted"}

@router.get("/{source_id}/stats")
async def get_source_stats(source_id: str, db: Session = Depends(get_db)):
    """Get source statistics"""
    source = db.query(Source).filter(Source.source_id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    
    return {
        "source_id": source_id,
        "name": source.name,
        "source_type": source.source_type.value,
        "status": source.status.value,
        "total_documents": source.total_documents,
        "total_chunks": source.total_chunks,
        "last_ingestion": source.last_ingestion,
        "error_count": source.error_count,
        "last_error": source.last_error,
        "pii_detection_enabled": source.pii_detection_enabled,
        "pii_redaction_enabled": source.pii_redaction_enabled,
        "data_retention_days": source.data_retention_days
    }
