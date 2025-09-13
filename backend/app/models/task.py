"""
Task model for workflow and automation tasks
"""
from sqlalchemy import Column, String, Text, Enum, Integer, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from .base import BaseModel, generate_uuid
import enum


class TaskStatus(enum.Enum):
    """Task status enumeration"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskType(enum.Enum):
    """Task type enumeration"""
    DATA_INGESTION = "data_ingestion"
    EMAIL_PROCESSING = "email_processing"
    DOCUMENT_ANALYSIS = "document_analysis"
    WORKFLOW_EXECUTION = "workflow_execution"
    REPORT_GENERATION = "report_generation"
    PII_REDACTION = "pii_redaction"
    EMBEDDING_GENERATION = "embedding_generation"


class Task(BaseModel):
    """
    Task model for tracking all automation tasks
    """
    __tablename__ = "tasks"
    
    # Basic task information
    task_id = Column(String(36), unique=True, index=True, default=generate_uuid, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    task_type = Column(Enum(TaskType), nullable=False)
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    
    # Task execution details
    priority = Column(Integer, default=5)  # 1=highest, 10=lowest
    progress = Column(Integer, default=0)  # 0-100 percentage
    
    # Relationships and references
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=True)
    parent_task_id = Column(String(36), ForeignKey("tasks.task_id"), nullable=True)
    workflow_id = Column(String(255), nullable=True)  # n8n workflow reference
    
    # Task configuration and results
    parameters = Column(JSON, default=dict)  # Task-specific parameters
    result = Column(JSON, nullable=True)     # Task execution result
    error_message = Column(Text, nullable=True)
    
    # Human-in-the-loop
    requires_approval = Column(Boolean, default=False)
    approved_by = Column(String(255), nullable=True)
    approved_at = Column(String, nullable=True)  # ISO timestamp
    
    # Relationships
    source = relationship("Source", back_populates="tasks")
    parent_task = relationship("Task", remote_side="Task.task_id", back_populates="subtasks")
    subtasks = relationship("Task", back_populates="parent_task")
    audit_logs = relationship("AuditLog", back_populates="task")
    
    def __repr__(self):
        return f"<Task(id={self.task_id}, name='{self.name}', status={self.status.value})>"
