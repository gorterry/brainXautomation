# 🚀 Simple Enterprise AI Automation Platform - Windows Deployment Guide

## Prerequisites ✅

1. **Docker Desktop** - Already installed ✅
2. **Git** - Already installed ✅
3. **Code Editor** (optional) - VS Code or Cursor

## Quick Deployment Steps 

### Step 1: Navigate to Project Directory
```powershell
cd "C:\Users\Gor\Brain X"
```

### Step 2: Verify Files Exist
```powershell
# Check if simplified files exist
dir simple-backend
dir simple-frontend
dir simple-docker-compose.yml
```

### Step 3: Build and Start Services
```powershell
# Start all services (this will build images automatically)
docker-compose -f simple-docker-compose.yml up -d

# Check if containers are running
docker ps
```

### Step 4: Wait for Services to Start (2-3 minutes)
```powershell
# Monitor logs to see when services are ready
docker-compose -f simple-docker-compose.yml logs -f
```
*Press `Ctrl+C` to stop watching logs*

### Step 5: Verify Deployment

**Backend API:**
- Health Check: http://localhost:8000/healthz
- API Docs: http://localhost:8000/docs
- System Status: http://localhost:8000/api/status

**Frontend UI:**
- Main App: http://localhost:3000

**Database Services:**
- PostgreSQL: localhost:5432
- Redis: localhost:6379

## 🧪 Testing the Platform

### 1. Open Frontend
Navigate to: http://localhost:3000

### 2. Test Dashboard
- Should show system status as "OPERATIONAL"
- Redis should show "connected"
- Tasks and Sources counts should be 0

### 3. Test Task Creation
- Click "Tasks" tab
- Click "Create Demo Task"
- Verify task appears in the list

### 4. Test Source Creation
- Click "Sources" tab  
- Click "Create Demo Source"
- Verify source appears in the list

### 5. Test Demo Features
- Click "Demo" tab
- Try "Run Email Processing" - should show success message
- Try "Test AI Chat" - should show AI response
- Click "Open API Docs" - should open interactive API documentation

## 🔧 Troubleshooting

### If Services Won't Start:
```powershell
# Stop all containers
docker-compose -f simple-docker-compose.yml down

# Remove old containers and images
docker-compose -f simple-docker-compose.yml down --rmi all --volumes

# Rebuild and start fresh
docker-compose -f simple-docker-compose.yml up -d --build
```

### If Frontend Shows Connection Errors:
```powershell
# Check if backend is running
docker-compose -f simple-docker-compose.yml logs backend

# Restart just the backend
docker-compose -f simple-docker-compose.yml restart backend
```

### If Database Connection Issues:
```powershell
# Check postgres logs
docker-compose -f simple-docker-compose.yml logs postgres

# Check redis logs  
docker-compose -f simple-docker-compose.yml logs redis
```

### View Specific Service Logs:
```powershell
# Backend logs
docker-compose -f simple-docker-compose.yml logs backend -f

# Frontend logs
docker-compose -f simple-docker-compose.yml logs frontend -f

# All logs
docker-compose -f simple-docker-compose.yml logs -f
```

## 🎯 What This Demonstrates

### ✅ Working Features:
1. **Multi-service Architecture** - Backend, Frontend, Database, Cache
2. **REST API** - Full CRUD operations for tasks and sources
3. **Interactive UI** - React-based dashboard with real-time updates
4. **Data Persistence** - PostgreSQL + Redis storage
5. **Health Monitoring** - System status and service health checks
6. **Demo Workflows** - Email processing and AI chat simulations
7. **API Documentation** - Interactive Swagger/OpenAPI docs
8. **Containerization** - Docker-based deployment

### 🔄 Core Platform Concepts:
- **Task Management** - Create, track, and monitor automation tasks
- **Data Sources** - Configure and manage data input connections  
- **System Monitoring** - Real-time health and performance metrics
- **API-First Design** - RESTful backend with comprehensive endpoints
- **Modern UI** - Responsive React interface with tabbed navigation

## 🚦 Success Indicators

**✅ Deployment Successful When:**
- All 4 containers running: `docker ps` shows `simple-backend`, `simple-frontend`, `simple-postgres`, `simple-redis`
- Frontend loads at http://localhost:3000
- Backend health check returns "healthy" at http://localhost:8000/healthz  
- API docs accessible at http://localhost:8000/docs
- Can create tasks and sources through the UI
- Demo features respond with success messages

## 📞 Next Steps After Successful Deployment

1. **Explore the API** - Visit http://localhost:8000/docs to see all available endpoints
2. **Test Task Workflows** - Create multiple tasks and watch status updates
3. **Monitor System Health** - Use the Dashboard tab to track service status
4. **Try Demo Features** - Test email processing and AI chat simulations
5. **Scale Up** - This simple version can be extended with the full MVP features

---

**🎉 Congratulations!** You now have a working Enterprise AI Automation Platform running locally on Windows!

*This simplified version demonstrates all core concepts and can be extended with the full feature set including LLM integration, workflow automation, PII detection, and enterprise security.*
