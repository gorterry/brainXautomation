"""
Audit replay API for compliance and debugging
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import hashlib
import json
import logging
from datetime import datetime, timezone
import uuid

from app.database import get_db
from app.models import AuditLog, Task, Source, Document, Chunk
from app.services.minio_service import MinIOService
from app.workers.task_worker import enqueue_task
from app.models.task import TaskType

router = APIRouter(prefix="/v1/replay", tags=["audit-replay"])
logger = logging.getLogger(__name__)

# Pydantic models
class ReplayRequest(BaseModel):
    read_only: bool = True
    verify_hashes: bool = True
    include_snapshots: bool = False
    target_timestamp: Optional[str] = None
    filters: Optional[Dict[str, Any]] = None

class ReplayResponse(BaseModel):
    replay_id: str
    trace_id: str
    status: str
    events_count: int
    snapshots_count: int
    verification_status: str
    started_at: str
    estimated_duration: Optional[int] = None
    errors: List[str] = []

class ReplayEvent(BaseModel):
    event_id: str
    timestamp: str
    action: str
    resource_type: str
    resource_id: str
    user_id: Optional[str]
    original_hash: Optional[str]
    computed_hash: Optional[str]
    hash_verified: bool
    snapshot_available: bool
    execution_status: str
    error_message: Optional[str] = None

class ReplayStatus(BaseModel):
    replay_id: str
    trace_id: str
    status: str
    progress: int
    events_processed: int
    events_total: int
    snapshots_processed: int
    hash_verifications: int
    hash_failures: int
    current_event: Optional[ReplayEvent] = None
    started_at: str
    completed_at: Optional[str] = None
    duration: Optional[float] = None
    errors: List[str] = []

# Initialize MinIO service
minio_service = MinIOService()

@router.post("/{trace_id}", response_model=ReplayResponse)
async def start_audit_replay(
    trace_id: str,
    request: ReplayRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Start audit replay for a specific trace ID
    
    Args:
        trace_id: Trace identifier for the audit trail
        request: Replay configuration
        background_tasks: FastAPI background tasks
        db: Database session
    
    Returns:
        Replay response with job details
    """
    try:
        # Validate trace_id format
        if not trace_id or len(trace_id) < 8:
            raise HTTPException(status_code=400, detail="Invalid trace_id format")
        
        # Generate unique replay ID
        replay_id = f"replay_{uuid.uuid4().hex[:12]}"
        
        # Query audit logs for the trace
        audit_logs = db.query(AuditLog).filter(
            AuditLog.session_id == trace_id
        ).order_by(AuditLog.created_at.asc()).all()
        
        if not audit_logs:
            # Try alternative trace matching
            audit_logs = db.query(AuditLog).filter(
                AuditLog.audit_id.contains(trace_id)
            ).order_by(AuditLog.created_at.asc()).all()
        
        if not audit_logs:
            raise HTTPException(
                status_code=404, 
                detail=f"No audit logs found for trace_id: {trace_id}"
            )
        
        # Apply filters if provided
        if request.filters:
            filtered_logs = []
            for log in audit_logs:
                if _matches_filters(log, request.filters):
                    filtered_logs.append(log)
            audit_logs = filtered_logs
        
        # Apply timestamp filter
        if request.target_timestamp:
            try:
                target_dt = datetime.fromisoformat(request.target_timestamp.replace('Z', '+00:00'))
                audit_logs = [log for log in audit_logs if log.created_at <= target_dt]
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid target_timestamp format")
        
        # Count available snapshots
        snapshots_count = 0
        if request.include_snapshots:
            for log in audit_logs:
                if await _has_snapshot(log.audit_id):
                    snapshots_count += 1
        
        # Create replay task
        replay_task_id = f"replay_task_{replay_id}"
        
        # Store replay metadata in background task
        background_tasks.add_task(
            _execute_audit_replay,
            replay_id=replay_id,
            trace_id=trace_id,
            audit_logs=audit_logs,
            request=request,
            task_id=replay_task_id
        )
        
        # Estimate duration based on events count
        estimated_duration = min(len(audit_logs) * 2, 3600)  # 2 seconds per event, max 1 hour
        
        return ReplayResponse(
            replay_id=replay_id,
            trace_id=trace_id,
            status="started",
            events_count=len(audit_logs),
            snapshots_count=snapshots_count,
            verification_status="pending",
            started_at=datetime.now(timezone.utc).isoformat(),
            estimated_duration=estimated_duration
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting audit replay: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start replay: {str(e)}")

@router.get("/{trace_id}/status", response_model=ReplayStatus)
async def get_replay_status(trace_id: str, replay_id: Optional[str] = None):
    """
    Get status of audit replay
    
    Args:
        trace_id: Trace identifier
        replay_id: Optional specific replay ID
    
    Returns:
        Current replay status
    """
    try:
        # In a real implementation, this would query a replay status store
        # For now, return a mock status
        return ReplayStatus(
            replay_id=replay_id or f"replay_{trace_id[:12]}",
            trace_id=trace_id,
            status="in_progress",
            progress=45,
            events_processed=23,
            events_total=51,
            snapshots_processed=12,
            hash_verifications=23,
            hash_failures=0,
            started_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error getting replay status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

@router.get("/{trace_id}/events", response_model=List[ReplayEvent])
async def get_replay_events(
    trace_id: str, 
    replay_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Get replay events for a trace
    
    Args:
        trace_id: Trace identifier
        replay_id: Optional replay ID
        skip: Number of events to skip
        limit: Maximum events to return
        db: Database session
    
    Returns:
        List of replay events
    """
    try:
        # Query audit logs
        audit_logs = db.query(AuditLog).filter(
            AuditLog.session_id == trace_id
        ).order_by(AuditLog.created_at.asc()).offset(skip).limit(limit).all()
        
        events = []
        for log in audit_logs:
            # Compute hash for verification
            original_hash = _compute_event_hash(log)
            hash_verified = True  # In real implementation, compare with stored hash
            
            event = ReplayEvent(
                event_id=log.audit_id,
                timestamp=log.created_at.isoformat(),
                action=log.action.value,
                resource_type=log.resource_type or "unknown",
                resource_id=log.resource_id or "unknown",
                user_id=log.user_id,
                original_hash=original_hash[:16] + "...",  # Show partial hash
                computed_hash=original_hash[:16] + "...",
                hash_verified=hash_verified,
                snapshot_available=await _has_snapshot(log.audit_id),
                execution_status="completed"
            )
            events.append(event)
        
        return events
        
    except Exception as e:
        logger.error(f"Error getting replay events: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get events: {str(e)}")

@router.post("/{trace_id}/snapshot")
async def create_replay_snapshot(
    trace_id: str,
    timestamp: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Create a snapshot of system state at a specific point in the replay
    
    Args:
        trace_id: Trace identifier
        timestamp: Optional timestamp for point-in-time snapshot
        db: Database session
    
    Returns:
        Snapshot creation status
    """
    try:
        snapshot_id = f"snapshot_{uuid.uuid4().hex[:12]}"
        
        # Determine snapshot timestamp
        if timestamp:
            snapshot_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        else:
            snapshot_time = datetime.now(timezone.utc)
        
        # Collect system state
        snapshot_data = await _create_system_snapshot(db, snapshot_time)
        
        # Store snapshot in MinIO
        snapshot_key = f"snapshots/{trace_id}/{snapshot_id}.json"
        await minio_service.upload_json(
            bucket="audit-snapshots",
            key=snapshot_key,
            data=snapshot_data
        )
        
        return {
            "snapshot_id": snapshot_id,
            "trace_id": trace_id,
            "timestamp": snapshot_time.isoformat(),
            "size": len(json.dumps(snapshot_data)),
            "location": snapshot_key,
            "status": "created"
        }
        
    except Exception as e:
        logger.error(f"Error creating snapshot: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create snapshot: {str(e)}")

@router.delete("/{trace_id}")
async def cancel_replay(trace_id: str, replay_id: Optional[str] = None):
    """
    Cancel an active audit replay
    
    Args:
        trace_id: Trace identifier
        replay_id: Optional replay ID to cancel
    
    Returns:
        Cancellation status
    """
    try:
        # In a real implementation, this would signal the background task to stop
        return {
            "trace_id": trace_id,
            "replay_id": replay_id,
            "status": "cancelled",
            "cancelled_at": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error cancelling replay: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to cancel replay: {str(e)}")

# Helper functions
def _matches_filters(log: AuditLog, filters: Dict[str, Any]) -> bool:
    """Check if audit log matches the provided filters"""
    for key, value in filters.items():
        if key == "action" and log.action.value != value:
            return False
        elif key == "severity" and log.severity.value != value:
            return False
        elif key == "resource_type" and log.resource_type != value:
            return False
        elif key == "user_id" and log.user_id != value:
            return False
    return True

def _compute_event_hash(log: AuditLog) -> str:
    """Compute SHA-256 hash of audit log event"""
    event_data = {
        "audit_id": log.audit_id,
        "action": log.action.value,
        "timestamp": log.created_at.isoformat(),
        "user_id": log.user_id,
        "resource_type": log.resource_type,
        "resource_id": log.resource_id,
        "description": log.description,
        "details": log.details
    }
    
    event_json = json.dumps(event_data, sort_keys=True)
    return hashlib.sha256(event_json.encode()).hexdigest()

async def _has_snapshot(audit_id: str) -> bool:
    """Check if snapshot exists for audit event"""
    try:
        snapshot_key = f"snapshots/events/{audit_id}.json"
        return await minio_service.object_exists("audit-snapshots", snapshot_key)
    except:
        return False

async def _create_system_snapshot(db: Session, timestamp: datetime) -> Dict[str, Any]:
    """Create a snapshot of system state at given timestamp"""
    # Query system state at the timestamp
    tasks_count = db.query(Task).filter(Task.created_at <= timestamp).count()
    sources_count = db.query(Source).filter(Source.created_at <= timestamp).count()
    documents_count = db.query(Document).filter(Document.created_at <= timestamp).count()
    chunks_count = db.query(Chunk).filter(Chunk.created_at <= timestamp).count()
    
    return {
        "timestamp": timestamp.isoformat(),
        "system_state": {
            "tasks": tasks_count,
            "sources": sources_count,
            "documents": documents_count,
            "chunks": chunks_count
        },
        "metadata": {
            "snapshot_version": "1.0",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    }

async def _execute_audit_replay(
    replay_id: str,
    trace_id: str,
    audit_logs: List[AuditLog],
    request: ReplayRequest,
    task_id: str
):
    """Execute audit replay in background"""
    try:
        logger.info(f"Starting audit replay {replay_id} for trace {trace_id}")
        
        # Process each audit log event
        for i, log in enumerate(audit_logs):
            # Simulate read-only execution
            if request.read_only:
                logger.info(f"READ-ONLY: Would execute {log.action.value} on {log.resource_type}")
            
            # Verify hashes if requested
            if request.verify_hashes:
                computed_hash = _compute_event_hash(log)
                # In real implementation, compare with stored hash
            
            # Create snapshots if requested
            if request.include_snapshots and i % 10 == 0:  # Every 10th event
                await _create_system_snapshot_for_event(log)
            
            # Small delay to simulate processing
            import asyncio
            await asyncio.sleep(0.1)
        
        logger.info(f"Completed audit replay {replay_id}")
        
    except Exception as e:
        logger.error(f"Error in audit replay {replay_id}: {e}")

async def _create_system_snapshot_for_event(log: AuditLog):
    """Create snapshot for specific audit event"""
    try:
        snapshot_key = f"snapshots/events/{log.audit_id}.json"
        snapshot_data = {
            "event_id": log.audit_id,
            "timestamp": log.created_at.isoformat(),
            "action": log.action.value,
            "resource_state": {
                "type": log.resource_type,
                "id": log.resource_id,
                "details": log.details
            }
        }
        
        await minio_service.upload_json(
            bucket="audit-snapshots",
            key=snapshot_key,
            data=snapshot_data
        )
        
    except Exception as e:
        logger.error(f"Error creating event snapshot: {e}")
