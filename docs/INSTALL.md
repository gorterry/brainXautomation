# Enterprise AI Automation Platform - Installation Guide

## 🚀 Quick Start (5 Minutes)

### Prerequisites
- **Docker & Docker Compose** (v20.10+)
- **Git** 
- **8GB+ RAM** (16GB recommended)
- **10GB+ disk space**

### 1. Clone and Setup
```bash
git clone https://github.com/gorterry/brainXautomation.git
cd brainXautomation
cp .env.example .env
```

### 2. Configure Environment
Edit `.env` with your settings:
```bash
# Required: Change all passwords
POSTGRES_PASSWORD=your_secure_postgres_password
REDIS_PASSWORD=your_secure_redis_password
KEYCLOAK_ADMIN_PASSWORD=your_secure_keycloak_password
MINIO_ROOT_PASSWORD=your_secure_minio_password

# Optional: External services
OPENAI_API_KEY=your_openai_key_if_needed
SMTP_HOST=your_smtp_server
SMTP_USER=your_email@company.com
```

### 3. Start Platform
```bash
docker-compose up -d
```

### 4. Initialize Database
```bash
docker-compose exec backend alembic upgrade head
```

### 5. Setup Ollama (for LLM)
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull model
ollama pull llama3:8b-instruct

# Start service
ollama serve
```

### 6. Access Platform
- **UI**: https://localhost (main interface)
- **API**: https://localhost/api/docs (Swagger UI)
- **Keycloak**: https://localhost/auth (admin console)
- **n8n**: https://localhost/n8n (workflows)

## 📋 Detailed Installation

### System Requirements

**Minimum:**
- 4 CPU cores
- 8GB RAM
- 50GB disk space
- Ubuntu 20.04+ / CentOS 8+ / macOS 12+ / Windows 10+

**Recommended:**
- 8 CPU cores
- 16GB RAM
- 100GB SSD storage
- GPU support (for LLM acceleration)

### Component Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Traefik       │    │   Next.js UI    │    │   FastAPI       │
│   (Port 80/443) │◄──►│   (Port 3000)   │◄──►│   (Port 8000)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Keycloak      │    │   PostgreSQL    │    │     Redis       │
│   (Port 8080)   │    │   (Port 5432)   │    │   (Port 6379)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│      n8n        │    │     Qdrant      │    │     MinIO       │
│   (Port 5678)   │    │   (Port 6333)   │    │   (Port 9000)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Step-by-Step Installation

#### 1. Environment Preparation

**Ubuntu/Debian:**
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Install Git
sudo apt install git -y
```

**CentOS/RHEL:**
```bash
# Install Docker
sudo yum install -y yum-utils
sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
sudo yum install -y docker-ce docker-ce-cli containerd.io
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

#### 2. Platform Deployment

**Clone Repository:**
```bash
git clone https://github.com/gorterry/brainXautomation.git
cd brainXautomation
```

**Configure Environment:**
```bash
# Copy environment template
cp .env.example .env

# Generate secure passwords
openssl rand -base64 32  # Use for POSTGRES_PASSWORD
openssl rand -base64 32  # Use for REDIS_PASSWORD
openssl rand -base64 32  # Use for KEYCLOAK_ADMIN_PASSWORD
openssl rand -base64 32  # Use for MINIO_ROOT_PASSWORD

# Edit .env file
nano .env
```

**Start Services:**
```bash
# Start infrastructure services first
docker-compose up -d postgres redis qdrant minio

# Wait for databases to initialize
sleep 30

# Start application services
docker-compose up -d backend worker

# Start frontend and proxy
docker-compose up -d frontend traefik

# Start workflow engine
docker-compose up -d n8n

# Start identity provider
docker-compose up -d keycloak
```

#### 3. Database Initialization

```bash
# Run database migrations
docker-compose exec backend alembic upgrade head

# Create initial admin user (optional)
docker-compose exec backend python scripts/create_admin_user.py
```

#### 4. Keycloak Configuration

Access Keycloak admin console at `https://localhost/auth`:

1. **Login** with admin credentials from `.env`
2. **Create Realm**: `eaa-realm`
3. **Create Client**: `eaa-client`
   - Client Protocol: `openid-connect`
   - Access Type: `confidential`
   - Valid Redirect URIs: `https://localhost/api/auth/callback/keycloak`
4. **Create Roles**: `admin`, `operator`, `viewer`, `approver`
5. **Create Users** and assign roles

