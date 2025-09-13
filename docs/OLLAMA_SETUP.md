# Ollama Setup Guide for Enterprise AI Automation Platform

## Overview

This guide walks you through setting up Ollama with quantized Llama-3-8B for RAG (Retrieval-Augmented Generation) in the Enterprise AI Automation Platform.

## Prerequisites

- **System Requirements:**
  - 8GB+ RAM (16GB+ recommended for Llama-3-8B)
  - Modern CPU with AVX2 support
  - GPU support (optional but recommended)
  - 10GB+ free disk space for models

- **Software Requirements:**
  - Docker and Docker Compose
  - Python 3.11+
  - Git

## Installation Steps

### 1. Install Ollama

#### Option A: Direct Installation (Recommended)

**Linux/macOS:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

**Windows:**
Download and run the installer from [ollama.ai](https://ollama.ai/download)

#### Option B: Docker Installation

```bash
docker run -d -v ollama:/root/.ollama -p 11434:11434 --name ollama ollama/ollama
```

### 2. Start Ollama Service

```bash
# Start Ollama server
ollama serve

# Verify service is running
curl http://localhost:11434/api/tags
```

### 3. Pull Llama-3-8B Model

```bash
# Pull the quantized instruct model (recommended)
ollama pull llama3:8b-instruct

# Alternative: Pull the base model
ollama pull llama3:8b

# Verify model installation
ollama list
```

**Expected Output:**
```
NAME                    ID              SIZE    MODIFIED
llama3:8b-instruct      a6990ed6be41    4.7GB   2 minutes ago
```

### 4. Test Ollama Installation

```bash
# Test basic generation
ollama run llama3:8b-instruct "Explain RAG in one sentence"

# Test API endpoint
curl -X POST http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "model": "llama3:8b-instruct",
    "prompt": "What is artificial intelligence?",
    "stream": false
  }'
```

## Configuration

### 1. Environment Variables

Add to your `.env` file:

```bash
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_DEFAULT_MODEL=llama3:8b-instruct

# Optional: GPU acceleration
OLLAMA_GPU_ENABLED=true
OLLAMA_GPU_LAYERS=35
```

### 2. Docker Compose Integration

Add Ollama service to your `docker-compose.yml`:

```yaml
services:
  ollama:
    image: ollama/ollama:latest
    container_name: ollama
    restart: unless-stopped
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    environment:
      - OLLAMA_ORIGINS=*
      - OLLAMA_HOST=0.0.0.0:11434
    networks:
      - eaa-network

volumes:
  ollama_data:
```

### 3. Model Configuration

The platform supports multiple model configurations:

```python
# Available models
SUPPORTED_MODELS = {
    "llama3:8b-instruct": {
        "temperature": 0.7,
        "top_p": 0.9,
        "context_length": 8192,
        "max_tokens": 2048
    },
    "llama3:8b": {
        "temperature": 0.8,
        "top_p": 0.95,
        "context_length": 8192,
        "max_tokens": 2048
    },
    "mistral:7b": {
        "temperature": 0.7,
        "top_p": 0.9,
        "context_length": 4096,
        "max_tokens": 1024
    }
}
```

## Testing the Integration

### 1. Run Platform Tests

```bash
# Test Ollama integration
cd backend
python test_llm_rag.py

# Test RAG pipeline
python -c "
import asyncio
from app.services.llm_service import OllamaService

async def test():
    service = OllamaService()
    health = await service.health_check()
    print('Health:', health)

asyncio.run(test())
"
```

### 2. API Testing

**Health Check:**
```bash
curl http://localhost:8000/api/llm/health
```

**Simple Chat:**
```bash
curl -X POST http://localhost:8000/api/llm/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Explain machine learning in simple terms",
    "temperature": 0.7,
    "stream": false
  }'
```

**RAG Query:**
```bash
curl -X POST http://localhost:8000/api/llm/rag \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is our company policy on data retention?",
    "template_type": "qa",
    "stream": false
  }'
```

**Streaming Response:**
```bash
curl -X POST http://localhost:8000/api/llm/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Write a brief summary of AI trends",
    "stream": true
  }'
```

## Performance Optimization

### 1. GPU Acceleration

**NVIDIA GPU (CUDA):**
```bash
# Install NVIDIA Container Toolkit
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update && sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker

# Run Ollama with GPU support
docker run -d --gpus all -v ollama:/root/.ollama -p 11434:11434 --name ollama ollama/ollama
```

**AMD GPU (ROCm):**
```bash
# Set ROCm environment
export HSA_OVERRIDE_GFX_VERSION=10.3.0
docker run -d --device /dev/kfd --device /dev/dri -v ollama:/root/.ollama -p 11434:11434 --name ollama ollama/ollama
```

### 2. Memory Optimization

```bash
# Reduce memory usage with smaller context
export OLLAMA_MAX_LOADED_MODELS=1
export OLLAMA_NUM_PARALLEL=1

# Use quantized models
ollama pull llama3:8b-q4_0  # 4-bit quantization
ollama pull llama3:8b-q8_0  # 8-bit quantization
```

### 3. Performance Tuning

```bash
# Optimize for throughput
export OLLAMA_MAX_QUEUE=10
export OLLAMA_WORKERS=4

# Optimize for latency
export OLLAMA_KEEP_ALIVE=5m
export OLLAMA_LOAD_TIMEOUT=10m
```

## Monitoring and Troubleshooting

### 1. Check Ollama Status

```bash
# Check service status
systemctl status ollama  # Linux with systemd
ps aux | grep ollama      # General process check

# Check logs
ollama logs
docker logs ollama        # If using Docker
```

### 2. Monitor Resource Usage

```bash
# Monitor GPU usage
nvidia-smi -l 1

# Monitor memory usage
htop
docker stats ollama
```

### 3. Common Issues

**Issue: "Model not found"**
```bash
# Solution: Pull the model
ollama pull llama3:8b-instruct
ollama list  # Verify installation
```

**Issue: "Connection refused"**
```bash
# Solution: Check if Ollama is running
curl http://localhost:11434/api/tags
# If not running, start Ollama
ollama serve
```

**Issue: "Out of memory"**
```bash
# Solution: Use smaller model or increase system RAM
ollama pull llama3:8b-q4_0  # Smaller quantized model
# Or increase Docker memory limits
```

**Issue: Slow responses**
```bash
# Solution: Enable GPU acceleration or optimize settings
export OLLAMA_GPU_ENABLED=true
# Or reduce context length
export OLLAMA_CONTEXT_SIZE=2048
```

### 4. Debug Mode

```bash
# Enable debug logging
export OLLAMA_DEBUG=1
ollama serve

# Check API responses
curl -v http://localhost:11434/api/tags
```

## Production Deployment

### 1. Security Configuration

```bash
# Restrict origins in production
export OLLAMA_ORIGINS="https://yourdomain.com,https://api.yourdomain.com"

# Use reverse proxy (Nginx/Traefik)
# Configure TLS termination
# Set up authentication
```

### 2. High Availability

```yaml
# Load balanced Ollama instances
services:
  ollama-1:
    image: ollama/ollama:latest
    # ... configuration
  
  ollama-2:
    image: ollama/ollama:latest
    # ... configuration
  
  ollama-lb:
    image: nginx:alpine
    # Load balancer configuration
```

### 3. Monitoring

```yaml
# Add monitoring services
services:
  prometheus:
    image: prom/prometheus
    # Monitor Ollama metrics
  
  grafana:
    image: grafana/grafana
    # Visualize performance
```

## Advanced Features

### 1. Custom Model Fine-tuning

```bash
# Create custom model
ollama create mycompany-assistant -f Modelfile

# Modelfile example:
FROM llama3:8b-instruct
PARAMETER temperature 0.7
PARAMETER top_p 0.9
SYSTEM "You are a helpful assistant for MyCompany..."
```

### 2. Model Management

```bash
# List all models
ollama list

# Remove unused models
ollama rm old-model:version

# Update models
ollama pull llama3:8b-instruct  # Updates to latest
```

### 3. API Integration

```python
# Custom client configuration
from app.services.llm_service import OllamaService

service = OllamaService(
    base_url="http://localhost:11434",
    default_model="llama3:8b-instruct"
)

# Custom model configs
service.model_configs["custom-model"] = {
    "temperature": 0.5,
    "top_p": 0.8,
    "context_length": 4096,
    "max_tokens": 1024
}
```

## Support and Resources

- **Ollama Documentation:** https://ollama.ai/docs
- **Model Library:** https://ollama.ai/library
- **GitHub Repository:** https://github.com/ollama/ollama
- **Community Discord:** https://discord.gg/ollama
- **Platform Issues:** Create issue in project repository

---

**Last Updated:** September 12, 2025  
**Version:** 1.0.0-mvp
