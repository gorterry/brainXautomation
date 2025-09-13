"""
Chunk model for document chunks and embeddings
"""
from sqlalchemy import Column, String, Text, JSON, Integer, ForeignKey, Boolean, Float, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import ARRAY
from .base import BaseModel, generate_uuid


class Chunk(BaseModel):
    """
    Chunk model for storing document chunks and their vector embeddings
    """
    __tablename__ = "chunks"
    
    # Basic chunk information
    chunk_id = Column(String(36), unique=True, index=True, default=generate_uuid, nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    
    # Chunk positioning
    chunk_index = Column(Integer, nullable=False)  # Position within document
    start_position = Column(Integer, nullable=True)  # Character start position
    end_position = Column(Integer, nullable=True)  # Character end position
    
    # Chunk content
    content = Column(Text, nullable=False)  # Chunk text content
    content_hash = Column(String(64), nullable=True, index=True)  # SHA-256 hash
    word_count = Column(Integer, nullable=True)
    character_count = Column(Integer, nullable=True)
    
    # Chunking strategy metadata
    chunking_method = Column(String(100), default="sentence")  # "sentence", "paragraph", "fixed_size", "semantic"
    overlap_size = Column(Integer, default=0)  # Overlap with adjacent chunks
    
    # Vector embeddings
    embedding_model = Column(String(100), nullable=True)  # Model used for embeddings
    embedding_dimension = Column(Integer, nullable=True)  # Embedding vector dimension
    embedding_vector = Column(ARRAY(Float), nullable=True)  # Dense vector representation
    
    # Semantic information
    summary = Column(Text, nullable=True)  # AI-generated chunk summary
    keywords = Column(JSON, default=list)  # Extracted keywords
    entities = Column(JSON, default=list)  # Named entities
    topics = Column(JSON, default=list)  # Topic classifications
    
    # PII and data governance
    contains_pii = Column(String(10), default="unknown")  # "true", "false", "unknown"
    pii_entities = Column(JSON, default=list)  # Detected PII in this chunk
    is_redacted = Column(Boolean, default=False)
    redacted_content = Column(Text, nullable=True)  # PII-redacted version
    
    # Quality and relevance scores
    quality_score = Column(Float, nullable=True)  # Content quality score (0.0-1.0)
    relevance_score = Column(Float, nullable=True)  # Relevance to document (0.0-1.0)
    information_density = Column(Float, nullable=True)  # Information density score
    
    # Processing metadata
    processing_metadata = Column(JSON, default=dict)  # Processing-specific data
    language = Column(String(10), nullable=True)  # Detected language
    
    # Search and retrieval optimization
    search_vector = Column(Text, nullable=True)  # Full-text search vector
    boost_factor = Column(Float, default=1.0)  # Search result boosting
    
    # Relationships
    document = relationship("Document", back_populates="chunks")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_chunk_document_index', 'document_id', 'chunk_index'),
        Index('idx_chunk_content_hash', 'content_hash'),
        Index('idx_chunk_embedding_model', 'embedding_model'),
    )
    
    def __repr__(self):
        return f"<Chunk(id={self.chunk_id}, document_id={self.document_id}, index={self.chunk_index})>"
