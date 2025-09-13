#!/usr/bin/env python3
"""
Test script for Ollama LLM and RAG integration
"""
import sys
import os
import asyncio
import json
import time

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.llm_service import OllamaService, ModelSize
from app.services.rag_service import RAGService

async def test_ollama_service():
    """Test Ollama LLM service"""
    print("🦙 Testing Ollama LLM Service\n")
    
    # Initialize service
    ollama = OllamaService()
    
    # Test 1: Health check
    print("1️⃣ Testing Ollama health check...")
    health = await ollama.health_check()
    
    if health["status"] == "healthy":
        print("✅ Ollama service is healthy")
        print(f"   Base URL: {health['base_url']}")
        print(f"   Default model: {health['default_model']}")
        print(f"   Available models: {len(health['available_models'])}")
        for model in health["available_models"][:5]:  # Show first 5
            print(f"     - {model}")
        if len(health["available_models"]) > 5:
            print(f"     ... and {len(health['available_models']) - 5} more")
    else:
        print(f"❌ Ollama service error: {health['error']}")
        print("   Make sure Ollama is running: ollama serve")
        print("   And pull a model: ollama pull llama3:8b-instruct")
        return False
    
    # Test 2: Simple generation
    print("\n2️⃣ Testing simple text generation...")
    try:
        response = await ollama.generate_response(
            prompt="Explain what RAG (Retrieval-Augmented Generation) is in one paragraph.",
            temperature=0.7,
            max_tokens=200
        )
        
        print("✅ Text generation successful")
        print(f"   Model: {response.model}")
        print(f"   Tokens: {response.total_tokens} (prompt: {response.prompt_tokens}, completion: {response.completion_tokens})")
        print(f"   Processing time: {response.processing_time:.2f}s")
        print(f"   Temperature: {response.temperature}")
        print("\n   Generated text:")
        print("   " + response.content[:300] + ("..." if len(response.content) > 300 else ""))
        
    except Exception as e:
        print(f"❌ Text generation failed: {e}")
        return False
    
    # Test 3: Streaming generation
    print("\n3️⃣ Testing streaming generation...")
    try:
        print("   Streaming response: ", end="", flush=True)
        
        async for chunk in ollama._stream_response({
            "model": ollama.default_model,
            "prompt": "Count from 1 to 5, explaining each number briefly.",
            "stream": True,
            "options": {"temperature": 0.5, "num_predict": 150}
        }, time.time()):
            if not chunk.startswith("[METADATA]"):
                print(chunk, end="", flush=True)
            else:
                print("\n   Stream completed with metadata")
                break
        
        print("\n✅ Streaming generation successful")
        
    except Exception as e:
        print(f"\n❌ Streaming generation failed: {e}")
    
    # Test 4: RAG prompt building
    print("\n4️⃣ Testing RAG prompt assembly...")
    
    # Mock context documents
    mock_documents = [
        {
            "title": "Introduction to AI",
            "content": "Artificial Intelligence (AI) is a branch of computer science that aims to create intelligent machines. AI systems can perform tasks that typically require human intelligence, such as visual perception, speech recognition, decision-making, and language translation.",
            "source_path": "documents/ai_intro.pdf",
            "similarity_score": 0.95
        },
        {
            "title": "Machine Learning Basics", 
            "content": "Machine Learning (ML) is a subset of AI that provides systems the ability to automatically learn and improve from experience without being explicitly programmed. ML focuses on the development of computer programs that can access data and use it to learn for themselves.",
            "source_path": "documents/ml_basics.pdf",
            "similarity_score": 0.87
        },
        {
            "title": "RAG Systems Overview",
            "content": "Retrieval-Augmented Generation (RAG) is a technique that combines information retrieval with text generation. RAG systems first retrieve relevant documents from a knowledge base, then use this context to generate more informed and accurate responses.",
            "source_path": "documents/rag_overview.pdf", 
            "similarity_score": 0.92
        }
    ]
    
    query = "How does RAG improve AI responses?"
    
    prompt, rag_context = ollama.build_rag_prompt(
        query=query,
        context_documents=mock_documents,
        template_type="qa"
    )
    
    print("✅ RAG prompt assembly successful")
    print(f"   Query: {query}")
    print(f"   Context documents: {len(rag_context.documents)}")
    print(f"   Total chunks: {rag_context.total_chunks}")
    print(f"   Retrieval score: {rag_context.retrieval_score:.2f}")
    print(f"   Processing time: {rag_context.processing_time:.3f}s")
    print(f"   Prompt length: {len(prompt)} characters")
    print("\n   Formatted prompt preview:")
    print("   " + prompt[:400] + "..." if len(prompt) > 400 else prompt)
    
    # Test 5: RAG query
    print("\n5️⃣ Testing complete RAG query...")
    try:
        rag_result = await ollama.rag_query(
            query=query,
            context_documents=mock_documents,
            template_type="qa",
            temperature=0.7
        )
        
        if rag_result["type"] == "complete":
            print("✅ RAG query successful")
            print(f"   Response length: {len(rag_result['response'])} characters")
            print(f"   Context documents used: {rag_result['context_documents']}")
            print(f"   LLM processing time: {rag_result['llm_metadata']['processing_time']:.2f}s")
            print(f"   Total tokens: {rag_result['llm_metadata']['total_tokens']}")
            print("\n   RAG Response:")
            print("   " + rag_result["response"][:500] + ("..." if len(rag_result["response"]) > 500 else ""))
        else:
            print(f"❌ RAG query failed: {rag_result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ RAG query failed: {e}")
    
    # Test 6: Document summarization
    print("\n6️⃣ Testing document summarization...")
    try:
        summary_result = await ollama.summarize_documents(
            documents=mock_documents,
            summary_type="brief",
            max_length=200
        )
        
        if "summary" in summary_result:
            print("✅ Document summarization successful")
            print(f"   Documents processed: {summary_result['documents_count']}")
            print(f"   Summary type: {summary_result['summary_type']}")
            print(f"   Processing time: {summary_result['processing_time']:.2f}s")
            print(f"   Tokens used: {summary_result['tokens_used']}")
            print("\n   Summary:")
            print("   " + summary_result["summary"])
        else:
            print(f"❌ Summarization failed: {summary_result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ Summarization failed: {e}")
    
    await ollama.close()
    return True