#### 5. Ollama Setup

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Start Ollama service
ollama serve &

# Pull Llama-3-8B model
ollama pull llama3:8b-instruct

# Verify installation
curl http://localhost:11434/api/tags
```

#### 6. Verification

**Check all services:**
```bash
docker-compose ps
```

**Test API endpoints:**
```bash
# Health check
curl https://localhost/healthz

# API documentation
curl https://localhost/api/docs

# Worker statistics
curl https://localhost/api/tasks/stats/workers
```

**Test UI:**
- Navigate to `https://localhost`
- Login with Keycloak credentials
- Verify dashboard loads correctly

## 🔧 Configuration

### Environment Variables

**Database Configuration:**
```bash
POSTGRES_DB=eaa_db
POSTGRES_USER=eaa_user
POSTGRES_PASSWORD=your_secure_password
DATABASE_URL=postgresql://eaa_user:password@postgres:5432/eaa_db
```

**Redis Configuration:**
```bash
REDIS_PASSWORD=your_secure_password
REDIS_URL=redis://:password@redis:6379/0
```

**MinIO Configuration:**
```bash
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=your_secure_password
MINIO_ENDPOINT=minio:9000
```

**Keycloak Configuration:**
```bash
KEYCLOAK_ADMIN=admin
KEYCLOAK_ADMIN_PASSWORD=your_secure_password
KEYCLOAK_CLIENT_ID=eaa-client
KEYCLOAK_CLIENT_SECRET=your_client_secret
```

**LLM Configuration:**
```bash
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_DEFAULT_MODEL=llama3:8b-instruct
```

### Security Configuration

**Production Security Settings:**
```bash
# JWT and encryption
JWT_SECRET_KEY=your_jwt_secret_32_chars_minimum
ENCRYPTION_KEY=your_encryption_key_32_chars_here

# TLS/SSL
ENABLE_HTTPS=true
SSL_CERT_PATH=/path/to/cert.pem
SSL_KEY_PATH=/path/to/key.pem

# Rate limiting
RATE_LIMIT_REQUESTS_PER_MINUTE=1000
ENABLE_RATE_LIMITING=true

# Audit logging
ENABLE_AUDIT_LOGGING=true
AUDIT_LOG_LEVEL=INFO
```

## 🛠️ Maintenance

### Daily Operations

**Check System Health:**
```bash
# Overall health
curl https://localhost/healthz

# Component health
curl https://localhost/api/llm/health
curl https://localhost/api/tasks/stats/workers
```

**Monitor Logs:**
```bash
# Application logs
docker-compose logs -f backend

# Worker logs
docker-compose logs -f worker

# Database logs
docker-compose logs -f postgres
```

### Backup and Recovery

**Manual Backup:**
```bash
# Full system backup
python backend/scripts/backup_system.py

# Component-specific backup
python backend/scripts/backup_system.py --component postgres
```

**Automated Backups:**
```bash
# Setup cron jobs
chmod +x backend/scripts/setup_cron.sh
sudo backend/scripts/setup_cron.sh
```

**Restore from Backup:**
```bash
# Stop services
docker-compose down

# Restore database
gunzip < /backups/postgres/postgres_YYYYMMDD_HHMMSS.sql.gz | \
  docker-compose exec -T postgres psql -U eaa_user -d eaa_db

# Restore MinIO data
tar -xzf /backups/minio/minio_YYYYMMDD_HHMMSS.tar.gz -C /tmp
docker-compose exec minio mc mirror /tmp/minio_backup/ /data/

# Restart services
docker-compose up -d
```

### Security Maintenance

**Weekly Security Scan:**
```bash
python backend/scripts/security_scan.py
```

**Update Dependencies:**
```bash
# Backend
cd backend
pip-audit --fix

# Frontend
cd ui
npm audit fix
```

**Certificate Renewal:**
```bash
# Let's Encrypt (if using)
docker-compose exec traefik traefik version
```

## 🐛 Troubleshooting

### Common Issues

**1. Services Won't Start**
```bash
# Check Docker resources
docker system df
docker system prune -f

# Check logs
docker-compose logs backend
```

**2. Database Connection Issues**
```bash
# Check PostgreSQL status
docker-compose exec postgres pg_isready -U eaa_user

# Test connection
docker-compose exec backend python -c "from app.database import engine; print(engine.execute('SELECT 1').scalar())"
```

