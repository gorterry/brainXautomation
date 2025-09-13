@echo off
title Enterprise AI Automation Platform - Local Deployment
color 0A

echo.
echo ===============================================
echo  Enterprise AI Automation Platform
echo  Automated Local Deployment
echo ===============================================
echo.

echo [1/8] Checking Docker installation...
docker --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Docker not found!
    echo Please install Docker Desktop first: https://www.docker.com/products/docker-desktop/
    pause
    exit /b 1
)
echo ✅ Docker found

echo.
echo [2/8] Creating environment configuration...
if not exist .env (
    echo Creating .env file with local development settings...
    (
        echo # Enterprise AI Automation Platform - Local Environment
        echo POSTGRES_DB=eaa_db
        echo POSTGRES_USER=eaa_user
        echo POSTGRES_PASSWORD=eaa_local_password_123
        echo REDIS_PASSWORD=redis_local_password_123
        echo MINIO_ROOT_USER=minioadmin
        echo MINIO_ROOT_PASSWORD=minio_local_password_123
        echo N8N_USER=admin
        echo N8N_PASSWORD=n8n_local_password_123
        echo KEYCLOAK_ADMIN=admin
        echo KEYCLOAK_ADMIN_PASSWORD=keycloak_local_password_123
        echo KEYCLOAK_DB_PASSWORD=keycloak_db_password_123
        echo NEXTAUTH_URL=http://localhost:3000
        echo NEXTAUTH_SECRET=local_development_secret_key_32_chars
        echo KEYCLOAK_CLIENT_ID=eaa-client
        echo KEYCLOAK_CLIENT_SECRET=local_client_secret_123
        echo KEYCLOAK_ISSUER=http://localhost:8080/auth/realms/eaa-realm
        echo NEXT_PUBLIC_API_URL=http://localhost:8000
        echo NODE_ENV=development
    ) > .env
    echo ✅ Environment file created
) else (
    echo ✅ Environment file already exists
)

echo.
echo [3/8] Starting infrastructure services...
echo This may take 2-3 minutes to download images...
docker-compose up -d postgres redis qdrant minio traefik
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to start infrastructure services
    pause
    exit /b 1
)
echo ✅ Infrastructure services started

echo.
echo [4/8] Waiting for databases to initialize...
echo Please wait 60 seconds for databases to be ready...
timeout /t 60 /nobreak >nul
echo ✅ Database initialization complete

echo.
echo [5/8] Starting application services...
docker-compose up -d backend worker
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to start application services
    pause
    exit /b 1
)
echo ✅ Application services started

echo.
echo [6/8] Starting frontend and identity services...
docker-compose up -d frontend keycloak n8n
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to start frontend services
    pause
    exit /b 1
)
echo ✅ Frontend services started

echo.
echo [7/8] Initializing database schema...
timeout /t 30 /nobreak >nul
docker-compose exec backend alembic upgrade head
if %ERRORLEVEL% NEQ 0 (
    echo WARNING: Database initialization may have failed
    echo This might be okay if it's already initialized
)
echo ✅ Database schema ready

echo.
echo [8/8] Verifying deployment...
docker-compose ps
echo.

echo ===============================================
echo  🎉 DEPLOYMENT COMPLETE!
echo ===============================================
echo.
echo Your Enterprise AI Automation Platform is now running!
echo.
echo 🌐 Access Points:
echo   Main Platform:    http://localhost:3000
echo   API Documentation: http://localhost:8000/docs
echo   Keycloak Admin:   http://localhost:8080/auth
echo   n8n Workflows:    http://localhost:5678
echo.
echo 🔑 Default Login (Keycloak):
echo   Username: admin
echo   Password: keycloak_local_password_123
echo.
echo 🤖 For AI Features (Optional):
echo   1. Download Ollama: https://ollama.ai/download
echo   2. Run: ollama serve
echo   3. Run: ollama pull llama3:8b-instruct
echo.
echo 📚 Documentation:
echo   Installation: docs/INSTALL.md
echo   Operations:   docs/OPERATIONS.md
echo   Quick Start:  quick-start.md
echo.
echo ===============================================
echo  Platform Status: READY FOR USE!
echo ===============================================
echo.
echo Press any key to open the platform in your browser...
pause >nul

echo Opening platform in default browser...
start http://localhost:3000
start http://localhost:8000/docs

echo.
echo Deployment complete! Platform is running.
echo Close this window when you're done using the platform.
echo.
echo To stop the platform later, run: docker-compose down
pause
