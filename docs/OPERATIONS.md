# Enterprise AI Automation Platform - Operations Manual

## 🎯 Production Operations Guide

### Daily Operations Checklist

**Morning Health Check (5 minutes):**
- [ ] Check system dashboard: `https://localhost/dashboard`
- [ ] Verify all services running: `docker-compose ps`
- [ ] Review overnight backup status: `tail /var/log/eaa/backup.log`
- [ ] Check pending approvals: Navigate to `/dashboard/approvals`
- [ ] Monitor worker queues: Check `/dashboard/monitoring`

**Evening Review (10 minutes):**
- [ ] Review audit logs for security events
- [ ] Check task completion rates
- [ ] Verify data source ingestion status
- [ ] Review system performance metrics

### Weekly Operations

**Monday - System Maintenance:**
- [ ] Review backup retention and cleanup
- [ ] Check disk space and resource usage
- [ ] Update system documentation
- [ ] Review user access and permissions

**Wednesday - Performance Review:**
- [ ] Analyze task processing times
- [ ] Review LLM response performance
- [ ] Check database query performance
- [ ] Optimize worker queue distribution

**Friday - Security Review:**
- [ ] Review security scan results
- [ ] Check for dependency updates
- [ ] Audit user access logs
- [ ] Review PII detection accuracy

### Monthly Operations

**Security and Compliance:**
- [ ] Full security audit
- [ ] Compliance report generation
- [ ] User access review
- [ ] Backup recovery testing

**Capacity Planning:**
- [ ] Resource usage analysis
- [ ] Storage growth planning
- [ ] Performance trend analysis
- [ ] Scaling recommendations

## 🔍 Monitoring and Alerting

### Key Metrics to Monitor

**System Health:**
- API response times (< 500ms)
- Database connection pool usage (< 80%)
- Redis memory usage (< 512MB)
- Worker queue lengths (< 100 jobs)

**Business Metrics:**
- Task completion rate (> 95%)
- Data ingestion volume (documents/hour)
- PII detection accuracy
- User approval response time

**Security Metrics:**
- Failed authentication attempts
- Unauthorized access attempts
- PII data access events
- Audit log completeness

### Alert Thresholds

**Critical Alerts (Immediate Response):**
- Any service down > 5 minutes
- Database connection failures
- Security breach indicators
- Backup failures

**Warning Alerts (Response within 4 hours):**
- High error rates (> 5%)
- Performance degradation (> 2x normal)
- Queue backlog (> 1000 jobs)
- Disk space low (< 20%)

**Info Alerts (Daily Review):**
- Completed backups
- Security scan results
- Performance reports
- Usage statistics

### Monitoring Endpoints

**Health Checks:**
```bash
# Overall system health
curl https://localhost/healthz

# Component health
curl https://localhost/api/llm/health
curl https://localhost/api/tasks/stats/workers
curl https://localhost/api/llm/rag/stats
```

**Performance Metrics:**
```bash
# Database performance
docker-compose exec postgres psql -U eaa_user -d eaa_db -c "SELECT * FROM pg_stat_activity;"

# Redis performance
docker-compose exec redis redis-cli info memory

# Worker performance
curl https://localhost/api/tasks/stats/workers
```

## 🛠️ Maintenance Procedures

### Backup Operations

**Daily Automated Backup:**
- Configured via cron: `0 2 * * *`
- Location: `/backups/`
- Retention: 30 days
- Components: PostgreSQL, MinIO, Qdrant, system config

**Manual Backup:**
```bash
# Full system backup
python backend/scripts/backup_system.py

# Component-specific backup
python backend/scripts/backup_system.py --component postgres

# Verify backup integrity
python backend/scripts/verify_backup.py --backup-id YYYYMMDD_HHMMSS
```

**Backup Verification:**
```bash
# Test restore (dry run)
python backend/scripts/restore_backup.py --backup-id YYYYMMDD_HHMMSS --dry-run

# Verify backup checksums
python backend/scripts/verify_backup_integrity.py
```

### Database Maintenance

**Daily Maintenance (Automated):**
- Table statistics update: `ANALYZE`
- Old audit log cleanup (> 90 days)
- Connection pool optimization
- Index maintenance

**Weekly Maintenance:**
```bash
# Manual database maintenance
docker-compose exec postgres psql -U eaa_user -d eaa_db -c "VACUUM ANALYZE;"

# Check database size
docker-compose exec postgres psql -U eaa_user -d eaa_db -c "SELECT pg_size_pretty(pg_database_size('eaa_db'));"

# Monitor slow queries
docker-compose exec postgres psql -U eaa_user -d eaa_db -c "SELECT query, mean_time, calls FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;"
```

### Worker Queue Management

**Monitor Queue Health:**
```bash
# Check queue lengths
curl https://localhost/api/tasks/stats/workers | jq '.queues'

# Monitor failed jobs
docker-compose exec redis redis-cli llen rq:queue:failed

# Restart workers if needed
docker-compose restart worker
```

**Queue Optimization:**
```bash
# Clear failed jobs (after investigation)
docker-compose exec backend python -c "
from app.workers.redis_client import cleanup_failed_jobs
result = cleanup_failed_jobs('default', max_age_hours=24)
print(f'Cleaned up {result} failed jobs')
"
```

### Log Management

**Log Rotation:**
- Configured via logrotate: `/etc/logrotate.d/eaa`
- Daily rotation with 30-day retention
- Automatic compression

**Log Analysis:**
```bash
# Error analysis
grep -i error /var/log/eaa/*.log | tail -20

# Performance analysis
grep "Response.*ms" /var/log/eaa/*.log | awk '{print $NF}' | sort -n

# Security events
grep -i "security\|auth\|denied" /var/log/eaa/*.log
```

