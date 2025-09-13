"""
LLM service with Ollama integration for RAG and streaming
"""
import logging
import httpx
import json
from typing import Dict, Any, List, Optional, AsyncGenerator, Tuple
from dataclasses import dataclass
from enum import Enum
import time

logger = logging.getLogger(__name__)

class ModelSize(Enum):
    """Available model sizes"""
    LLAMA3_8B = "llama3:8b"
    LLAMA3_8B_INSTRUCT = "llama3:8b-instruct"
    LLAMA3_70B = "llama3:70b"
    CODELLAMA_7B = "codellama:7b"
    MISTRAL_7B = "mistral:7b"

@dataclass
class RAGContext:
    """RAG context with retrieved documents"""
    query: str
    documents: List[Dict[str, Any]]
    total_chunks: int
    retrieval_score: float
    processing_time: float

@dataclass
class LLMResponse:
    """LLM response with metadata"""
    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    processing_time: float
    temperature: float
    context_used: bool = False

class OllamaService:
    """
    Ollama LLM service for RAG and streaming responses
    """
    
    def __init__(self, base_url: str = "http://localhost:11434", default_model: str = "llama3:8b-instruct"):
        self.base_url = base_url.rstrip('/')
        self.default_model = default_model
        self.client = httpx.AsyncClient(timeout=300.0)  # 5 minute timeout
        
        # Model configuration
        self.model_configs = {
            ModelSize.LLAMA3_8B_INSTRUCT.value: {
                "temperature": 0.7,
                "top_p": 0.9,
                "top_k": 40,
                "repeat_penalty": 1.1,
                "context_length": 8192,
                "max_tokens": 2048
            },
            ModelSize.LLAMA3_8B.value: {
                "temperature": 0.8,
                "top_p": 0.95,
                "top_k": 50,
                "repeat_penalty": 1.0,
                "context_length": 8192,
                "max_tokens": 2048
            }
        }
        
        # RAG prompt templates
        self.rag_templates = {
            "qa": """You are a helpful AI assistant. Use the following context to answer the question accurately and concisely.

Context:
{context}

Question: {question}

Answer: """,
            
            "summarization": """You are an expert at summarizing documents. Based on the following content, provide a comprehensive summary.

Content:
{context}

Please provide a detailed summary that captures the key points, main themes, and important details:""",
            
            "analysis": """You are a business analyst. Analyze the following information and provide insights.

Information:
{context}

Question: {question}

Please provide a thorough analysis with actionable insights:""",
            
            "email_draft": """You are a professional email assistant. Based on the following context, draft a professional email.

Context:
{context}

Requirements: {question}

Draft a professional email:"""
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Check Ollama service health and available models"""
        try:
            # Check if Ollama is running
            response = await self.client.get(f"{self.base_url}/api/tags")
            
            if response.status_code == 200:
                models_data = response.json()
                available_models = [model["name"] for model in models_data.get("models", [])]
                
                # Check if default model is available
                default_available = self.default_model in available_models
                
                return {
                    "status": "healthy",
                    "base_url": self.base_url,
                    "default_model": self.default_model,
                    "default_model_available": default_available,
                    "available_models": available_models,
                    "total_models": len(available_models)
                }
            else:
                return {
                    "status": "error",
                    "error": f"HTTP {response.status_code}: {response.text}",
                    "base_url": self.base_url
                }
                
        except httpx.ConnectError:
            return {
                "status": "error",
                "error": "Cannot connect to Ollama service",
                "base_url": self.base_url,
                "suggestion": "Make sure Ollama is running: ollama serve"
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "base_url": self.base_url
            }
    
    async def pull_model(self, model_name: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Pull a model from Ollama registry with streaming progress"""
        try:
            async with self.client.stream(
                "POST",
                f"{self.base_url}/api/pull",
                json={"name": model_name},
                timeout=1800.0  # 30 minutes for model download
            ) as response:
                if response.status_code != 200:
                    yield {"error": f"Failed to pull model: HTTP {response.status_code}"}
                    return
                
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            data = json.loads(line)
                            yield data
                        except json.JSONDecodeError:
                            continue
                            
        except Exception as e:
            yield {"error": f"Error pulling model: {str(e)}"}
    
    async def generate_response(
        self,
        prompt: str,
        model: str = None,
        temperature: float = None,
        max_tokens: int = None,
        system_prompt: str = None,
        stream: bool = False
    ) -> LLMResponse:
        """
        Generate response from LLM
        
        Args:
            prompt: Input prompt
            model: Model to use (defaults to default_model)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            system_prompt: System prompt for context
            stream: Whether to stream response
            
        Returns:
            LLMResponse with generated content
        """
        start_time = time.time()
        model = model or self.default_model
        
        # Get model configuration
        model_config = self.model_configs.get(model, self.model_configs[self.default_model])
        
        # Build request
        request_data = {
            "model": model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temperature or model_config["temperature"],
                "top_p": model_config["top_p"],
                "top_k": model_config["top_k"],
                "repeat_penalty": model_config["repeat_penalty"],
                "num_predict": max_tokens or model_config["max_tokens"]
            }
        }
        
        if system_prompt:
            request_data["system"] = system_prompt
        
        try:
            if stream:
                # Handle streaming response separately
                return await self._stream_response(request_data, start_time)
            else:
                # Regular response
                response = await self.client.post(
                    f"{self.base_url}/api/generate",
                    json=request_data,
                    timeout=300.0
                )
                
                if response.status_code != 200:
                    raise Exception(f"HTTP {response.status_code}: {response.text}")
                
                result = response.json()
                processing_time = time.time() - start_time
                
                return LLMResponse(
                    content=result.get("response", ""),
                    model=model,
                    prompt_tokens=result.get("prompt_eval_count", 0),
                    completion_tokens=result.get("eval_count", 0),
                    total_tokens=result.get("prompt_eval_count", 0) + result.get("eval_count", 0),
                    processing_time=processing_time,
                    temperature=temperature or model_config["temperature"]
                )
                
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise Exception(f"Failed to generate response: {str(e)}")
    
    async def _stream_response(self, request_data: Dict, start_time: float) -> AsyncGenerator[str, None]:
        """Handle streaming response from Ollama"""
        try:
            async with self.client.stream(
                "POST",
                f"{self.base_url}/api/generate",
                json=request_data,
                timeout=300.0
            ) as response:
                if response.status_code != 200:
                    yield f"Error: HTTP {response.status_code}"
                    return
                
                full_response = ""
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            data = json.loads(line)
                            if "response" in data:
                                chunk = data["response"]
                                full_response += chunk
                                yield chunk
                                
                            if data.get("done", False):
                                # Final metadata
                                processing_time = time.time() - start_time
                                metadata = {
                                    "done": True,
                                    "total_duration": processing_time,
                                    "prompt_eval_count": data.get("prompt_eval_count", 0),
                                    "eval_count": data.get("eval_count", 0),
                                    "full_response": full_response
                                }
                                yield f"\n[METADATA]{json.dumps(metadata)}[/METADATA]"
                                break
                                
                        except json.JSONDecodeError:
                            continue
                            
        except Exception as e:
            yield f"Error: {str(e)}"
    
    def build_rag_prompt(
        self,
        query: str,
        context_documents: List[Dict[str, Any]],
        template_type: str = "qa",
        max_context_length: int = 6000
    ) -> Tuple[str, RAGContext]:
        """
        Build RAG prompt with retrieved context
        
        Args:
            query: User query
            context_documents: Retrieved documents/chunks
            template_type: Type of prompt template
            max_context_length: Maximum context length in characters
            
        Returns:
            Tuple of (formatted_prompt, rag_context)
        """
        start_time = time.time()
        
        # Build context from documents
        context_parts = []
        total_length = 0
        used_documents = []
        
        for doc in context_documents:
            # Extract relevant content
            content = doc.get("content", "")
            title = doc.get("title", "")
            source = doc.get("source_path", "")
            
            # Format document
            doc_text = f"Document: {title}\n" if title else ""
            doc_text += f"Source: {source}\n" if source else ""
            doc_text += f"Content: {content}\n"
            
            # Check length limits
            if total_length + len(doc_text) > max_context_length:
                # Try to fit partial content
                remaining_space = max_context_length - total_length
                if remaining_space > 200:  # Minimum useful content
                    doc_text = doc_text[:remaining_space] + "...\n"
                    context_parts.append(doc_text)
                    used_documents.append(doc)
                break
            
            context_parts.append(doc_text)
            used_documents.append(doc)
            total_length += len(doc_text)
        
        context = "\n---\n".join(context_parts)
        
        # Get prompt template
        template = self.rag_templates.get(template_type, self.rag_templates["qa"])
        
        # Format prompt
        formatted_prompt = template.format(
            context=context,
            question=query
        )
        
        # Calculate retrieval score (simple relevance metric)
        retrieval_score = len(used_documents) / max(len(context_documents), 1)
        
        # Create RAG context
        rag_context = RAGContext(
            query=query,
            documents=used_documents,
            total_chunks=len(context_documents),
            retrieval_score=retrieval_score,
            processing_time=time.time() - start_time
        )
        
        return formatted_prompt, rag_context
    
    async def rag_query(
        self,
        query: str,
        context_documents: List[Dict[str, Any]],
        template_type: str = "qa",
        model: str = None,
        temperature: float = 0.7,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Perform RAG query with context
        
        Args:
            query: User query
            context_documents: Retrieved documents
            template_type: Prompt template type
            model: LLM model to use
            temperature: Sampling temperature
            stream: Whether to stream response
            
        Returns:
            RAG response with metadata
        """
        try:
            # Build RAG prompt
            prompt, rag_context = self.build_rag_prompt(
                query, context_documents, template_type
            )
            
            # Generate response
            if stream:
                # Return streaming generator
                return {
                    "type": "stream",
                    "generator": self._stream_rag_response(prompt, model, temperature),
                    "rag_context": rag_context,
                    "prompt_length": len(prompt)
                }
            else:
                # Regular response
                llm_response = await self.generate_response(
                    prompt=prompt,
                    model=model,
                    temperature=temperature
                )
                
                return {
                    "type": "complete",
                    "response": llm_response.content,
                    "rag_context": rag_context,
                    "llm_metadata": {
                        "model": llm_response.model,
                        "prompt_tokens": llm_response.prompt_tokens,
                        "completion_tokens": llm_response.completion_tokens,
                        "total_tokens": llm_response.total_tokens,
                        "processing_time": llm_response.processing_time,
                        "temperature": llm_response.temperature
                    },
                    "prompt_length": len(prompt),
                    "context_documents": len(rag_context.documents)
                }
                
        except Exception as e:
            logger.error(f"RAG query failed: {e}")
            return {
                "type": "error",
                "error": str(e),
                "query": query,
                "context_documents": len(context_documents)
            }
    
    async def _stream_rag_response(self, prompt: str, model: str, temperature: float):
        """Stream RAG response"""
        request_data = {
            "model": model or self.default_model,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": temperature,
                "top_p": 0.9,
                "top_k": 40,
                "repeat_penalty": 1.1
            }
        }
        
        async for chunk in self._stream_response(request_data, time.time()):
            yield chunk
    
    async def summarize_documents(
        self,
        documents: List[Dict[str, Any]],
        summary_type: str = "comprehensive",
        max_length: int = 500,
        model: str = None
    ) -> Dict[str, Any]:
        """
        Summarize multiple documents
        
        Args:
            documents: Documents to summarize
            summary_type: Type of summary (comprehensive, brief, bullet_points)
            max_length: Maximum summary length
            model: LLM model to use
            
        Returns:
            Summary response
        """
        try:
            # Prepare context
            context_text = "\n\n".join([
                f"Document {i+1}: {doc.get('title', 'Untitled')}\n{doc.get('content', '')}"
                for i, doc in enumerate(documents[:10])  # Limit to 10 documents
            ])
            
            # Build prompt based on summary type
            if summary_type == "brief":
                prompt = f"Provide a brief summary (max {max_length} words) of the following documents:\n\n{context_text}"
            elif summary_type == "bullet_points":
                prompt = f"Summarize the following documents as bullet points:\n\n{context_text}"
            else:  # comprehensive
                prompt = f"Provide a comprehensive summary of the following documents:\n\n{context_text}"
            
            # Generate summary
            response = await self.generate_response(
                prompt=prompt,
                model=model,
                temperature=0.3,  # Lower temperature for factual summaries
                max_tokens=max_length * 2  # Allow for longer generation
            )
            
            return {
                "summary": response.content,
                "summary_type": summary_type,
                "documents_count": len(documents),
                "processing_time": response.processing_time,
                "model": response.model,
                "tokens_used": response.total_tokens
            }
            
        except Exception as e:
            logger.error(f"Document summarization failed: {e}")
            return {
                "error": str(e),
                "documents_count": len(documents)
            }
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
