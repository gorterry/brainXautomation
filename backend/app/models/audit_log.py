"""
Audit log model for compliance and tracking
"""
from sqlalchemy import Column, String, Text, Integer, ForeignKey, JSON, Enum
from sqlalchemy.orm import relationship
from .base import BaseModel, generate_uuid
import enum


class AuditAction(enum.Enum):
    """Audit action enumeration"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"
    APPROVE = "approve"
    REJECT = "reject"
    LOGIN = "login"
    LOGOUT = "logout"
    ACCESS_DENIED = "access_denied"


class AuditSeverity(enum.Enum):
    """Audit severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditLog(BaseModel):
    """
    Audit log model for tracking all system activities
    """
    __tablename__ = "audit_logs"
    
    # Basic audit information
    audit_id = Column(String(36), unique=True, index=True, default=generate_uuid, nullable=False)
    action = Column(Enum(AuditAction), nullable=False)
    severity = Column(Enum(AuditSeverity), default=AuditSeverity.INFO, nullable=False)
    
    # User and session information
    user_id = Column(String(255), nullable=True)  # Keycloak user ID
    username = Column(String(255), nullable=True)
    session_id = Column(String(255), nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    user_agent = Column(Text, nullable=True)
    
    # Resource information
    resource_type = Column(String(100), nullable=True)  # e.g., "task", "document", "source"
    resource_id = Column(String(255), nullable=True)
    resource_name = Column(String(255), nullable=True)
    
    # Task reference (if applicable)
    task_id = Column(String(36), ForeignKey("tasks.task_id"), nullable=True)
    
    # Audit details
    description = Column(Text, nullable=False)
    details = Column(JSON, default=dict)  # Additional structured data
    
    # Request/response information
    request_method = Column(String(10), nullable=True)  # HTTP method
    request_path = Column(String(500), nullable=True)
    response_status = Column(Integer, nullable=True)
    
    # Data sensitivity flags
    contains_pii = Column(String, default="false", nullable=False)  # "true", "false", "unknown"
    data_classification = Column(String(50), default="internal")  # "public", "internal", "confidential", "restricted"
    
    # Relationships
    task = relationship("Task", back_populates="audit_logs")
    
    def __repr__(self):
        return f"<AuditLog(id={self.audit_id}, action={self.action.value}, user={self.username})>"
