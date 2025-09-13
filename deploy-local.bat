@echo off
echo ========================================
echo  Enterprise AI Automation Platform
echo  Local Deployment Script
echo ========================================
echo.

echo Step 1: Checking Docker...
docker --version
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Docker not found. Please install Docker Desktop first.
    echo Download from: https://www.docker.com/products/docker-desktop/
    pause
    exit /b 1
)

echo Step 2: Creating environment file...
copy .env.example .env
echo Environment file created. You can edit .env if needed.
echo.

echo Step 3: Starting core services...
echo This will take 2-3 minutes to download and start all services...
docker-compose up -d postgres redis qdrant minio traefik
echo.

echo Step 4: Waiting for databases to initialize...
timeout /t 30 /nobreak
echo.

echo Step 5: Starting application services...
docker-compose up -d backend worker
echo.

echo Step 6: Starting frontend and workflows...
docker-compose up -d frontend n8n keycloak
echo.

echo Step 7: Initializing database...
docker-compose exec backend alembic upgrade head
echo.

echo Step 8: Checking service status...
docker-compose ps
echo.

echo ========================================
echo  DEPLOYMENT COMPLETE!
echo ========================================
echo.
echo Access your platform at:
echo   Main UI:      http://localhost
echo   API Docs:     http://localhost/api/docs  
echo   Keycloak:     http://localhost/auth
echo   n8n:          http://localhost/n8n
echo.
echo Default login (Keycloak):
echo   Username: admin
echo   Password: keycloak_local_password_123
echo.
echo To install Ollama for AI features:
echo   1. Download from: https://ollama.ai/download
echo   2. Run: ollama serve
echo   3. Run: ollama pull llama3:8b-instruct
echo.
echo Press any key to continue...
pause