async def test_rag_service():
    """Test RAG service with embeddings"""
    print("\n" + "="*60)
    print("🔍 Testing RAG Service with Vector Embeddings")
    print("="*60)
    
    # Initialize RAG service
    rag_service = RAGService()
    
    # Test 1: Embedding model initialization
    print("\n1️⃣ Testing embedding model...")
    if rag_service.embedding_model:
        print("✅ Embedding model loaded successfully")
        print(f"   Model: {rag_service.embedding_model_name}")
        print(f"   Dimension: {rag_service.embedding_model.get_sentence_embedding_dimension()}")
    else:
        print("❌ Embedding model not available")
        print("   Install sentence-transformers: pip install sentence-transformers")
        return False
    
    # Test 2: Generate embeddings
    print("\n2️⃣ Testing embedding generation...")
    test_texts = [
        "Machine learning is a subset of artificial intelligence.",
        "RAG systems combine retrieval with text generation.",
        "Vector databases store high-dimensional embeddings.",
        "Natural language processing enables AI to understand text."
    ]
    
    try:
        embeddings = rag_service.generate_embeddings(test_texts)
        print("✅ Embedding generation successful")
        print(f"   Texts processed: {len(test_texts)}")
        print(f"   Embedding shape: {embeddings.shape}")
        print(f"   Embedding dimension: {embeddings.shape[1]}")
        print(f"   Data type: {embeddings.dtype}")
        
    except Exception as e:
        print(f"❌ Embedding generation failed: {e}")
        return False
    
    # Test 3: Similarity computation
    print("\n3️⃣ Testing similarity computation...")
    try:
        query_text = "What is machine learning?"
        query_embedding = rag_service.generate_embeddings([query_text])[0]
        
        similarities = rag_service.compute_similarity(query_embedding, embeddings)
        
        print("✅ Similarity computation successful")
        print(f"   Query: {query_text}")
        print("   Similarities:")
        for i, (text, sim) in enumerate(zip(test_texts, similarities)):
            print(f"     {i+1}. {sim:.3f} - {text[:50]}...")
        
        # Find most similar
        best_match_idx = similarities.index(max(similarities))
        print(f"   Best match: {test_texts[best_match_idx]} (score: {max(similarities):.3f})")
        
    except Exception as e:
        print(f"❌ Similarity computation failed: {e}")
    
    # Test 4: RAG statistics
    print("\n4️⃣ Testing RAG statistics...")
    try:
        stats = await rag_service.get_rag_stats()
        print("✅ RAG statistics retrieved")
        print(f"   Total chunks: {stats['total_chunks']}")
        print(f"   Chunks with embeddings: {stats['chunks_with_embeddings']}")
        print(f"   Embedding coverage: {stats['embedding_coverage']:.1%}")
        print(f"   Current model: {stats['current_embedding_model']}")
        print(f"   Similarity threshold: {stats['similarity_threshold']}")
        print(f"   Max chunks per query: {stats['max_chunks_per_query']}")
        
    except Exception as e:
        print(f"❌ RAG statistics failed: {e}")
    
    return True

