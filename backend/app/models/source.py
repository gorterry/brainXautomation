"""
Source model for data source connections and management
"""
from sqlalchemy import Column, String, Text, JSON, Boolean, Enum, Integer
from sqlalchemy.orm import relationship
from .base import BaseModel, generate_uuid
import enum


class SourceType(enum.Enum):
    """Data source type enumeration"""
    EMAIL_IMAP = "email_imap"
    EMAIL_EXCHANGE = "email_exchange"
    MICROSOFT_GRAPH = "microsoft_graph"
    GOOGLE_WORKSPACE = "google_workspace"
    SHAREPOINT = "sharepoint"
    FILE_SYSTEM = "file_system"
    DATABASE = "database"
    API_ENDPOINT = "api_endpoint"
    WEBHOOK = "webhook"
    RSS_FEED = "rss_feed"


class SourceStatus(enum.Enum):
    """Source connection status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    TESTING = "testing"
    CONFIGURING = "configuring"


class Source(BaseModel):
    """
    Data source model for managing external data connections
    """
    __tablename__ = "sources"
    
    # Basic source information
    source_id = Column(String(36), unique=True, index=True, default=generate_uuid, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    source_type = Column(Enum(SourceType), nullable=False)
    status = Column(Enum(SourceStatus), default=SourceStatus.CONFIGURING, nullable=False)
    
    # Connection configuration
    connection_config = Column(JSON, default=dict)  # Source-specific connection parameters
    authentication_config = Column(JSON, default=dict)  # Encrypted auth credentials
    
    # Data processing settings
    ingestion_schedule = Column(String(100), nullable=True)  # Cron expression
    last_ingestion = Column(String, nullable=True)  # ISO timestamp
    next_ingestion = Column(String, nullable=True)  # ISO timestamp
    
    # Data governance
    pii_detection_enabled = Column(Boolean, default=True)
    pii_redaction_enabled = Column(Boolean, default=True)
    data_retention_days = Column(Integer, default=365)
    
    # Processing statistics
    total_documents = Column(Integer, default=0)
    total_chunks = Column(Integer, default=0)
    last_error = Column(Text, nullable=True)
    error_count = Column(Integer, default=0)
    
    # Access control
    owner_id = Column(String(255), nullable=True)  # Keycloak user ID
    allowed_users = Column(JSON, default=list)  # List of user IDs with access
    allowed_roles = Column(JSON, default=list)  # List of roles with access
    
    # Metadata and tags
    tags = Column(JSON, default=list)  # Searchable tags
    extra_metadata = Column(JSON, default=dict)  # Additional metadata
    
    # Relationships
    tasks = relationship("Task", back_populates="source")
    documents = relationship("Document", back_populates="source")
    
    def __repr__(self):
        return f"<Source(id={self.source_id}, name='{self.name}', type={self.source_type.value})>"
