"""
Document model for storing and managing ingested documents
"""
from sqlalchemy import Column, String, Text, JSON, Integer, ForeignKey, Boolean, LargeBinary
from sqlalchemy.orm import relationship
from .base import BaseModel, generate_uuid


class Document(BaseModel):
    """
    Document model for storing ingested documents and their metadata
    """
    __tablename__ = "documents"
    
    # Basic document information
    document_id = Column(String(36), unique=True, index=True, default=generate_uuid, nullable=False)
    title = Column(String(500), nullable=True)
    filename = Column(String(255), nullable=True)
    file_extension = Column(String(10), nullable=True)
    mime_type = Column(String(100), nullable=True)
    
    # Source relationship
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False)
    external_id = Column(String(255), nullable=True)  # ID in the source system
    source_path = Column(String(1000), nullable=True)  # Path/URL in source system
    
    # Document content
    content = Column(Text, nullable=True)  # Extracted text content
    content_hash = Column(String(64), nullable=True, index=True)  # SHA-256 hash for deduplication
    raw_content = Column(LargeBinary, nullable=True)  # Original binary content (if small)
    
    # Storage information
    storage_path = Column(String(1000), nullable=True)  # Path in MinIO/S3
    file_size = Column(Integer, nullable=True)  # Size in bytes
    
    # Processing status
    is_processed = Column(Boolean, default=False)
    processing_error = Column(Text, nullable=True)
    chunk_count = Column(Integer, default=0)
    
    # PII and data governance
    contains_pii = Column(String(10), default="unknown")  # "true", "false", "unknown"
    pii_entities = Column(JSON, default=list)  # List of detected PII entities
    is_redacted = Column(Boolean, default=False)
    redacted_content = Column(Text, nullable=True)  # PII-redacted version
    
    # Document metadata
    author = Column(String(255), nullable=True)
    created_date = Column(String, nullable=True)  # Document creation date (ISO)
    modified_date = Column(String, nullable=True)  # Document modification date (ISO)
    language = Column(String(10), nullable=True)  # ISO language code
    
    # Email-specific fields (if applicable)
    email_from = Column(String(255), nullable=True)
    email_to = Column(JSON, default=list)  # List of recipients
    email_cc = Column(JSON, default=list)  # List of CC recipients
    email_subject = Column(String(500), nullable=True)
    email_message_id = Column(String(255), nullable=True)
    
    # Classification and tagging
    document_type = Column(String(100), nullable=True)  # "email", "document", "report", etc.
    classification = Column(String(50), default="internal")  # Data classification level
    tags = Column(JSON, default=list)  # Searchable tags
    extra_metadata = Column(JSON, default=dict)  # Additional structured metadata
    
    # Search and indexing
    search_vector = Column(Text, nullable=True)  # Full-text search vector
    keywords = Column(JSON, default=list)  # Extracted keywords
    
    # Relationships
    source = relationship("Source", back_populates="documents")
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Document(id={self.document_id}, title='{self.title}', source_id={self.source_id})>"
