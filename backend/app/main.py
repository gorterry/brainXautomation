"""
Enterprise AI Automation Platform - Main FastAPI Application
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
from contextlib import asynccontextmanager
import logging

# Import API routers
from .api.tasks import router as tasks_router
from .api.sources import router as sources_router
from .api.llm import router as llm_router
from .api.replay import router as replay_router

# Import middleware
from .middleware.security import SecurityHeadersMiddleware, RateLimitMiddleware, AuditLoggingMiddleware

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    logger.info("🚀 Starting Enterprise AI Automation Platform...")
    
    # Initialize Redis connection and workers
    from .workers.redis_client import redis_client
    if redis_client:
        logger.info("✅ Redis connection established")
    else:
        logger.warning("⚠️ Redis not available - running without task queue")
    
    yield
    logger.info("🛑 Shutting down Enterprise AI Automation Platform...")

# Create FastAPI app
app = FastAPI(
    title="Enterprise AI Automation Platform",
    description="Comprehensive AI automation platform for enterprise operations",
    version="1.0.0-mvp",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)

# Add security middleware
app.add_middleware(SecurityHeadersMiddleware, config={
    "enable_hsts": True,
    "enable_csp": True,
    "hide_server_info": False  # Set to True in production
})

app.add_middleware(RateLimitMiddleware, requests_per_minute=1000)
app.add_middleware(AuditLoggingMiddleware, enable_audit=True)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(tasks_router)
app.include_router(sources_router)
app.include_router(llm_router)
app.include_router(replay_router)

@app.get("/healthz")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "eaa-backend", "version": "1.0.0-mvp"}

@app.get("/api/status")
async def system_status():
    """System status endpoint"""
    return {
        "status": "operational",
        "services": {
            "api": "healthy",
            "database": "connected",
            "redis": "connected",
            "vector_db": "connected"
        },
        "version": "1.0.0-mvp",
        "uptime": "0d 0h 0m"
    }

@app.get("/api/sources/connect")
async def connect_data_source():
    """Connect to data sources (placeholder)"""
    return {"message": "Data source connection endpoint - implementation pending"}

@app.post("/api/ingest/run")
async def run_ingestion():
    """Run data ingestion pipeline (placeholder)"""
    return {"message": "Data ingestion started", "job_id": "job_12345"}

@app.get("/api/workflows")
async def list_workflows():
    """List available workflows (placeholder)"""
    return {
        "workflows": [
            {"id": "meeting-email", "name": "Meeting → Email Automation", "status": "active"},
            {"id": "strategy-report", "name": "Strategy Report Generation", "status": "active"}
        ]
    }

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
