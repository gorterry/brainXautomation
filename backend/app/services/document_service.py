"""
Document processing service with PII integration
"""
import logging
import hashlib
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.database import SessionLocal
from app.models import Document, Chunk, Source
from .pii_service import PIIService

logger = logging.getLogger(__name__)

class DocumentService:
    """
    Document processing and storage service
    """
    
    def __init__(self, pii_service: PIIService = None):
        self.pii_service = pii_service or PIIService()
    
    async def process_document(self, document_data: Dict[str, Any], source_id: int) -> Optional[Document]:
        """
        Process and store a document with PII detection
        
        Args:
            document_data: Document data from connector
            source_id: Source ID
            
        Returns:
            Created Document instance or None if duplicate/error
        """
        db = SessionLocal()
        try:
            # Check for duplicates by content hash
            existing_doc = db.query(Document).filter(
                Document.content_hash == document_data.get("content_hash"),
                Document.source_id == source_id
            ).first()
            
            if existing_doc:
                logger.debug(f"Duplicate document detected: {document_data.get('content_hash', '')[:8]}")
                return None
            
            # Analyze content for PII
            content = document_data.get("content", "")
            metadata = document_data.get("metadata", {})
            
            pii_analysis = await self.pii_service.analyze_document(content, metadata)
            
            # Create document record
            document = Document(
                document_id=document_data.get("document_id") or self._generate_document_id(),
                title=document_data.get("title"),
                filename=document_data.get("filename"),
                file_extension=document_data.get("file_extension"),
                mime_type=document_data.get("mime_type"),
                source_id=source_id,
                external_id=document_data.get("external_id"),
                source_path=document_data.get("source_path"),
                content=content,
                content_hash=document_data.get("content_hash"),
                file_size=document_data.get("file_size"),
                
                # PII analysis results
                contains_pii="true" if pii_analysis.get("contains_pii") else "false",
                pii_entities=pii_analysis.get("pii_entities", []),
                redacted_content=pii_analysis.get("redacted_content"),
                
                # Email-specific fields
                email_from=document_data.get("email_from"),
                email_to=document_data.get("email_to", []),
                email_cc=document_data.get("email_cc", []),
                email_subject=document_data.get("email_subject"),
                email_message_id=document_data.get("email_message_id"),
                
                # Metadata
                author=document_data.get("author"),
                created_date=document_data.get("created_date"),
                modified_date=document_data.get("modified_date"),
                language=document_data.get("language"),
                document_type=document_data.get("document_type", "unknown"),
                classification=document_data.get("classification", "internal"),
                tags=document_data.get("tags", []),
                metadata=metadata,
                
                # Processing status
                is_processed=False
            )
            
            db.add(document)
            db.commit()
            db.refresh(document)
            
            logger.info(f"Document processed: {document.document_id} (PII: {document.contains_pii})")
            return document
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error processing document: {e}")
            return None
        finally:
            db.close()
    
    async def create_chunks(self, document: Document, chunk_size: int = 1000, 
                          overlap: int = 100) -> List[Chunk]:
        """
        Create chunks from document content
        
        Args:
            document: Document to chunk
            chunk_size: Size of each chunk in characters
            overlap: Overlap between chunks
            
        Returns:
            List of created Chunk instances
        """
        db = SessionLocal()
        try:
            content = document.redacted_content or document.content
            if not content:
                return []
            
            # Simple text chunking (can be enhanced with semantic chunking)
            chunks_data = self._chunk_text(content, chunk_size, overlap)
            chunks = []
            
            for i, chunk_data in enumerate(chunks_data):
                # Analyze chunk for PII
                chunk_pii = await self.pii_service.detect_pii(chunk_data["content"])
                
                chunk = Chunk(
                    chunk_id=self._generate_chunk_id(document.document_id, i),
                    document_id=document.id,
                    chunk_index=i,
                    start_position=chunk_data["start"],
                    end_position=chunk_data["end"],
                    content=chunk_data["content"],
                    content_hash=self._generate_content_hash(chunk_data["content"]),
                    word_count=len(chunk_data["content"].split()),
                    character_count=len(chunk_data["content"]),
                    chunking_method="fixed_size",
                    overlap_size=overlap,
                    
                    # PII analysis
                    contains_pii="true" if chunk_pii.contains_pii else "false",
                    pii_entities=[
                        {"type": e.entity_type, "confidence": e.confidence} 
                        for e in chunk_pii.entities
                    ]
                )
                
                chunks.append(chunk)
            
            # Bulk insert chunks
            db.add_all(chunks)
            
            # Update document chunk count
            document.chunk_count = len(chunks)
            document.is_processed = True
            
            db.commit()
            
            logger.info(f"Created {len(chunks)} chunks for document {document.document_id}")
            return chunks
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating chunks for document {document.document_id}: {e}")
            return []
        finally:
            db.close()
    
    def _chunk_text(self, text: str, chunk_size: int, overlap: int) -> List[Dict[str, Any]]:
        """
        Split text into chunks with overlap
        
        Args:
            text: Text to chunk
            chunk_size: Size of each chunk
            overlap: Overlap between chunks
            
        Returns:
            List of chunk data dictionaries
        """
        if not text:
            return []
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = min(start + chunk_size, len(text))
            
            # Try to break at word boundaries
            if end < len(text):
                # Find the last space within the chunk
                last_space = text.rfind(' ', start, end)
                if last_space > start:
                    end = last_space
            
            chunk_content = text[start:end].strip()
            if chunk_content:
                chunks.append({
                    "content": chunk_content,
                    "start": start,
                    "end": end
                })
            
            # Move start position with overlap
            start = max(start + 1, end - overlap)
        
        return chunks
    
    def _generate_document_id(self) -> str:
        """Generate unique document ID"""
        import uuid
        return str(uuid.uuid4())
    
    def _generate_chunk_id(self, document_id: str, chunk_index: int) -> str:
        """Generate unique chunk ID"""
        import uuid
        return f"{document_id}_chunk_{chunk_index}_{str(uuid.uuid4())[:8]}"
    
    def _generate_content_hash(self, content: str) -> str:
        """Generate SHA-256 hash for content"""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    async def get_document_stats(self, source_id: Optional[int] = None) -> Dict[str, Any]:
        """Get document processing statistics"""
        db = SessionLocal()
        try:
            query = db.query(Document)
            if source_id:
                query = query.filter(Document.source_id == source_id)
            
            total_documents = query.count()
            processed_documents = query.filter(Document.is_processed == True).count()
            pii_documents = query.filter(Document.contains_pii == "true").count()
            
            # Chunk statistics
            chunk_query = db.query(Chunk)
            if source_id:
                chunk_query = chunk_query.join(Document).filter(Document.source_id == source_id)
            
            total_chunks = chunk_query.count()
            pii_chunks = chunk_query.filter(Chunk.contains_pii == "true").count()
            
            return {
                "total_documents": total_documents,
                "processed_documents": processed_documents,
                "pii_documents": pii_documents,
                "total_chunks": total_chunks,
                "pii_chunks": pii_chunks,
                "processing_rate": processed_documents / total_documents if total_documents > 0 else 0,
                "pii_rate": pii_documents / total_documents if total_documents > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error getting document stats: {e}")
            return {"error": str(e)}
        finally:
            db.close()