**3. Authentication Problems**
```bash
# Check Keycloak status
curl http://localhost:8080/auth/realms/eaa-realm/.well-known/openid_configuration

# Verify client configuration
```

**4. LLM Not Working**
```bash
# Check Ollama status
curl http://localhost:11434/api/tags

# Test model
ollama run llama3:8b-instruct "Hello"
```

**5. Worker Queue Issues**
```bash
# Check Redis connection
docker-compose exec redis redis-cli ping

# Monitor queues
curl https://localhost/api/tasks/stats/workers
```

### Performance Optimization

**Database Tuning:**
```sql
-- PostgreSQL configuration
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
SELECT pg_reload_conf();
```

**Redis Optimization:**
```bash
# Memory optimization
echo 'maxmemory 512mb' >> /etc/redis/redis.conf
echo 'maxmemory-policy allkeys-lru' >> /etc/redis/redis.conf
```

**Docker Resource Limits:**
```yaml
# docker-compose.override.yml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G
          cpus: '1.0'
  
  postgres:
    deploy:
      resources:
        limits:
          memory: 1G
          cpus: '0.5'
```

## 🔒 Security Hardening

### Production Security Checklist

**✅ Authentication & Authorization:**
- [ ] Change all default passwords
- [ ] Configure Keycloak with proper realm settings
- [ ] Set up role-based access control
- [ ] Enable two-factor authentication

**✅ Network Security:**
- [ ] Configure TLS certificates
- [ ] Set up firewall rules
- [ ] Enable HTTPS-only access
- [ ] Configure security headers

**✅ Data Protection:**
- [ ] Enable PII detection and redaction
- [ ] Configure data retention policies
- [ ] Set up encrypted backups
- [ ] Implement audit logging

**✅ Infrastructure Security:**
- [ ] Use non-root containers
- [ ] Enable Docker security scanning
- [ ] Configure resource limits
- [ ] Set up monitoring and alerting

### Security Scripts

**Run Security Scan:**
```bash
python backend/scripts/security_scan.py
```

**Setup Automated Backups:**
```bash
sudo backend/scripts/setup_cron.sh
```

**Monitor Security Events:**
```bash
tail -f /var/log/eaa-backup.log
```

## 📊 Monitoring

### Health Checks

**System Health:**
```bash
curl https://localhost/healthz
curl https://localhost/api/llm/health
curl https://localhost/api/tasks/stats/workers
```

**Component Status:**
```bash
# Database
docker-compose exec postgres pg_isready

# Redis
docker-compose exec redis redis-cli ping

# MinIO
curl http://localhost:9000/minio/health/live

# Qdrant
curl http://localhost:6333/health
```

### Log Monitoring

**Application Logs:**
```bash
# Real-time logs
docker-compose logs -f

# Specific service logs
docker-compose logs backend
docker-compose logs worker
```

**System Logs:**
```bash
# Backup logs
tail -f /var/log/eaa/backup.log

# Security logs
tail -f /var/log/eaa/security.log

# Health check logs
tail -f /var/log/eaa/health.log
```

## 🔄 Updates and Upgrades

### Application Updates

```bash
# Pull latest changes
git pull origin main

# Rebuild and restart
docker-compose build
docker-compose up -d

# Run database migrations
docker-compose exec backend alembic upgrade head
```

### Component Updates

```bash
# Update Docker images
docker-compose pull
docker-compose up -d

# Update Ollama models
ollama pull llama3:8b-instruct
```

## 🆘 Support

### Getting Help

1. **Check Documentation**: Review all files in `/docs`
2. **Check Logs**: Look at service logs for error messages
3. **Run Health Checks**: Use built-in health check endpoints
4. **Community Support**: GitHub issues and discussions

### Diagnostic Information

```bash
# Collect diagnostic info
docker-compose ps
docker-compose logs --tail=100
curl https://localhost/healthz
python backend/scripts/security_scan.py
```

### Emergency Procedures

**Complete System Reset:**
```bash
# WARNING: This will delete all data
docker-compose down -v
docker system prune -af
git clean -fdx
```

**Restore from Backup:**
```bash
# Stop services
docker-compose down

# Restore from latest backup
python backend/scripts/restore_backup.py --backup-id YYYYMMDD_HHMMSS

# Restart services
docker-compose up -d
```

---

**Installation Support**: Create an issue if you encounter problems  
**Last Updated**: September 12, 2025  
**Version**: 1.0.0-mvp
