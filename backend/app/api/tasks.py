"""
Task management API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import uuid

from app.database import get_db
from app.models import Task
from app.models.task import TaskStatus, TaskType
from app.workers.redis_client import get_worker_stats
from app.workers.task_worker import enqueue_task

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

# Pydantic models for API
class TaskCreate(BaseModel):
    name: str
    description: Optional[str] = None
    task_type: TaskType
    priority: int = 5
    source_id: Optional[int] = None
    parameters: dict = {}
    requires_approval: bool = False

class TaskResponse(BaseModel):
    id: int
    task_id: str
    name: str
    description: Optional[str]
    task_type: TaskType
    status: TaskStatus
    priority: int
    progress: int
    source_id: Optional[int]
    parameters: dict
    result: Optional[dict]
    error_message: Optional[str]
    requires_approval: bool
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

class TaskUpdate(BaseModel):
    status: Optional[TaskStatus] = None
    progress: Optional[int] = None
    result: Optional[dict] = None
    error_message: Optional[str] = None

@router.post("/", response_model=TaskResponse)
async def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    """
    Create a new task and optionally enqueue it for processing
    """
    try:
        # Create task in database
        db_task = Task(
            task_id=str(uuid.uuid4()),
            name=task.name,
            description=task.description,
            task_type=task.task_type,
            priority=task.priority,
            source_id=task.source_id,
            parameters=task.parameters,
            requires_approval=task.requires_approval
        )
        
        db.add(db_task)
        db.commit()
        db.refresh(db_task)
        
        # Enqueue task for processing (unless it requires approval)
        if not task.requires_approval:
            queue_name = "high" if task.priority <= 3 else "default"
            
            # Select appropriate queue based on task type
            if task.task_type == TaskType.EMAIL_PROCESSING:
                queue_name = "email"
            elif task.task_type == TaskType.EMBEDDING_GENERATION:
                queue_name = "embedding"
            elif task.task_type == TaskType.WORKFLOW_EXECUTION:
                queue_name = "workflow"
            elif task.task_type == TaskType.DATA_INGESTION:
                queue_name = "long"
            
            job_id = enqueue_task(
                task_type=task.task_type,
                task_id=db_task.task_id,
                queue_name=queue_name,
                **task.parameters
            )
            
            if job_id:
                # Update task with job information
                db_task.parameters["job_id"] = job_id
                db.commit()
        
        return db_task
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create task: {str(e)}")

@router.get("/", response_model=List[TaskResponse])
async def list_tasks(
    skip: int = 0,
    limit: int = 100,
    status: Optional[TaskStatus] = None,
    task_type: Optional[TaskType] = None,
    db: Session = Depends(get_db)
):
    """
    List tasks with optional filtering
    """
    query = db.query(Task)
    
    if status:
        query = query.filter(Task.status == status)
    if task_type:
        query = query.filter(Task.task_type == task_type)
    
    tasks = query.offset(skip).limit(limit).all()
    return tasks

@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str, db: Session = Depends(get_db)):
    """
    Get a specific task by ID
    """
    task = db.query(Task).filter(Task.task_id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: str, task_update: TaskUpdate, db: Session = Depends(get_db)):
    """
    Update a task
    """
    task = db.query(Task).filter(Task.task_id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Update fields
    if task_update.status is not None:
        task.status = task_update.status
    if task_update.progress is not None:
        task.progress = task_update.progress
    if task_update.result is not None:
        task.result = task_update.result
    if task_update.error_message is not None:
        task.error_message = task_update.error_message
    
    db.commit()
    db.refresh(task)
    return task

@router.post("/{task_id}/approve")
async def approve_task(task_id: str, approved_by: str, db: Session = Depends(get_db)):
    """
    Approve a task that requires approval
    """
    task = db.query(Task).filter(Task.task_id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if not task.requires_approval:
        raise HTTPException(status_code=400, detail="Task does not require approval")
    
    if task.status != TaskStatus.PENDING:
        raise HTTPException(status_code=400, detail="Task is not in pending status")
    
    # Update approval status
    task.approved_by = approved_by
    task.approved_at = str(uuid.uuid4())  # Should be timestamp in real implementation
    
    # Enqueue the approved task
    queue_name = "high" if task.priority <= 3 else "default"
    job_id = enqueue_task(
        task_type=task.task_type,
        task_id=task.task_id,
        queue_name=queue_name,
        **task.parameters
    )
    
    if job_id:
        task.parameters["job_id"] = job_id
    
    db.commit()
    return {"message": "Task approved and enqueued", "job_id": job_id}

@router.delete("/{task_id}")
async def cancel_task(task_id: str, db: Session = Depends(get_db)):
    """
    Cancel a task
    """
    task = db.query(Task).filter(Task.task_id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
        raise HTTPException(status_code=400, detail="Cannot cancel completed or failed task")
    
    task.status = TaskStatus.CANCELLED
    db.commit()
    return {"message": "Task cancelled"}

@router.get("/stats/workers")
async def get_worker_statistics():
    """
    Get worker and queue statistics
    """
    return get_worker_stats()
