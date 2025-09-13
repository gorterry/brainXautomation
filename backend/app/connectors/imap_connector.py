"""
IMAP email connector with retry/dedup and PII redaction
"""
import imaplib
import email
import ssl
import time
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timezone
from email.header import decode_header
from email.utils import parsedate_to_datetime
import re

from .base_connector import BaseConnector, ConnectorStatus, RetryableError, NonRetryableError

logger = logging.getLogger(__name__)

class IMAPConnector(BaseConnector):
    """
    IMAP email connector with enterprise features
    """
    
    def __init__(self, source_config: Dict[str, Any], retry_config=None):
        super().__init__(source_config, retry_config)
        self.imap_client = None
        self.selected_folder = None
        
        # IMAP-specific configuration
        self.server = source_config.get("server")
        self.port = source_config.get("port", 993)
        self.username = source_config.get("username")
        self.password = source_config.get("password")
        self.use_ssl = source_config.get("use_ssl", True)
        self.folder = source_config.get("folder", "INBOX")
        self.search_criteria = source_config.get("search_criteria", "ALL")
        self.max_messages = source_config.get("max_messages", 100)
        self.mark_as_read = source_config.get("mark_as_read", False)
        
        # Content processing options
        self.extract_attachments = source_config.get("extract_attachments", False)
        self.max_content_length = source_config.get("max_content_length", 1000000)  # 1MB
        self.include_headers = source_config.get("include_headers", True)
        
    def validate_config(self) -> Tuple[bool, Optional[str]]:
        """Validate IMAP connector configuration"""
        required_fields = ["server", "username", "password"]
        
        for field in required_fields:
            if not self.source_config.get(field):
                return False, f"Missing required field: {field}"
        
        if not isinstance(self.port, int) or not (1 <= self.port <= 65535):
            return False, "Invalid port number"
        
        return True, None
    
    async def connect(self) -> bool:
        """Connect to IMAP server with retry logic"""
        try:
            self.status = ConnectorStatus.CONNECTING
            
            # Create IMAP client
            if self.use_ssl:
                self.imap_client = imaplib.IMAP4_SSL(self.server, self.port)
            else:
                self.imap_client = imaplib.IMAP4(self.server, self.port)
            
            # Login
            self.imap_client.login(self.username, self.password)
            
            # Select folder
            status, messages = self.imap_client.select(self.folder)
            if status != 'OK':
                raise RetryableError(f"Failed to select folder {self.folder}: {messages}")
            
            self.selected_folder = self.folder
            self.status = ConnectorStatus.CONNECTED
            
            logger.info(f"Connected to IMAP server {self.server}:{self.port}, folder: {self.folder}")
            return True
            
        except imaplib.IMAP4.error as e:
            error_msg = str(e).lower()
            if any(keyword in error_msg for keyword in ['authentication', 'login', 'password']):
                raise NonRetryableError(f"Authentication failed: {e}")
            else:
                raise RetryableError(f"IMAP error: {e}")
        
        except Exception as e:
            self.status = ConnectorStatus.ERROR
            raise RetryableError(f"Connection failed: {e}")
    
    async def disconnect(self) -> None:
        """Disconnect from IMAP server"""
        try:
            if self.imap_client:
                try:
                    self.imap_client.close()
                    self.imap_client.logout()
                except:
                    pass  # Ignore errors during cleanup
                finally:
                    self.imap_client = None
                    self.selected_folder = None
                    self.status = ConnectorStatus.DISCONNECTED
            
            logger.info("Disconnected from IMAP server")
            
        except Exception as e:
            logger.warning(f"Error during IMAP disconnect: {e}")
    
    async def fetch_data(self, **kwargs) -> List[Dict[str, Any]]:
        """
        Fetch emails from IMAP server with deduplication
        
        Returns:
            List of email documents
        """
        if not self.imap_client or self.status != ConnectorStatus.CONNECTED:
            raise ConnectorError("Not connected to IMAP server")
        
        self.status = ConnectorStatus.PROCESSING
        start_time = time.time()
        emails = []
        
        try:
            # Search for messages
            search_criteria = kwargs.get("search_criteria", self.search_criteria)
            max_messages = kwargs.get("max_messages", self.max_messages)
            
            logger.info(f"Searching for emails with criteria: {search_criteria}")
            
            status, message_numbers = self.imap_client.search(None, search_criteria)
            if status != 'OK':
                raise RetryableError(f"Search failed: {message_numbers}")
            
            message_ids = message_numbers[0].split()
            total_messages = len(message_ids)
            
            if total_messages == 0:
                logger.info("No messages found")
                return emails
            
            # Limit number of messages
            if max_messages > 0:
                message_ids = message_ids[-max_messages:]  # Get most recent
            
            logger.info(f"Processing {len(message_ids)} messages (total found: {total_messages})")
            
            # Process each message
            for i, msg_id in enumerate(message_ids):
                try:
                    email_doc = await self._process_message(msg_id.decode())
                    if email_doc:
                        emails.append(email_doc)
                        self.metrics.total_processed += 1
                    
                    if i % 10 == 0:  # Log progress every 10 messages
                        logger.info(f"Processed {i + 1}/{len(message_ids)} messages")
                        
                except Exception as e:
                    logger.error(f"Error processing message {msg_id}: {e}")
                    self.metrics.total_errors += 1
                    continue
            
            processing_time = time.time() - start_time
            self.metrics.processing_time += processing_time
            self.metrics.last_processed = datetime.now(timezone.utc).isoformat()
            
            logger.info(
                f"Completed email fetch: {len(emails)} new emails, "
                f"{self.metrics.total_duplicates} duplicates, "
                f"processing time: {processing_time:.1f}s"
            )
            
            return emails
            
        except Exception as e:
            self.status = ConnectorStatus.ERROR
            raise
        finally:
            self.status = ConnectorStatus.CONNECTED
    
    async def _process_message(self, message_id: str) -> Optional[Dict[str, Any]]:
        """
        Process a single email message
        
        Args:
            message_id: IMAP message ID
            
        Returns:
            Email document dictionary or None if duplicate/error
        """
        try:
            # Fetch message
            status, msg_data = self.imap_client.fetch(message_id, '(RFC822)')
            if status != 'OK':
                raise RetryableError(f"Failed to fetch message {message_id}")
            
            # Parse email
            raw_email = msg_data[0][1]
            email_message = email.message_from_bytes(raw_email)
            
            # Extract metadata
            metadata = self._extract_metadata(email_message)
            
            # Extract content
            content_parts = self._extract_content(email_message)
            full_content = content_parts.get('text', '') + '\n' + content_parts.get('html', '')
            
            # Generate content hash for deduplication
            content_hash = self.generate_content_hash(full_content, metadata)
            
            # Check for duplicates
            if self.is_duplicate(content_hash):
                return None
            
            # Create email document
            email_doc = {
                "external_id": message_id,
                "title": metadata.get("subject", "No Subject"),
                "filename": f"email_{message_id}.eml",
                "mime_type": "message/rfc822",
                "content": self._clean_content(full_content),
                "content_hash": content_hash,
                "file_size": len(raw_email),
                
                # Email-specific fields
                "email_from": metadata.get("from"),
                "email_to": metadata.get("to", []),
                "email_cc": metadata.get("cc", []),
                "email_subject": metadata.get("subject"),
                "email_message_id": metadata.get("message_id"),
                
                # Timestamps
                "created_date": metadata.get("date"),
                "modified_date": metadata.get("date"),
                
                # Content parts
                "metadata": {
                    "content_parts": content_parts,
                    "headers": metadata.get("headers", {}) if self.include_headers else {},
                    "attachments": content_parts.get("attachments", []),
                    "imap_folder": self.selected_folder,
                    "imap_uid": message_id
                },
                
                # Classification
                "document_type": "email",
                "source_path": f"{self.server}/{self.selected_folder}/{message_id}",
                
                # Processing flags
                "contains_pii": "unknown",  # Will be determined by PII detection
                "is_processed": False
            }
            
            # Mark as read if configured
            if self.mark_as_read:
                self.imap_client.store(message_id, '+FLAGS', '\\Seen')
            
            return email_doc
            
        except Exception as e:
            logger.error(f"Error processing message {message_id}: {e}")
            raise
    
    def _extract_metadata(self, email_message) -> Dict[str, Any]:
        """Extract metadata from email message"""
        metadata = {}
        
        # Subject
        subject = email_message.get("Subject", "")
        if subject:
            decoded_subject = self._decode_header(subject)
            metadata["subject"] = decoded_subject
        
        # From
        from_header = email_message.get("From", "")
        if from_header:
            metadata["from"] = self._decode_header(from_header)
        
        # To
        to_header = email_message.get("To", "")
        if to_header:
            metadata["to"] = [addr.strip() for addr in self._decode_header(to_header).split(",")]
        
        # CC
        cc_header = email_message.get("Cc", "")
        if cc_header:
            metadata["cc"] = [addr.strip() for addr in self._decode_header(cc_header).split(",")]
        
        # Date
        date_header = email_message.get("Date", "")
        if date_header:
            try:
                date_obj = parsedate_to_datetime(date_header)
                metadata["date"] = date_obj.isoformat()
            except:
                metadata["date"] = date_header
        
        # Message ID
        msg_id = email_message.get("Message-ID", "")
        if msg_id:
            metadata["message_id"] = msg_id.strip("<>")
        
        # Additional headers
        if self.include_headers:
            headers = {}
            for key, value in email_message.items():
                if key.lower() not in ['subject', 'from', 'to', 'cc', 'date', 'message-id']:
                    headers[key] = self._decode_header(value)
            metadata["headers"] = headers
        
        return metadata
    
    def _extract_content(self, email_message) -> Dict[str, Any]:
        """Extract content from email message"""
        content_parts = {
            "text": "",
            "html": "",
            "attachments": []
        }
        
        if email_message.is_multipart():
            for part in email_message.walk():
                self._process_email_part(part, content_parts)
        else:
            self._process_email_part(email_message, content_parts)
        
        return content_parts
    
    def _process_email_part(self, part, content_parts: Dict[str, Any]) -> None:
        """Process individual email part"""
        content_type = part.get_content_type()
        disposition = part.get("Content-Disposition", "")
        
        try:
            if content_type == "text/plain" and "attachment" not in disposition:
                # Plain text content
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or 'utf-8'
                    text = payload.decode(charset, errors='ignore')
                    content_parts["text"] += text + "\n"
                    
            elif content_type == "text/html" and "attachment" not in disposition:
                # HTML content
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or 'utf-8'
                    html = payload.decode(charset, errors='ignore')
                    content_parts["html"] += html + "\n"
                    
            elif "attachment" in disposition and self.extract_attachments:
                # Attachment
                filename = part.get_filename()
                if filename:
                    filename = self._decode_header(filename)
                    content_parts["attachments"].append({
                        "filename": filename,
                        "content_type": content_type,
                        "size": len(part.get_payload(decode=True) or b"")
                    })
                    
        except Exception as e:
            logger.warning(f"Error processing email part {content_type}: {e}")
    
    def _decode_header(self, header_value: str) -> str:
        """Decode email header value"""
        try:
            decoded_parts = decode_header(header_value)
            decoded_string = ""
            
            for part, encoding in decoded_parts:
                if isinstance(part, bytes):
                    if encoding:
                        decoded_string += part.decode(encoding, errors='ignore')
                    else:
                        decoded_string += part.decode('utf-8', errors='ignore')
                else:
                    decoded_string += part
            
            return decoded_string.strip()
            
        except Exception as e:
            logger.warning(f"Error decoding header: {e}")
            return str(header_value)
    
    def _clean_content(self, content: str) -> str:
        """Clean and normalize email content"""
        if not content:
            return ""
        
        # Limit content length
        if len(content) > self.max_content_length:
            content = content[:self.max_content_length] + "... [truncated]"
        
        # Remove excessive whitespace
        content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)
        content = re.sub(r'[ \t]+', ' ', content)
        
        # Remove common email artifacts
        content = re.sub(r'^>.*$', '', content, flags=re.MULTILINE)  # Remove quoted text
        content = re.sub(r'--\s*\n.*', '', content, flags=re.DOTALL)  # Remove signatures
        
        return content.strip()
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test IMAP connection"""
        try:
            await self.connect()
            
            # Get folder info
            status, folder_list = self.imap_client.list()
            folders = []
            if status == 'OK':
                for folder_info in folder_list:
                    if folder_info:
                        folders.append(folder_info.decode())
            
            # Get message count
            status, messages = self.imap_client.search(None, 'ALL')
            message_count = 0
            if status == 'OK':
                message_count = len(messages[0].split())
            
            await self.disconnect()
            
            return {
                "status": "success",
                "server": self.server,
                "port": self.port,
                "folder": self.folder,
                "message_count": message_count,
                "folders": folders[:10],  # Limit folder list
                "ssl_enabled": self.use_ssl
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "server": self.server,
                "port": self.port
            }