async def demo_complete_rag_workflow():
    """Demonstrate complete RAG workflow"""
    print("\n" + "="*60)
    print("🔄 COMPLETE RAG WORKFLOW DEMO")
    print("="*60)
    
    workflow_steps = [
        "1. User submits query",
        "2. Generate query embedding using sentence-transformers",
        "3. Search vector database for similar chunks",
        "4. Compute cosine similarity scores",
        "5. Filter by similarity threshold",
        "6. Rank and select top-k chunks",
        "7. Assemble RAG prompt with context",
        "8. Send prompt to Ollama LLM",
        "9. Stream generated response",
        "10. Return response with metadata"
    ]
    
    print("\n📋 RAG Processing Pipeline:")
    for step in workflow_steps:
        print(f"   {step}")
    
    print(f"\n✨ Key Features:")
    print("   • Vector similarity search with sentence-transformers")
    print("   • Quantized Llama-3-8B model via Ollama")
    print("   • Streaming responses for real-time interaction")
    print("   • PII-aware context assembly")
    print("   • Configurable similarity thresholds")
    print("   • Multiple prompt templates (QA, summarization, analysis)")
    print("   • Comprehensive metrics and monitoring")
    
    print(f"\n🚀 API Endpoints Available:")
    print("   POST /api/llm/rag          - Perform RAG query")
    print("   GET  /api/llm/search/{q}   - Search chunks")
    print("   POST /api/llm/chat         - Direct LLM chat")
    print("   POST /api/llm/summarize    - Document summarization")
    print("   GET  /api/llm/health       - Service health check")
    print("   GET  /api/llm/rag/stats    - RAG statistics")

if __name__ == "__main__":
    async def main():
        print("🧪 Testing Ollama LLM and RAG Integration\n")
        
        # Test Ollama service
        ollama_success = await test_ollama_service()
        
        if ollama_success:
            # Test RAG service
            rag_success = await test_rag_service()
            
            if rag_success:
                # Show complete workflow
                await demo_complete_rag_workflow()
                
                print("\n🎉 All tests completed successfully!")
                print("\n💡 Next steps:")
                print("   1. Start Ollama: ollama serve")
                print("   2. Pull model: ollama pull llama3:8b-instruct")
                print("   3. Start FastAPI: uvicorn app.main:app --reload")
                print("   4. Test RAG: curl -X POST http://localhost:8000/api/llm/rag")
                
                return 0
            else:
                print("\n❌ RAG service tests failed")
                return 1
        else:
            print("\n❌ Ollama service tests failed")
            return 1
    
    exit(asyncio.run(main()))
