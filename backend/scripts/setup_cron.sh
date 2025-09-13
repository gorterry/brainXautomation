#!/bin/bash

# Setup cron jobs for Enterprise AI Automation Platform
# This script configures automated backups and maintenance tasks

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PYTHON_PATH="${PROJECT_ROOT}/venv/bin/python"
BACKUP_SCRIPT="${SCRIPT_DIR}/backup_system.py"
LOG_DIR="/var/log/eaa"
CRON_USER="${CRON_USER:-eaa}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Setting up cron jobs for EAA Platform...${NC}"

# Create log directory
sudo mkdir -p "$LOG_DIR"
sudo chown -R "$CRON_USER:$CRON_USER" "$LOG_DIR"

# Create backup directory
BACKUP_DIR="${BACKUP_DIR:-/backups}"
sudo mkdir -p "$BACKUP_DIR"
sudo chown -R "$CRON_USER:$CRON_USER" "$BACKUP_DIR"

# Ensure backup script is executable
chmod +x "$BACKUP_SCRIPT"

# Create cron configuration
CRON_CONFIG="/tmp/eaa_cron_config"

cat > "$CRON_CONFIG" << EOF
# Enterprise AI Automation Platform - Automated Tasks
# Generated on $(date)

# Environment variables
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin
MAILTO=""

# Daily full backup at 2 AM
0 2 * * * $PYTHON_PATH $BACKUP_SCRIPT >> $LOG_DIR/backup.log 2>&1

# Weekly backup cleanup (remove backups older than 30 days) - Sundays at 3 AM
0 3 * * 0 $PYTHON_PATH $BACKUP_SCRIPT --cleanup >> $LOG_DIR/cleanup.log 2>&1

# Daily database maintenance at 1 AM
0 1 * * * $PYTHON_PATH $SCRIPT_DIR/db_maintenance.py >> $LOG_DIR/maintenance.log 2>&1

# Hourly log rotation check
0 * * * * /usr/sbin/logrotate -f /etc/logrotate.d/eaa >> $LOG_DIR/logrotate.log 2>&1

# Daily system health check at 6 AM
0 6 * * * $PYTHON_PATH $SCRIPT_DIR/health_check.py >> $LOG_DIR/health.log 2>&1

# Weekly security scan - Saturdays at 4 AM
0 4 * * 6 $PYTHON_PATH $SCRIPT_DIR/security_scan.py >> $LOG_DIR/security.log 2>&1

EOF

# Install cron configuration
echo -e "${YELLOW}Installing cron configuration for user: $CRON_USER${NC}"

if id "$CRON_USER" &>/dev/null; then
    sudo -u "$CRON_USER" crontab "$CRON_CONFIG"
    echo -e "${GREEN}✅ Cron jobs installed successfully${NC}"
else
    echo -e "${RED}❌ User $CRON_USER does not exist. Creating...${NC}"
    sudo useradd -r -s /bin/bash -d /opt/eaa -c "EAA Service User" "$CRON_USER"
    sudo -u "$CRON_USER" crontab "$CRON_CONFIG"
    echo -e "${GREEN}✅ User created and cron jobs installed${NC}"
fi

# Create logrotate configuration
echo -e "${YELLOW}Setting up log rotation...${NC}"

sudo tee /etc/logrotate.d/eaa > /dev/null << EOF
$LOG_DIR/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 $CRON_USER $CRON_USER
    postrotate
        /bin/systemctl reload rsyslog > /dev/null 2>&1 || true
    endscript
}
EOF

# Create systemd service for backup monitoring
echo -e "${YELLOW}Creating backup monitoring service...${NC}"

sudo tee /etc/systemd/system/eaa-backup-monitor.service > /dev/null << EOF
[Unit]
Description=EAA Platform Backup Monitor
After=network.target

