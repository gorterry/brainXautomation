"""
Base model with common fields and utilities
"""
from sqlalchemy import Column, Integer, DateTime, String
from sqlalchemy.sql import func
from app.database import Base
import uuid


class BaseModel(Base):
    """Abstract base model with common fields"""
    __abstract__ = True
    
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<{self.__class__.__name__}(id={self.id})>"


def generate_uuid() -> str:
    """Generate a UUID string"""
    return str(uuid.uuid4())
