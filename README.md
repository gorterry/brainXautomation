# Enterprise AI Automation Platform (EAA)

## 🚀 MVP Build - 25 Day Sprint

A comprehensive enterprise-grade AI automation platform designed for rapid deployment and scalable operations.

## 📋 Project Overview

**Timeline**: 25 days to production  
**Architecture**: Microservices with Docker containerization  
**Tech Stack**: FastAPI, Next.js, PostgreSQL, Redis, Qdrant, n8n  
**Deployment**: Self-hosted with enterprise security  

## 🏗️ System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Next.js UI   │    │   FastAPI Core  │    │  Data Pipeline  │
│   (Frontend)    │◄──►│   (Backend)     │◄──►│  (Connectors)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Keycloak      │    │   PostgreSQL    │    │     Qdrant      │
│   (Auth/IAM)    │    │   (Database)    │    │   (Vector DB)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │      n8n        │
                    │   (Workflows)   │
                    └─────────────────┘
```

## 📁 Project Structure

```
enterprise-ai-automation/
├── README.md                 # This file
├── CODEOWNERS               # Code ownership and review assignments
├── docker-compose.yml       # Multi-service orchestration
├── .env.example            # Environment variables template
├── docs/                   # Documentation
│   ├── INSTALL.md         # Installation guide
│   ├── API.md             # API documentation
│   └── OPERATIONS.md      # Operations manual
├── infra/                 # Infrastructure as Code
│   ├── traefik/          # Reverse proxy configuration
│   ├── postgres/         # Database initialization
│   └── keycloak/         # Identity provider setup
├── backend/              # FastAPI application
│   ├── app/             # Main application code
│   ├── models/          # SQLAlchemy models
│   ├── api/             # API endpoints
│   ├── workers/         # Background job workers
│   └── tests/           # Backend tests
├── connectors/          # Data source connectors
│   ├── imap/           # Email connector
│   ├── graph/          # Microsoft Graph API
│   └── common/         # Shared connector utilities
├── workflows/          # n8n workflow definitions
│   ├── meeting-email/  # Meeting → Email automation
│   └── strategy/       # Strategy report generation
├── rag/               # RAG pipeline components
│   ├── chunking/      # Document chunking
│   ├── embeddings/    # Vector embeddings
│   └── retrieval/     # Hybrid search
└── ui/               # Next.js frontend
    ├── components/   # React components
    ├── pages/       # Application pages
    └── styles/      # CSS/styling
```

## 🚦 Development Phases

### Phase 1: Setup (Days 1-2) ✅
- [x] Repository initialization with Git structure
- [x] Branch strategy (main/dev)
- [x] CODEOWNERS configuration
- [ ] Initial documentation

### Phase 2: Infrastructure Bootstrap (Days 3-5)
- [ ] Docker Compose orchestration
- [ ] Traefik reverse proxy with TLS
- [ ] Database initialization (PostgreSQL)
- [ ] Vector database setup (Qdrant)
- [ ] Cache layer (Redis)
- [ ] Object storage (MinIO)

### Phase 3: Backend Core (Days 6-10)
- [ ] FastAPI application skeleton
- [ ] Core API endpoints
- [ ] SQLAlchemy models and migrations
- [ ] Redis/RQ worker integration
- [ ] Keycloak OIDC authentication

### Phase 4: Data Pipeline (Days 11-15)
- [ ] IMAP email connector
- [ ] Microsoft Graph connector
- [ ] PII redaction with Presidio
- [ ] Document chunking and embeddings
- [ ] Hybrid search implementation

### Phase 5: AI & Workflows (Days 16-20)
- [ ] Ollama local LLM serving
- [ ] LLM client integration with streaming
- [ ] n8n workflow platform deployment
- [ ] Meeting → Email automation workflow
- [ ] Strategy report generation workflow

### Phase 6: Outputs & UI (Days 21-22)
- [ ] Email/calendar output adapters
- [ ] Next.js operator console
- [ ] Keycloak authentication integration
- [ ] Human-in-the-loop approval screens

### Phase 7: Hardening & Testing (Days 23-25)
- [ ] Security hardening
- [ ] Audit logging and replay API
- [ ] Backup and recovery procedures
- [ ] End-to-end testing
- [ ] Performance optimization
- [ ] Production documentation
- [ ] v1.0.0-mvp release

## 🛠️ Quick Start

### Prerequisites
- Docker & Docker Compose
- Git
- Node.js 18+ (for UI development)
- Python 3.11+ (for backend development)

### Development Setup
```bash
# Clone repository
git clone <repository-url>
cd enterprise-ai-automation

# Copy environment template
cp .env.example .env

# Start all services
docker-compose up -d

# Initialize database
docker-compose exec backend alembic upgrade head

# Access services
# - UI: https://localhost (Traefik routing)
# - API: https://localhost/api
# - n8n: https://localhost/n8n
# - Keycloak: https://localhost/auth
```

## 🔧 Configuration

### Environment Variables
Key configuration options in `.env`:
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `QDRANT_URL`: Qdrant vector database URL
- `KEYCLOAK_URL`: Identity provider URL
- `OLLAMA_BASE_URL`: Local LLM serving endpoint
- `MINIO_*`: Object storage configuration

### Security Configuration
- TLS certificates managed by Traefik
- OIDC authentication via Keycloak
- Role-based access control (RBAC)
- PII redaction in data pipeline
- Audit logging for compliance

## 📊 Monitoring & Operations

### Health Checks
- `/healthz` - Application health
- `/metrics` - Prometheus metrics
- `/status` - System status dashboard

### Logging
- Structured JSON logging
- Centralized log aggregation
- Audit trail for all operations

### Backups
- Automated database backups
- Vector database snapshots
- Configuration backup procedures

## 🤝 Contributing

### Development Workflow
1. Create feature branch from `dev`
2. Use Cursor AI for code generation
3. Daily commits with descriptive messages
4. Code review via CODEOWNERS
5. Merge to `dev`, then `main` for releases

### Code Standards
- Python: Black formatter, type hints
- JavaScript/TypeScript: Prettier, ESLint
- Docker: Multi-stage builds, security scanning
- Documentation: Keep README and docs/ updated

## 📚 Documentation Links

- [Installation Guide](docs/INSTALL.md)
- [API Documentation](docs/API.md)
- [Operations Manual](docs/OPERATIONS.md)
- [Architecture Decision Records](docs/adr/)

## 🏷️ Version History

- `v1.0.0-mvp` - Initial MVP release (Target: Day 25)

## 📝 License

Enterprise License - Internal Use Only

---

**Tech Lead**: Cursor AI-Assisted Development  
**Target Go-Live**: T+25 days  
**Last Updated**: September 12, 2025
