#!/usr/bin/env python3
"""
Comprehensive backup script for Enterprise AI Automation Platform
Backs up PostgreSQL, MinIO, and Qdrant with compression and encryption
"""
import os
import sys
import subprocess
import logging
import json
import gzip
import shutil
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import tarfile
import tempfile

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.minio_service import MinIOService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('/var/log/eaa-backup.log', mode='a')
    ]
)
logger = logging.getLogger(__name__)

class BackupManager:
    """
    Comprehensive backup manager for all system components
    """
    
    def __init__(self, config_file: str = None):
        self.config = self._load_config(config_file)
        self.backup_root = Path(self.config.get("backup_root", "/backups"))
        self.retention_days = self.config.get("retention_days", 30)
        self.compression_level = self.config.get("compression_level", 6)
        self.encrypt_backups = self.config.get("encrypt_backups", True)
        self.encryption_key = self.config.get("encryption_key", os.getenv("BACKUP_ENCRYPTION_KEY"))
        
        # Initialize services
        self.minio_service = MinIOService()
        
        # Ensure backup directories exist
        self.backup_root.mkdir(parents=True, exist_ok=True)
        (self.backup_root / "postgres").mkdir(exist_ok=True)
        (self.backup_root / "minio").mkdir(exist_ok=True)
        (self.backup_root / "qdrant").mkdir(exist_ok=True)
        (self.backup_root / "system").mkdir(exist_ok=True)
    
    def _load_config(self, config_file: str) -> dict:
        """Load backup configuration"""
        default_config = {
            "postgres": {
                "host": os.getenv("POSTGRES_HOST", "localhost"),
                "port": int(os.getenv("POSTGRES_PORT", "5432")),
                "database": os.getenv("POSTGRES_DB", "eaa_db"),
                "username": os.getenv("POSTGRES_USER", "eaa_user"),
                "password": os.getenv("POSTGRES_PASSWORD", "eaa_secure_password")
            },
            "minio": {
                "endpoint": os.getenv("MINIO_ENDPOINT", "localhost:9000"),
                "access_key": os.getenv("MINIO_ACCESS_KEY", "minioadmin"),
                "secret_key": os.getenv("MINIO_SECRET_KEY", "minioadmin123"),
                "buckets": ["documents", "audit-snapshots", "system-backups"]
            },
            "qdrant": {
                "host": os.getenv("QDRANT_HOST", "localhost"),
                "port": int(os.getenv("QDRANT_PORT", "6333")),
                "collections": ["document_embeddings", "chunk_embeddings"]
            },
            "backup_root": "/backups",
            "retention_days": 30,
            "compression_level": 6,
            "encrypt_backups": True
        }
        
        if config_file and os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    custom_config = json.load(f)
                    default_config.update(custom_config)
            except Exception as e:
                logger.error(f"Error loading config file: {e}")
        
        return default_config
    
    def create_full_backup(self) -> dict:
        """Create full system backup"""
        backup_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        logger.info(f"Starting full backup: {backup_id}")
        
        backup_results = {
            "backup_id": backup_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "components": {},
            "status": "started"
        }
        
        try:
            # Backup PostgreSQL
            logger.info("Backing up PostgreSQL...")
            postgres_result = self._backup_postgres(backup_id)
            backup_results["components"]["postgres"] = postgres_result
            
            # Backup MinIO
            logger.info("Backing up MinIO...")
            minio_result = self._backup_minio(backup_id)
            backup_results["components"]["minio"] = minio_result
            
            # Backup Qdrant
            logger.info("Backing up Qdrant...")
            qdrant_result = self._backup_qdrant(backup_id)
            backup_results["components"]["qdrant"] = qdrant_result
            
            # Create system metadata backup
            logger.info("Creating system metadata backup...")
            system_result = self._backup_system_metadata(backup_id)
            backup_results["components"]["system"] = system_result
            
            # Create consolidated backup archive
            logger.info("Creating consolidated backup archive...")
            archive_result = self._create_backup_archive(backup_id)
            backup_results["archive"] = archive_result
            
            backup_results["status"] = "completed"
            backup_results["completed_at"] = datetime.now(timezone.utc).isoformat()
            
            # Store backup metadata in MinIO
            await self.minio_service.create_backup_snapshot(backup_id, backup_results)
            
            logger.info(f"Full backup completed: {backup_id}")
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            backup_results["status"] = "failed"
            backup_results["error"] = str(e)
        
        return backup_results
    
    def _backup_postgres(self, backup_id: str) -> dict:
        """Backup PostgreSQL database"""
        try:
            backup_file = self.backup_root / "postgres" / f"postgres_{backup_id}.sql"
            
            # Set environment variables for pg_dump
            env = os.environ.copy()
            env["PGPASSWORD"] = self.config["postgres"]["password"]
            
            # Create pg_dump command
            cmd = [
                "pg_dump",
                "-h", self.config["postgres"]["host"],
                "-p", str(self.config["postgres"]["port"]),
                "-U", self.config["postgres"]["username"],
                "-d", self.config["postgres"]["database"],
                "--verbose",
                "--no-owner",
                "--no-privileges",
                "-f", str(backup_file)
            ]
            
            # Execute backup
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise Exception(f"pg_dump failed: {result.stderr}")
            
            # Compress backup
            compressed_file = f"{backup_file}.gz"
            with open(backup_file, 'rb') as f_in:
                with gzip.open(compressed_file, 'wb', compresslevel=self.compression_level) as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # Remove uncompressed file
            backup_file.unlink()
            
            # Calculate file hash
            file_hash = self._calculate_file_hash(compressed_file)
            file_size = os.path.getsize(compressed_file)
            
            return {
                "status": "success",
                "file": compressed_file,
                "size": file_size,
                "hash": file_hash,
                "compression": "gzip"
            }
            
        except Exception as e:
            logger.error(f"PostgreSQL backup failed: {e}")
            return {
                "status": "failed",
                "error": str(e)
            }
    
    def _backup_minio(self, backup_id: str) -> dict:
        """Backup MinIO data"""
        try:
            backup_dir = self.backup_root / "minio" / backup_id
            backup_dir.mkdir(exist_ok=True)
            
            backed_up_buckets = []
            total_size = 0
            
            for bucket in self.config["minio"]["buckets"]:
                try:
                    bucket_backup_dir = backup_dir / bucket
                    bucket_backup_dir.mkdir(exist_ok=True)
                    
                    # Use mc (MinIO client) to mirror bucket
                    mc_cmd = [
                        "mc", "mirror",
                        f"local/{bucket}",
                        str(bucket_backup_dir),
                        "--overwrite"
                    ]
                    
                    # Configure mc alias (assuming it's set up)
                    subprocess.run([
                        "mc", "alias", "set", "local",
                        f"http://{self.config['minio']['endpoint']}",
                        self.config["minio"]["access_key"],
                        self.config["minio"]["secret_key"]
                    ], capture_output=True)
                    
                    result = subprocess.run(mc_cmd, capture_output=True, text=True)
                    
                    if result.returncode == 0:
                        bucket_size = self._get_directory_size(bucket_backup_dir)
                        total_size += bucket_size
                        backed_up_buckets.append({
                            "bucket": bucket,
                            "status": "success",
                            "size": bucket_size
                        })
                    else:
                        logger.warning(f"Failed to backup bucket {bucket}: {result.stderr}")
                        backed_up_buckets.append({
                            "bucket": bucket,
                            "status": "failed",
                            "error": result.stderr
                        })
                        
                except Exception as e:
                    logger.error(f"Error backing up bucket {bucket}: {e}")
                    backed_up_buckets.append({
                        "bucket": bucket,
                        "status": "failed",
                        "error": str(e)
                    })
            
            # Create tar archive of all buckets
            archive_file = self.backup_root / "minio" / f"minio_{backup_id}.tar.gz"
            with tarfile.open(archive_file, "w:gz", compresslevel=self.compression_level) as tar:
                tar.add(backup_dir, arcname=f"minio_{backup_id}")
            
            # Remove temporary directory
            shutil.rmtree(backup_dir)
            
            file_hash = self._calculate_file_hash(archive_file)
            file_size = os.path.getsize(archive_file)
            
            return {
                "status": "success",
                "file": str(archive_file),
                "size": file_size,
                "hash": file_hash,
                "buckets": backed_up_buckets,
                "total_objects_size": total_size
            }
            
        except Exception as e:
            logger.error(f"MinIO backup failed: {e}")
            return {
                "status": "failed",
                "error": str(e)
            }
    
    def _backup_qdrant(self, backup_id: str) -> dict:
        """Backup Qdrant vector database"""
        try:
            backup_dir = self.backup_root / "qdrant" / backup_id
            backup_dir.mkdir(exist_ok=True)
            
            # Use Qdrant's snapshot API
            import requests
            
            qdrant_url = f"http://{self.config['qdrant']['host']}:{self.config['qdrant']['port']}"
            collections_backed_up = []
            
            for collection in self.config["qdrant"]["collections"]:
                try:
                    # Create snapshot
                    snapshot_response = requests.post(
                        f"{qdrant_url}/collections/{collection}/snapshots",
                        timeout=300
                    )
                    
                    if snapshot_response.status_code == 200:
                        snapshot_info = snapshot_response.json()
                        snapshot_name = snapshot_info["result"]["name"]
                        
                        # Download snapshot
                        download_response = requests.get(
                            f"{qdrant_url}/collections/{collection}/snapshots/{snapshot_name}",
                            timeout=600
                        )
                        
                        if download_response.status_code == 200:
                            snapshot_file = backup_dir / f"{collection}_{snapshot_name}"
                            with open(snapshot_file, 'wb') as f:
                                f.write(download_response.content)
                            
                            collections_backed_up.append({
                                "collection": collection,
                                "status": "success",
                                "snapshot": snapshot_name,
                                "size": os.path.getsize(snapshot_file)
                            })
                        else:
                            collections_backed_up.append({
                                "collection": collection,
                                "status": "failed",
                                "error": f"Download failed: {download_response.status_code}"
                            })
                    else:
                        collections_backed_up.append({
                            "collection": collection,
                            "status": "failed",
                            "error": f"Snapshot creation failed: {snapshot_response.status_code}"
                        })
                        
                except Exception as e:
                    logger.error(f"Error backing up collection {collection}: {e}")
                    collections_backed_up.append({
                        "collection": collection,
                        "status": "failed",
                        "error": str(e)
                    })
            
            # Create tar archive
            archive_file = self.backup_root / "qdrant" / f"qdrant_{backup_id}.tar.gz"
            with tarfile.open(archive_file, "w:gz", compresslevel=self.compression_level) as tar:
                tar.add(backup_dir, arcname=f"qdrant_{backup_id}")
            
            # Remove temporary directory
            shutil.rmtree(backup_dir)
            
            file_hash = self._calculate_file_hash(archive_file)
            file_size = os.path.getsize(archive_file)
            
            return {
                "status": "success",
                "file": str(archive_file),
                "size": file_size,
                "hash": file_hash,
                "collections": collections_backed_up
            }
            
        except Exception as e:
            logger.error(f"Qdrant backup failed: {e}")
            return {
                "status": "failed",
                "error": str(e)
            }
    
    def _backup_system_metadata(self, backup_id: str) -> dict:
        """Backup system configuration and metadata"""
        try:
            metadata_file = self.backup_root / "system" / f"metadata_{backup_id}.json"
            
            metadata = {
                "backup_id": backup_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "version": "1.0.0-mvp",
                "config": {
                    "postgres": {k: v for k, v in self.config["postgres"].items() if k != "password"},
                    "minio": {k: v for k, v in self.config["minio"].items() if k != "secret_key"},
                    "qdrant": self.config["qdrant"]
                },
                "environment": {
                    "python_version": sys.version,
                    "platform": sys.platform,
                    "hostname": os.uname().nodename if hasattr(os, 'uname') else 'unknown'
                }
            }
            
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            file_hash = self._calculate_file_hash(metadata_file)
            file_size = os.path.getsize(metadata_file)
            
            return {
                "status": "success",
                "file": str(metadata_file),
                "size": file_size,
                "hash": file_hash
            }
            
        except Exception as e:
            logger.error(f"System metadata backup failed: {e}")
            return {
                "status": "failed",
                "error": str(e)
            }
    
    def _create_backup_archive(self, backup_id: str) -> dict:
        """Create consolidated backup archive"""
        try:
            archive_file = self.backup_root / f"full_backup_{backup_id}.tar.gz"
            
            with tarfile.open(archive_file, "w:gz", compresslevel=self.compression_level) as tar:
                for component in ["postgres", "minio", "qdrant", "system"]:
                    component_dir = self.backup_root / component
                    if component_dir.exists():
                        tar.add(component_dir, arcname=component)
            
            file_hash = self._calculate_file_hash(archive_file)
            file_size = os.path.getsize(archive_file)
            
            # Encrypt if enabled
            if self.encrypt_backups and self.encryption_key:
                encrypted_file = self._encrypt_file(archive_file)
                archive_file.unlink()  # Remove unencrypted version
                
                return {
                    "status": "success",
                    "file": str(encrypted_file),
                    "size": os.path.getsize(encrypted_file),
                    "hash": self._calculate_file_hash(encrypted_file),
                    "encrypted": True
                }
            
            return {
                "status": "success",
                "file": str(archive_file),
                "size": file_size,
                "hash": file_hash,
                "encrypted": False
            }
            
        except Exception as e:
            logger.error(f"Archive creation failed: {e}")
            return {
                "status": "failed",
                "error": str(e)
            }
    
    def cleanup_old_backups(self):
        """Remove backups older than retention period"""
        try:
            cutoff_time = datetime.now().timestamp() - (self.retention_days * 24 * 3600)
            cleaned_files = []
            
            for backup_file in self.backup_root.rglob("*"):
                if backup_file.is_file() and backup_file.stat().st_mtime < cutoff_time:
                    try:
                        backup_file.unlink()
                        cleaned_files.append(str(backup_file))
                        logger.info(f"Cleaned up old backup: {backup_file}")
                    except Exception as e:
                        logger.error(f"Failed to clean up {backup_file}: {e}")
            
            return {
                "status": "success",
                "cleaned_files": cleaned_files,
                "count": len(cleaned_files)
            }
            
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return {
                "status": "failed",
                "error": str(e)
            }
    
    def _calculate_file_hash(self, file_path) -> str:
        """Calculate SHA-256 hash of file"""
        hash_sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()
    
    def _get_directory_size(self, directory) -> int:
        """Calculate total size of directory"""
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(directory):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                total_size += os.path.getsize(filepath)
        return total_size
    
    def _encrypt_file(self, file_path) -> Path:
        """Encrypt file using AES encryption"""
        try:
            from cryptography.fernet import Fernet
            
            # Use provided key or generate from password
            if len(self.encryption_key) == 44:  # Base64 encoded key
                key = self.encryption_key.encode()
            else:
                # Derive key from password
                import base64
                from cryptography.hazmat.primitives import hashes
                from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
                
                salt = b'eaa_backup_salt_2024'  # Use consistent salt
                kdf = PBKDF2HMAC(
                    algorithm=hashes.SHA256(),
                    length=32,
                    salt=salt,
                    iterations=100000,
                )
                key = base64.urlsafe_b64encode(kdf.derive(self.encryption_key.encode()))
            
            cipher = Fernet(key)
            
            encrypted_file = file_path.with_suffix(file_path.suffix + '.enc')
            
            with open(file_path, 'rb') as infile:
                with open(encrypted_file, 'wb') as outfile:
                    outfile.write(cipher.encrypt(infile.read()))
            
            return encrypted_file
            
        except ImportError:
            logger.warning("Cryptography library not available, skipping encryption")
            return file_path
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            return file_path

def main():
    """Main backup script entry point"""
    parser = argparse.ArgumentParser(description="EAA Platform Backup System")
    parser.add_argument("--config", help="Configuration file path")
    parser.add_argument("--cleanup", action="store_true", help="Clean up old backups")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be backed up")
    parser.add_argument("--component", choices=["postgres", "minio", "qdrant", "system"], 
                       help="Backup specific component only")
    
    args = parser.parse_args()
    
    try:
        backup_manager = BackupManager(args.config)
        
        if args.cleanup:
            logger.info("Starting backup cleanup...")
            result = backup_manager.cleanup_old_backups()
            logger.info(f"Cleanup result: {result}")
            return
        
        if args.dry_run:
            logger.info("DRY RUN - Would perform full backup")
            logger.info(f"Backup root: {backup_manager.backup_root}")
            logger.info(f"Retention days: {backup_manager.retention_days}")
            return
        
        # Perform backup
        result = backup_manager.create_full_backup()
        
        if result["status"] == "completed":
            logger.info("Backup completed successfully")
            print(json.dumps(result, indent=2))
        else:
            logger.error("Backup failed")
            print(json.dumps(result, indent=2))
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Backup script failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
