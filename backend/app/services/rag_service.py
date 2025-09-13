"""
RAG (Retrieval-Augmented Generation) service with vector search
"""
import logging
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session
import time

from backend.app.database import SessionLocal
from backend.app.models import Document, Chunk, Source
from .llm_service import OllamaService

logger = logging.getLogger(__name__)

class RAGService:
    """
    RAG service combining vector search with LLM generation
    """
    
    def __init__(self, embedding_model: str = "all-MiniLM-L6-v2", ollama_service: OllamaService = None):
        self.embedding_model_name = embedding_model
        self.embedding_model = None
        self.ollama_service = ollama_service or OllamaService()
        
        # RAG configuration
        self.max_chunks_per_query = 10
        self.similarity_threshold = 0.3
        self.max_context_length = 6000
        
        # Initialize embedding model
        self._initialize_embedding_model()
    
    def _initialize_embedding_model(self):
        """Initialize sentence transformer model"""
        try:
            self.embedding_model = SentenceTransformer(self.embedding_model_name)
            logger.info(f"✅ Embedding model loaded: {self.embedding_model_name}")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            self.embedding_model = None
    
    def generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for texts
        
        Args:
            texts: List of texts to embed
            
        Returns:
            Numpy array of embeddings
        """
        if not self.embedding_model:
            raise Exception("Embedding model not available")
        
        try:
            embeddings = self.embedding_model.encode(texts, convert_to_numpy=True)
            return embeddings
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise
    
    def compute_similarity(self, query_embedding: np.ndarray, chunk_embeddings: List[np.ndarray]) -> List[float]:
        """
        Compute cosine similarity between query and chunks
        
        Args:
            query_embedding: Query embedding vector
            chunk_embeddings: List of chunk embedding vectors
            
        Returns:
            List of similarity scores
        """
        similarities = []
        
        for chunk_embedding in chunk_embeddings:
            if chunk_embedding is not None and len(chunk_embedding) > 0:
                # Cosine similarity
                dot_product = np.dot(query_embedding, chunk_embedding)
                norm_query = np.linalg.norm(query_embedding)
                norm_chunk = np.linalg.norm(chunk_embedding)
                
                if norm_query > 0 and norm_chunk > 0:
                    similarity = dot_product / (norm_query * norm_chunk)
                    similarities.append(float(similarity))
                else:
                    similarities.append(0.0)
            else:
                similarities.append(0.0)
        
        return similarities
    
    async def retrieve_relevant_chunks(
        self,
        query: str,
        source_ids: Optional[List[int]] = None,
        limit: int = None,
        similarity_threshold: float = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant chunks using vector similarity
        
        Args:
            query: Search query
            source_ids: Optional list of source IDs to filter
            limit: Maximum number of chunks to return
            similarity_threshold: Minimum similarity threshold
            
        Returns:
            List of relevant chunks with similarity scores
        """
        if not self.embedding_model:
            # Fallback to text search if embeddings not available
            return await self._fallback_text_search(query, source_ids, limit)
        
        start_time = time.time()
        db = SessionLocal()
        
        try:
            # Generate query embedding
            query_embedding = self.generate_embeddings([query])[0]
            
            # Build database query
            chunk_query = db.query(Chunk).join(Document)
            
            if source_ids:
                chunk_query = chunk_query.filter(Document.source_id.in_(source_ids))
            
            # Get chunks with embeddings
            chunks = chunk_query.filter(
                Chunk.embedding_vector.isnot(None)
            ).limit(1000).all()  # Limit initial retrieval
            
            if not chunks:
                logger.warning("No chunks with embeddings found")
                return []
            
            # Compute similarities
            chunk_embeddings = [
                np.array(chunk.embedding_vector) if chunk.embedding_vector else None 
                for chunk in chunks
            ]
            
            similarities = self.compute_similarity(query_embedding, chunk_embeddings)
            
            # Combine chunks with similarities
            chunk_similarities = [
                (chunk, similarity) for chunk, similarity in zip(chunks, similarities)
                if similarity >= (similarity_threshold or self.similarity_threshold)
            ]
            
            # Sort by similarity (descending)
            chunk_similarities.sort(key=lambda x: x[1], reverse=True)
            
            # Limit results
            max_results = limit or self.max_chunks_per_query
            top_chunks = chunk_similarities[:max_results]
            
            # Format results
            results = []
            for chunk, similarity in top_chunks:
                document = chunk.document
                results.append({
                    "chunk_id": chunk.chunk_id,
                    "document_id": document.document_id,
                    "title": document.title,
                    "content": chunk.content,
                    "similarity_score": similarity,
                    "source_path": document.source_path,
                    "document_type": document.document_type,
                    "chunk_index": chunk.chunk_index,
                    "word_count": chunk.word_count,
                    "created_at": chunk.created_at.isoformat(),
                    "metadata": {
                        "contains_pii": chunk.contains_pii,
                        "quality_score": chunk.quality_score,
                        "source_id": document.source_id
                    }
                })
            
            processing_time = time.time() - start_time
            logger.info(
                f"Retrieved {len(results)} chunks in {processing_time:.2f}s "
                f"(avg similarity: {np.mean([r['similarity_score'] for r in results]):.3f})"
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Chunk retrieval failed: {e}")
            return []
        finally:
            db.close()
    
    async def _fallback_text_search(
        self,
        query: str,
        source_ids: Optional[List[int]] = None,
        limit: int = None
    ) -> List[Dict[str, Any]]:
        """
        Fallback text search when embeddings are not available
        """
        db = SessionLocal()
        try:
            # Simple text search using LIKE
            query_terms = query.lower().split()
            
            chunk_query = db.query(Chunk).join(Document)
            
            if source_ids:
                chunk_query = chunk_query.filter(Document.source_id.in_(source_ids))
            
            # Search in content
            for term in query_terms[:3]:  # Limit to first 3 terms
                chunk_query = chunk_query.filter(
                    Chunk.content.ilike(f"%{term}%")
                )
            
            chunks = chunk_query.limit(limit or self.max_chunks_per_query).all()
            
            # Format results (without similarity scores)
            results = []
            for chunk in chunks:
                document = chunk.document
                results.append({
                    "chunk_id": chunk.chunk_id,
                    "document_id": document.document_id,
                    "title": document.title,
                    "content": chunk.content,
                    "similarity_score": 0.5,  # Default score for text search
                    "source_path": document.source_path,
                    "document_type": document.document_type,
                    "chunk_index": chunk.chunk_index,
                    "word_count": chunk.word_count,
                    "created_at": chunk.created_at.isoformat(),
                    "metadata": {
                        "contains_pii": chunk.contains_pii,
                        "quality_score": chunk.quality_score,
                        "source_id": document.source_id,
                        "search_method": "text_fallback"
                    }
                })
            
            logger.info(f"Fallback text search returned {len(results)} chunks")
            return results
            
        except Exception as e:
            logger.error(f"Fallback text search failed: {e}")
            return []
        finally:
            db.close()
    
    async def rag_query(
        self,
        query: str,
        source_ids: Optional[List[int]] = None,
        template_type: str = "qa",
        model: str = None,
        temperature: float = 0.7,
        max_chunks: int = None,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Perform complete RAG query (retrieve + generate)
        
        Args:
            query: User query
            source_ids: Optional source filtering
            template_type: Prompt template type
            model: LLM model to use
            temperature: Generation temperature
            max_chunks: Maximum chunks to retrieve
            stream: Whether to stream response
            
        Returns:
            RAG response with context and generation
        """
        start_time = time.time()
        
        try:
            # Step 1: Retrieve relevant chunks
            relevant_chunks = await self.retrieve_relevant_chunks(
                query=query,
                source_ids=source_ids,
                limit=max_chunks or self.max_chunks_per_query
            )
            
            if not relevant_chunks:
                return {
                    "type": "no_context",
                    "response": "I couldn't find relevant information to answer your question.",
                    "query": query,
                    "chunks_found": 0,
                    "processing_time": time.time() - start_time
                }
            
            # Step 2: Generate response using LLM
            rag_result = await self.ollama_service.rag_query(
                query=query,
                context_documents=relevant_chunks,
                template_type=template_type,
                model=model,
                temperature=temperature,
                stream=stream
            )
            
            # Add retrieval metadata
            rag_result.update({
                "retrieval_time": time.time() - start_time,
                "chunks_retrieved": len(relevant_chunks),
                "avg_similarity": np.mean([c["similarity_score"] for c in relevant_chunks]) if relevant_chunks else 0,
                "source_ids_used": list(set([c["metadata"]["source_id"] for c in relevant_chunks])),
                "embedding_model": self.embedding_model_name
            })
            
            return rag_result
            
        except Exception as e:
            logger.error(f"RAG query failed: {e}")
            return {
                "type": "error",
                "error": str(e),
                "query": query,
                "processing_time": time.time() - start_time
            }
    
    async def update_chunk_embeddings(self, chunk_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Update embeddings for chunks
        
        Args:
            chunk_ids: Optional list of specific chunk IDs to update
            
        Returns:
            Update statistics
        """
        if not self.embedding_model:
            return {"error": "Embedding model not available"}
        
        db = SessionLocal()
        start_time = time.time()
        
        try:
            # Get chunks to update
            query = db.query(Chunk)
            
            if chunk_ids:
                query = query.filter(Chunk.chunk_id.in_(chunk_ids))
            else:
                # Update chunks without embeddings
                query = query.filter(Chunk.embedding_vector.is_(None))
            
            chunks = query.limit(1000).all()  # Process in batches
            
            if not chunks:
                return {
                    "message": "No chunks to update",
                    "chunks_processed": 0,
                    "processing_time": time.time() - start_time
                }
            
            # Generate embeddings in batches
            batch_size = 50
            updated_count = 0
            
            for i in range(0, len(chunks), batch_size):
                batch = chunks[i:i + batch_size]
                texts = [chunk.content for chunk in batch]
                
                try:
                    embeddings = self.generate_embeddings(texts)
                    
                    # Update chunks with embeddings
                    for chunk, embedding in zip(batch, embeddings):
                        chunk.embedding_vector = embedding.tolist()
                        chunk.embedding_model = self.embedding_model_name
                        chunk.embedding_dimension = len(embedding)
                    
                    updated_count += len(batch)
                    
                    # Commit batch
                    db.commit()
                    
                    logger.info(f"Updated embeddings for batch {i//batch_size + 1}, {updated_count}/{len(chunks)} chunks")
                    
                except Exception as e:
                    logger.error(f"Failed to update batch {i//batch_size + 1}: {e}")
                    db.rollback()
                    continue
            
            processing_time = time.time() - start_time
            
            return {
                "message": "Embeddings updated successfully",
                "chunks_processed": updated_count,
                "total_chunks": len(chunks),
                "processing_time": processing_time,
                "embedding_model": self.embedding_model_name,
                "embedding_dimension": self.embedding_model.get_sentence_embedding_dimension() if self.embedding_model else None
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Embedding update failed: {e}")
            return {
                "error": str(e),
                "chunks_processed": 0,
                "processing_time": time.time() - start_time
            }
        finally:
            db.close()
    
    async def get_rag_stats(self) -> Dict[str, Any]:
        """Get RAG service statistics"""
        db = SessionLocal()
        try:
            # Count chunks with embeddings
            total_chunks = db.query(Chunk).count()
            chunks_with_embeddings = db.query(Chunk).filter(
                Chunk.embedding_vector.isnot(None)
            ).count()
            
            # Count by embedding model
            embedding_models = db.query(Chunk.embedding_model).distinct().all()
            model_counts = {}
            for model_row in embedding_models:
                if model_row[0]:
                    count = db.query(Chunk).filter(Chunk.embedding_model == model_row[0]).count()
                    model_counts[model_row[0]] = count
            
            return {
                "total_chunks": total_chunks,
                "chunks_with_embeddings": chunks_with_embeddings,
                "embedding_coverage": chunks_with_embeddings / total_chunks if total_chunks > 0 else 0,
                "current_embedding_model": self.embedding_model_name,
                "embedding_models_used": model_counts,
                "similarity_threshold": self.similarity_threshold,
                "max_chunks_per_query": self.max_chunks_per_query,
                "ollama_available": self.ollama_service is not None
            }
            
        except Exception as e:
            return {"error": str(e)}
        finally:
            db.close()
