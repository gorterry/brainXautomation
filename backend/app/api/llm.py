"""
LLM and RAG API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import json
import time

from app.database import get_db
from app.services.llm_service import OllamaService, ModelSize
from app.services.rag_service import RAGService
from app.workers.task_worker import enqueue_task
from app.models.task import TaskType

router = APIRouter(prefix="/api/llm", tags=["llm"])

# Initialize services
ollama_service = OllamaService()
rag_service = RAGService(ollama_service=ollama_service)

# Pydantic models
class ChatRequest(BaseModel):
    message: str
    model: Optional[str] = None
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = None
    system_prompt: Optional[str] = None
    stream: bool = False

class RAGQueryRequest(BaseModel):
    query: str
    source_ids: Optional[List[int]] = None
    template_type: str = "qa"  # qa, summarization, analysis, email_draft
    model: Optional[str] = None
    temperature: float = 0.7
    max_chunks: Optional[int] = None
    stream: bool = False

class SummarizeRequest(BaseModel):
    document_ids: List[str]
    summary_type: str = "comprehensive"  # comprehensive, brief, bullet_points
    max_length: int = 500
    model: Optional[str] = None

@router.get("/health")
async def health_check():
    """Check LLM service health"""
    health = await ollama_service.health_check()
    return health

@router.get("/models")
async def list_models():
    """List available models"""
    try:
        health = await ollama_service.health_check()
        if health["status"] == "healthy":
            return {
                "available_models": health["available_models"],
                "default_model": ollama_service.default_model,
                "model_configs": list(ollama_service.model_configs.keys()),
                "supported_sizes": [size.value for size in ModelSize]
            }
        else:
            raise HTTPException(status_code=503, detail=health)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/pull/{model_name}")
async def pull_model(model_name: str):
    """Pull a model from Ollama registry"""
    async def stream_pull():
        async for progress in ollama_service.pull_model(model_name):
            yield f"data: {json.dumps(progress)}\n\n"
    
    return StreamingResponse(
        stream_pull(),
        media_type="text/plain",
        headers={"Cache-Control": "no-cache"}
    )

@router.post("/chat")
async def chat(request: ChatRequest):
    """Chat with LLM"""
    try:
        if request.stream:
            async def stream_chat():
                async for chunk in ollama_service._stream_response(
                    {
                        "model": request.model or ollama_service.default_model,
                        "prompt": request.message,
                        "stream": True,
                        "system": request.system_prompt,
                        "options": {
                            "temperature": request.temperature,
                            "num_predict": request.max_tokens or 2048
                        }
                    },
                    0
                ):
                    if not chunk.startswith("[METADATA]"):
                        yield f"data: {json.dumps({'content': chunk})}\n\n"
                    else:
                        # Send final metadata
                        metadata_json = chunk.replace("[METADATA]", "").replace("[/METADATA]", "")
                        yield f"data: {metadata_json}\n\n"
                
                yield "data: [DONE]\n\n"
            
            return StreamingResponse(
                stream_chat(),
                media_type="text/plain",
                headers={"Cache-Control": "no-cache"}
            )
        else:
            response = await ollama_service.generate_response(
                prompt=request.message,
                model=request.model,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                system_prompt=request.system_prompt
            )
            
            return {
                "response": response.content,
                "model": response.model,
                "tokens": {
                    "prompt": response.prompt_tokens,
                    "completion": response.completion_tokens,
                    "total": response.total_tokens
                },
                "processing_time": response.processing_time,
                "temperature": response.temperature
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/rag")
async def rag_query(request: RAGQueryRequest):
    """Perform RAG query"""
    try:
        if request.stream:
            result = await rag_service.rag_query(
                query=request.query,
                source_ids=request.source_ids,
                template_type=request.template_type,
                model=request.model,
                temperature=request.temperature,
                max_chunks=request.max_chunks,
                stream=True
            )
            
            if result["type"] == "stream":
                async def stream_rag():
                    # Send initial context info
                    context_info = {
                        "type": "context",
                        "chunks_retrieved": result["rag_context"].total_chunks,
                        "documents_used": len(result["rag_context"].documents),
                        "retrieval_score": result["rag_context"].retrieval_score
                    }
                    yield f"data: {json.dumps(context_info)}\n\n"
                    
                    # Stream the actual response
                    async for chunk in result["generator"]:
                        if not chunk.startswith("[METADATA]"):
                            yield f"data: {json.dumps({'content': chunk})}\n\n"
                        else:
                            # Send final metadata
                            metadata_json = chunk.replace("[METADATA]", "").replace("[/METADATA]", "")
                            yield f"data: {metadata_json}\n\n"
                    
                    yield "data: [DONE]\n\n"
                
                return StreamingResponse(
                    stream_rag(),
                    media_type="text/plain",
                    headers={"Cache-Control": "no-cache"}
                )
            else:
                return result
        else:
            result = await rag_service.rag_query(
                query=request.query,
                source_ids=request.source_ids,
                template_type=request.template_type,
                model=request.model,
                temperature=request.temperature,
                max_chunks=request.max_chunks,
                stream=False
            )
            
            return result
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/summarize")
async def summarize_documents(request: SummarizeRequest, db: Session = Depends(get_db)):
    """Summarize documents"""
    try:
        from backend.app.models import Document
        
        # Get documents
        documents = db.query(Document).filter(
            Document.document_id.in_(request.document_ids)
        ).all()
        
        if not documents:
            raise HTTPException(status_code=404, detail="No documents found")
        
        # Format documents for summarization
        doc_data = []
        for doc in documents:
            doc_data.append({
                "title": doc.title or "Untitled",
                "content": doc.redacted_content or doc.content or "",
                "document_type": doc.document_type,
                "source": doc.source_path
            })
        
        # Generate summary
        result = await ollama_service.summarize_documents(
            documents=doc_data,
            summary_type=request.summary_type,
            max_length=request.max_length,
            model=request.model
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/embeddings/update")
async def update_embeddings(chunk_ids: Optional[List[str]] = None, background_tasks: BackgroundTasks = None):
    """Update chunk embeddings"""
    try:
        if background_tasks and chunk_ids and len(chunk_ids) > 100:
            # Run in background for large updates
            task_id = f"embedding_update_{int(time.time())}"
            
            job_id = enqueue_task(
                task_type=TaskType.EMBEDDING_GENERATION,
                task_id=task_id,
                queue_name="embedding",
                chunk_ids=chunk_ids
            )
            
            return {
                "message": "Embedding update started in background",
                "task_id": task_id,
                "job_id": job_id,
                "chunk_count": len(chunk_ids)
            }
        else:
            # Run synchronously for small updates
            result = await rag_service.update_chunk_embeddings(chunk_ids)
            return result
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/rag/stats")
async def get_rag_stats():
    """Get RAG service statistics"""
    try:
        stats = await rag_service.get_rag_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/search/{query}")
async def search_chunks(
    query: str,
    source_ids: Optional[str] = None,
    limit: int = 10,
    similarity_threshold: float = 0.3
):
    """Search for relevant chunks"""
    try:
        # Parse source_ids if provided
        source_id_list = None
        if source_ids:
            source_id_list = [int(id.strip()) for id in source_ids.split(",")]
        
        # Retrieve chunks
        chunks = await rag_service.retrieve_relevant_chunks(
            query=query,
            source_ids=source_id_list,
            limit=limit,
            similarity_threshold=similarity_threshold
        )
        
        return {
            "query": query,
            "chunks": chunks,
            "total_found": len(chunks),
            "search_method": "vector_similarity" if rag_service.embedding_model else "text_search"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