[Service]
Type=simple
User=$CRON_USER
WorkingDirectory=$PROJECT_ROOT
ExecStart=$PYTHON_PATH $SCRIPT_DIR/backup_monitor.py
Restart=always
RestartSec=60
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Create backup monitoring script
cat > "$SCRIPT_DIR/backup_monitor.py" << 'EOF'
#!/usr/bin/env python3
"""
Backup monitoring service for EAA Platform
Monitors backup status and sends alerts on failures
"""
import time
import logging
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class BackupMonitor:
    def __init__(self):
        self.backup_dir = Path(os.getenv("BACKUP_DIR", "/backups"))
        self.max_backup_age_hours = 26  # Alert if no backup in 26 hours
        self.check_interval = 3600  # Check every hour
        
    def check_backup_status(self):
        """Check if recent backups exist"""
        try:
            # Find most recent backup
            backup_files = list(self.backup_dir.glob("full_backup_*.tar.gz*"))
            
            if not backup_files:
                self.send_alert("No backup files found")
                return False
            
            # Get most recent backup
            latest_backup = max(backup_files, key=lambda f: f.stat().st_mtime)
            backup_age = datetime.now() - datetime.fromtimestamp(latest_backup.stat().st_mtime)
            
            if backup_age.total_seconds() > (self.max_backup_age_hours * 3600):
                self.send_alert(f"Latest backup is {backup_age} old: {latest_backup}")
                return False
            
            logger.info(f"Backup status OK - Latest: {latest_backup} ({backup_age} ago)")
            return True
            
        except Exception as e:
            self.send_alert(f"Error checking backup status: {e}")
            return False
    
    def send_alert(self, message):
        """Send backup alert"""
        logger.error(f"BACKUP ALERT: {message}")
        
        # In production, integrate with alerting system (email, Slack, etc.)
        alert_data = {
            "timestamp": datetime.now().isoformat(),
            "service": "eaa-backup-monitor",
            "level": "error",
            "message": message
        }
        
        # Write alert to file for external monitoring
        alert_file = "/tmp/eaa_backup_alert.json"
        with open(alert_file, 'w') as f:
            json.dump(alert_data, f)
    
    def run(self):
        """Main monitoring loop"""
        logger.info("Starting EAA backup monitor...")
        
        while True:
            try:
                self.check_backup_status()
                time.sleep(self.check_interval)
            except KeyboardInterrupt:
                logger.info("Backup monitor stopped")
                break
            except Exception as e:
                logger.error(f"Monitor error: {e}")
                time.sleep(60)  # Wait 1 minute on error

if __name__ == "__main__":
    monitor = BackupMonitor()
    monitor.run()
EOF

chmod +x "$SCRIPT_DIR/backup_monitor.py"

# Enable and start the monitoring service
sudo systemctl daemon-reload
sudo systemctl enable eaa-backup-monitor.service
sudo systemctl start eaa-backup-monitor.service

# Create health check script
cat > "$SCRIPT_DIR/health_check.py" << 'EOF'
#!/usr/bin/env python3
"""
Daily health check for EAA Platform
"""
import sys
import os
import requests
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def check_api_health():
    """Check API health"""
    try:
        response = requests.get("http://localhost:8000/healthz", timeout=10)
        return response.status_code == 200
    except:
        return False

def check_database():
    """Check database connectivity"""
    try:
        from app.database import SessionLocal
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        return True
    except:
        return False

def main():
    health_status = {
        "timestamp": datetime.now().isoformat(),
        "api": check_api_health(),
        "database": check_database()
    }
    
    print(json.dumps(health_status, indent=2))
    
    if not all(health_status.values()):
        sys.exit(1)

if __name__ == "__main__":
    main()
EOF

chmod +x "$SCRIPT_DIR/health_check.py"

# Create database maintenance script
cat > "$SCRIPT_DIR/db_maintenance.py" << 'EOF'
#!/usr/bin/env python3
"""
Database maintenance tasks
"""
import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.models import AuditLog

def cleanup_old_audit_logs(days=90):
    """Clean up audit logs older than specified days"""
    db = SessionLocal()
    try:
        cutoff_date = datetime.now() - timedelta(days=days)
        deleted = db.query(AuditLog).filter(AuditLog.created_at < cutoff_date).delete()
        db.commit()
        print(f"Cleaned up {deleted} old audit log entries")
    finally:
        db.close()

def analyze_database():
    """Run database analysis"""
    db = SessionLocal()
    try:
        db.execute("ANALYZE;")
        db.commit()
        print("Database analysis completed")
    finally:
        db.close()

def main():
    print(f"Starting database maintenance: {datetime.now()}")
    cleanup_old_audit_logs()
    analyze_database()
    print("Database maintenance completed")

if __name__ == "__main__":
    main()
EOF

chmod +x "$SCRIPT_DIR/db_maintenance.py"

# Show current cron jobs
echo -e "${GREEN}Current cron jobs for $CRON_USER:${NC}"
sudo -u "$CRON_USER" crontab -l

# Show service status
echo -e "${GREEN}Backup monitor service status:${NC}"
sudo systemctl status eaa-backup-monitor.service --no-pager -l

# Cleanup
rm -f "$CRON_CONFIG"

echo -e "${GREEN}✅ Cron setup completed successfully!${NC}"
echo -e "${YELLOW}Scheduled tasks:${NC}"
echo "  • Daily backups at 2:00 AM"
echo "  • Weekly cleanup on Sundays at 3:00 AM"
echo "  • Daily maintenance at 1:00 AM"
echo "  • Hourly log rotation"
echo "  • Daily health checks at 6:00 AM"
echo "  • Weekly security scans on Saturdays at 4:00 AM"
echo ""
echo -e "${YELLOW}Log files location: $LOG_DIR${NC}"
echo -e "${YELLOW}Backup location: $BACKUP_DIR${NC}"
echo ""
echo -e "${GREEN}To manually run a backup: $PYTHON_PATH $BACKUP_SCRIPT${NC}"
echo -e "${GREEN}To check service status: sudo systemctl status eaa-backup-monitor${NC}"
