# 🚀 Quick Start - Enterprise AI Automation Platform

## Deploy in 5 Minutes!

### Prerequisites
1. **Docker Desktop** - Download from https://www.docker.com/products/docker-desktop/
2. **8GB+ RAM** available
3. **10GB+ disk space**

### Deployment Steps

#### 1. Run Deployment Script
```bash
# Windows
./deploy-local.bat

# Or manually:
docker-compose up -d
```

#### 2. Access the Platform
- **Main UI**: http://localhost
- **API Documentation**: http://localhost/api/docs
- **Admin Console**: http://localhost/auth

#### 3. Default Login
- **Username**: admin
- **Password**: keycloak_local_password_123

#### 4. Optional: Install Ollama for AI Features
1. Download from https://ollama.ai/download
2. Run: `ollama serve`
3. Run: `ollama pull llama3:8b-instruct`

### What You Can Test

✅ **Dashboard** - System overview and monitoring  
✅ **Tasks** - Create and monitor automation tasks  
✅ **Sources** - Configure email and data sources  
✅ **Approvals** - Human-in-the-loop workflows  
✅ **Audit** - Security and compliance tracking  
✅ **Chat** - AI-powered document Q&A (with Ollama)  

### Sample Workflows

**1. Create an Email Processing Task:**
- Go to Dashboard → Tasks
- Click "New Task" 
- Select "Email Processing"
- Set parameters and create

**2. Set up IMAP Email Source:**
- Go to Dashboard → Sources
- Click "Add IMAP Source"
- Configure your email settings
- Test connection

**3. Use AI Chat:**
- Go to Dashboard → Chat
- Ask: "What can this platform do?"
- Get AI-powered responses

### Troubleshooting

**Services not starting?**
```bash
# Check Docker status
docker-compose ps

# View logs
docker-compose logs backend
```

**Can't access UI?**
- Wait 2-3 minutes for all services to start
- Check http://localhost (not https for local)

**Need help?**
- Check `docs/INSTALL.md` for detailed instructions
- Review `docs/OPERATIONS.md` for troubleshooting

---

**🎉 Your Enterprise AI Automation Platform is ready to use!**
