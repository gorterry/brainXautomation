"""
MinIO service for object storage operations
"""
import os
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from minio import Minio
from minio.error import S3Error
import io

logger = logging.getLogger(__name__)

class MinIOService:
    """
    MinIO client service for object storage operations
    """
    
    def __init__(self):
        self.endpoint = os.getenv("MINIO_ENDPOINT", "localhost:9000")
        self.access_key = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
        self.secret_key = os.getenv("MINIO_SECRET_KEY", "minioadmin123")
        self.secure = os.getenv("MINIO_SECURE", "false").lower() == "true"
        
        try:
            self.client = Minio(
                endpoint=self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=self.secure
            )
            logger.info(f"✅ MinIO client initialized: {self.endpoint}")
        except Exception as e:
            logger.error(f"❌ Failed to initialize MinIO client: {e}")
            self.client = None
    
    async def ensure_bucket_exists(self, bucket_name: str) -> bool:
        """Ensure bucket exists, create if it doesn't"""
        if not self.client:
            return False
            
        try:
            if not self.client.bucket_exists(bucket_name):
                self.client.make_bucket(bucket_name)
                logger.info(f"Created MinIO bucket: {bucket_name}")
            return True
        except S3Error as e:
            logger.error(f"Error with bucket {bucket_name}: {e}")
            return False
    
    async def upload_json(self, bucket: str, key: str, data: Dict[str, Any]) -> bool:
        """Upload JSON data to MinIO"""
        if not self.client:
            return False
            
        try:
            await self.ensure_bucket_exists(bucket)
            
            json_data = json.dumps(data, indent=2, default=str)
            json_bytes = json_data.encode('utf-8')
            
            self.client.put_object(
                bucket_name=bucket,
                object_name=key,
                data=io.BytesIO(json_bytes),
                length=len(json_bytes),
                content_type="application/json"
            )
            
            logger.debug(f"Uploaded JSON to MinIO: {bucket}/{key}")
            return True
            
        except S3Error as e:
            logger.error(f"Error uploading JSON to MinIO: {e}")
            return False
    
    async def download_json(self, bucket: str, key: str) -> Optional[Dict[str, Any]]:
        """Download JSON data from MinIO"""
        if not self.client:
            return None
            
        try:
            response = self.client.get_object(bucket, key)
            data = response.read()
            response.close()
            response.release_conn()
            
            return json.loads(data.decode('utf-8'))
            
        except S3Error as e:
            logger.error(f"Error downloading JSON from MinIO: {e}")
            return None
    
    async def object_exists(self, bucket: str, key: str) -> bool:
        """Check if object exists in MinIO"""
        if not self.client:
            return False
            
        try:
            self.client.stat_object(bucket, key)
            return True
        except S3Error:
            return False
    
    async def list_objects(self, bucket: str, prefix: str = "") -> List[str]:
        """List objects in MinIO bucket with optional prefix"""
        if not self.client:
            return []
            
        try:
            objects = self.client.list_objects(bucket, prefix=prefix)
            return [obj.object_name for obj in objects]
        except S3Error as e:
            logger.error(f"Error listing objects: {e}")
            return []
    
    async def delete_object(self, bucket: str, key: str) -> bool:
        """Delete object from MinIO"""
        if not self.client:
            return False
            
        try:
            self.client.remove_object(bucket, key)
            logger.debug(f"Deleted object from MinIO: {bucket}/{key}")
            return True
        except S3Error as e:
            logger.error(f"Error deleting object: {e}")
            return False
    
    async def create_backup_snapshot(self, backup_id: str, data: Dict[str, Any]) -> bool:
        """Create a backup snapshot in MinIO"""
        bucket = "system-backups"
        key = f"snapshots/{datetime.now().strftime('%Y/%m/%d')}/{backup_id}.json"
        
        backup_data = {
            "backup_id": backup_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": data,
            "metadata": {
                "version": "1.0",
                "type": "system_backup"
            }
        }
        
        return await self.upload_json(bucket, key, backup_data)
    
    def get_client_info(self) -> Dict[str, Any]:
        """Get MinIO client information"""
        return {
            "endpoint": self.endpoint,
            "secure": self.secure,
            "connected": self.client is not None,
            "access_key": self.access_key[:4] + "****" if self.access_key else None
        }
