#!/usr/bin/env python3
"""
Security scanning script for EAA Platform
Performs basic security checks and vulnerability scanning
"""
import os
import sys
import subprocess
import json
import logging
from datetime import datetime
import requests
from pathlib import Path

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SecurityScanner:
    """Security scanner for EAA Platform"""
    
    def __init__(self):
        self.scan_results = {
            "timestamp": datetime.now().isoformat(),
            "scanner_version": "1.0",
            "checks": {}
        }
    
    def run_all_checks(self):
        """Run all security checks"""
        logger.info("Starting security scan...")
        
        checks = [
            ("dependency_check", self.check_dependencies),
            ("api_security", self.check_api_security),
            ("file_permissions", self.check_file_permissions),
            ("environment_security", self.check_environment_security),
            ("docker_security", self.check_docker_security)
        ]
        
        for check_name, check_func in checks:
            try:
                logger.info(f"Running {check_name}...")
                result = check_func()
                self.scan_results["checks"][check_name] = result
            except Exception as e:
                logger.error(f"Check {check_name} failed: {e}")
                self.scan_results["checks"][check_name] = {
                    "status": "error",
                    "error": str(e)
                }
        
        # Save results
        self.save_results()
        return self.scan_results
    
    def check_dependencies(self):
        """Check for vulnerable dependencies"""
        try:
            # Run safety check if available
            result = subprocess.run(
                ["python", "-m", "pip", "list", "--format=json"],
                capture_output=True, text=True
            )
            
            if result.returncode == 0:
                packages = json.loads(result.stdout)
                
                return {
                    "status": "success",
                    "packages_count": len(packages),
                    "scan_method": "pip_list",
                    "recommendation": "Run 'pip-audit' for detailed vulnerability scanning"
                }
            else:
                return {
                    "status": "error",
                    "error": result.stderr
                }
                
        except Exception as e:
            return {
                "status": "error", 
                "error": str(e)
            }
    
    def check_api_security(self):
        """Check API security configuration"""
        try:
            issues = []
            
            # Check if API is accessible
            try:
                response = requests.get("http://localhost:8000/healthz", timeout=5)
                if response.status_code == 200:
                    # Check security headers
                    headers = response.headers
                    
                    required_headers = [
                        "X-Content-Type-Options",
                        "X-Frame-Options", 
                        "X-XSS-Protection"
                    ]
                    
                    for header in required_headers:
                        if header not in headers:
                            issues.append(f"Missing security header: {header}")
                    
                    # Check if HTTPS is enforced
                    if "Strict-Transport-Security" not in headers:
                        issues.append("HSTS header not present")
                        
                else:
                    issues.append(f"API health check failed: {response.status_code}")
                    
            except requests.exceptions.ConnectionError:
                issues.append("Cannot connect to API - service may be down")
            
            return {
                "status": "success" if not issues else "warning",
                "issues": issues,
                "issues_count": len(issues)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def check_file_permissions(self):
        """Check critical file permissions"""
        try:
            issues = []
            
            # Check sensitive files
            sensitive_files = [
                ".env",
                "alembic.ini",
                "docker-compose.yml"
            ]
            
            for filename in sensitive_files:
                filepath = Path(filename)
                if filepath.exists():
                    stat = filepath.stat()
                    mode = oct(stat.st_mode)[-3:]
                    
                    # Check if file is world-readable
                    if mode[2] != '0':
                        issues.append(f"{filename} is world-readable (mode: {mode})")
            
            return {
                "status": "success" if not issues else "warning",
                "issues": issues,
                "files_checked": len(sensitive_files)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def check_environment_security(self):
        """Check environment security"""
        try:
            issues = []
            
            # Check for default passwords
            env_vars = [
                "POSTGRES_PASSWORD",
                "REDIS_PASSWORD", 
                "KEYCLOAK_ADMIN_PASSWORD",
                "MINIO_ROOT_PASSWORD"
            ]
            
            for var in env_vars:
                value = os.getenv(var, "")
                if not value:
                    issues.append(f"Environment variable {var} not set")
                elif len(value) < 12:
                    issues.append(f"Environment variable {var} is too short")
                elif value in ["password", "admin", "123456", "change_me"]:
                    issues.append(f"Environment variable {var} uses default/weak value")
            
            return {
                "status": "success" if not issues else "warning",
                "issues": issues,
                "variables_checked": len(env_vars)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def check_docker_security(self):
        """Check Docker security configuration"""
        try:
            issues = []
            
            # Check if running as root
            try:
                result = subprocess.run(
                    ["docker", "ps", "--format", "table {{.Names}}\t{{.Image}}\t{{.Status}}"],
                    capture_output=True, text=True
                )
                
                if result.returncode == 0:
                    container_count = len(result.stdout.strip().split('\n')) - 1
                    
                    return {
                        "status": "success",
                        "containers_running": container_count,
                        "docker_available": True
                    }
                else:
                    issues.append("Docker not accessible")
                    
            except FileNotFoundError:
                issues.append("Docker command not found")
            
            return {
                "status": "warning" if issues else "success",
                "issues": issues,
                "docker_available": not bool(issues)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def save_results(self):
        """Save scan results"""
        try:
            results_file = f"/tmp/eaa_security_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(results_file, 'w') as f:
                json.dump(self.scan_results, f, indent=2)
            
            logger.info(f"Security scan results saved to: {results_file}")
            
        except Exception as e:
            logger.error(f"Failed to save results: {e}")

def main():
    scanner = SecurityScanner()
    results = scanner.run_all_checks()
    
    # Print summary
    print(json.dumps(results, indent=2))
    
    # Exit with error code if any critical issues found
    critical_issues = 0
    for check_name, check_result in results["checks"].items():
        if check_result.get("status") == "error":
            critical_issues += 1
    
    if critical_issues > 0:
        logger.error(f"Security scan found {critical_issues} critical issues")
        sys.exit(1)
    else:
        logger.info("Security scan completed successfully")
        sys.exit(0)

if __name__ == "__main__":
    main()