## 🚨 Incident Response

### Incident Classification

**P0 - Critical (Response: Immediate)**
- Complete system outage
- Data breach or security incident
- Data corruption or loss

**P1 - High (Response: 1 hour)**
- Major feature unavailable
- Performance severely degraded
- Authentication system down

**P2 - Medium (Response: 4 hours)**
- Minor feature issues
- Performance degradation
- Non-critical errors

**P3 - Low (Response: 24 hours)**
- Cosmetic issues
- Enhancement requests
- Documentation updates

### Common Incident Procedures

**Service Outage:**
```bash
# 1. Check service status
docker-compose ps

# 2. Review logs
docker-compose logs --tail=100 [service-name]

# 3. Restart affected service
docker-compose restart [service-name]

# 4. Verify recovery
curl https://localhost/healthz
```

**Database Issues:**
```bash
# 1. Check database connectivity
docker-compose exec postgres pg_isready -U eaa_user

# 2. Check database locks
docker-compose exec postgres psql -U eaa_user -d eaa_db -c "SELECT * FROM pg_locks WHERE NOT granted;"

# 3. Check disk space
df -h

# 4. Restart database if needed
docker-compose restart postgres
```

**Performance Issues:**
```bash
# 1. Check resource usage
docker stats

# 2. Check worker queues
curl https://localhost/api/tasks/stats/workers

# 3. Scale workers if needed
docker-compose up -d --scale worker=3

# 4. Monitor improvement
watch -n 5 'curl -s https://localhost/api/tasks/stats/workers | jq ".queues"'
```

### Escalation Procedures

**Internal Escalation:**
1. **L1 Support**: Initial response and basic troubleshooting
2. **L2 Support**: Advanced troubleshooting and configuration
3. **L3 Support**: Development team and architecture changes

**External Escalation:**
- **Security Incidents**: CISO and legal team
- **Data Issues**: Data protection officer
- **Infrastructure**: Cloud provider support

## 📈 Performance Optimization

### Database Optimization

**Query Performance:**
```sql
-- Enable query statistics
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Monitor slow queries
SELECT query, mean_time, calls 
FROM pg_stat_statements 
ORDER BY mean_time DESC 
LIMIT 10;

-- Index usage analysis
SELECT schemaname, tablename, attname, n_distinct, correlation 
FROM pg_stats 
WHERE schemaname = 'public';
```

**Connection Pooling:**
```python
# SQLAlchemy engine configuration
engine = create_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True,
    pool_recycle=3600
)
```

### Worker Optimization

**Queue Configuration:**
```python
# Optimal queue setup
QUEUE_CONFIGS = {
    "high": {"workers": 2, "timeout": 3600},
    "default": {"workers": 4, "timeout": 1800},
    "long": {"workers": 2, "timeout": 7200},
    "email": {"workers": 3, "timeout": 900}
}
```

**Scaling Workers:**
```bash
# Scale based on queue length
docker-compose up -d --scale worker=5
```

### LLM Optimization

**Model Configuration:**
```python
# Optimized Ollama settings
OLLAMA_CONFIG = {
    "num_parallel": 2,
    "num_ctx": 4096,
    "temperature": 0.7,
    "top_p": 0.9
}
```

**GPU Acceleration:**
```bash
# Enable GPU support
export OLLAMA_GPU_ENABLED=true
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

## 🔐 Security Operations

### Access Management

**User Lifecycle:**
1. **Onboarding**: Create user in Keycloak, assign roles
2. **Role Changes**: Update role assignments
3. **Offboarding**: Disable user, audit access history

**Permission Audit:**
```bash
# Export user roles
curl -H "Authorization: Bearer $ADMIN_TOKEN" \
  "$KEYCLOAK_URL/admin/realms/eaa-realm/users" | \
  jq '.[] | {username: .username, roles: .realmRoles}'
```

### Audit Operations

**Daily Audit Review:**
```bash
# Review high-severity events
curl https://localhost/api/audit/logs?severity=ERROR,CRITICAL

# Check PII access events
curl https://localhost/api/audit/logs?contains_pii=true

# Review failed authentication
curl https://localhost/api/audit/logs?action=ACCESS_DENIED
```

**Compliance Reporting:**
```bash
# Generate monthly compliance report
python backend/scripts/compliance_report.py --month $(date +%Y-%m)

# Export audit logs for external review
python backend/scripts/export_audit_logs.py --start-date 2024-01-01 --end-date 2024-01-31
```

### Incident Response

**Security Incident Playbook:**

1. **Detection**: Monitor alerts and audit logs
2. **Containment**: Isolate affected systems
3. **Investigation**: Analyze logs and determine scope
4. **Eradication**: Remove threats and vulnerabilities
5. **Recovery**: Restore normal operations
6. **Lessons Learned**: Update procedures and controls

**Data Breach Response:**
1. **Immediate**: Stop data processing, preserve logs
2. **Assessment**: Determine data types and volume affected
3. **Notification**: Inform stakeholders per policy
4. **Remediation**: Implement fixes and monitoring
5. **Documentation**: Complete incident report

## 📞 Support Contacts

### Internal Support

- **Platform Team**: platform-team@company.com
- **Security Team**: security@company.com
- **Infrastructure**: infrastructure@company.com

### External Support

- **Docker Support**: Enterprise support contract
- **PostgreSQL**: Community forums and documentation
- **Keycloak**: Red Hat support (if applicable)

---

**Operations Manual Version**: 1.0.0-mvp  
**Last Updated**: September 12, 2025  
**Next Review**: October 12, 2025
