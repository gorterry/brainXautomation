"""
Security middleware for FastAPI application
"""
import time
import logging
from typing import Callable
from fastapi import Request, Response
from fastapi.middleware.base import BaseHTTPMiddleware
from starlette.middleware.base import RequestResponseEndpoint
import hashlib
import secrets

logger = logging.getLogger(__name__)

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to all responses
    """
    
    def __init__(self, app, config: dict = None):
        super().__init__(app)
        self.config = config or {}
        
        # Default security headers
        self.default_headers = {
            # Prevent XSS attacks
            "X-XSS-Protection": "1; mode=block",
            
            # Prevent MIME type sniffing
            "X-Content-Type-Options": "nosniff",
            
            # Prevent clickjacking
            "X-Frame-Options": "DENY",
            
            # Strict Transport Security (HTTPS only)
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains; preload",
            
            # Content Security Policy
            "Content-Security-Policy": (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self' https:; "
                "connect-src 'self' https:; "
                "frame-ancestors 'none'; "
                "base-uri 'self'; "
                "form-action 'self'"
            ),
            
            # Referrer Policy
            "Referrer-Policy": "strict-origin-when-cross-origin",
            
            # Permissions Policy
            "Permissions-Policy": (
                "camera=(), "
                "microphone=(), "
                "geolocation=(), "
                "payment=(), "
                "usb=(), "
                "magnetometer=(), "
                "accelerometer=(), "
                "gyroscope=()"
            ),
            
            # Server identification
            "Server": "EAA-Platform/1.0",
            
            # API version
            "X-API-Version": "1.0.0-mvp",
            
            # Rate limiting info (will be set dynamically)
            "X-RateLimit-Limit": "1000",
            "X-RateLimit-Remaining": "999",
            "X-RateLimit-Reset": str(int(time.time()) + 3600),
        }
        
        # Override with custom config
        self.headers = {**self.default_headers, **self.config.get("headers", {})}
        
        # Security settings
        self.enable_hsts = self.config.get("enable_hsts", True)
        self.enable_csp = self.config.get("enable_csp", True)
        self.enable_rate_limit_headers = self.config.get("enable_rate_limit_headers", True)
        self.hide_server_info = self.config.get("hide_server_info", False)
        
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Process request and add security headers to response"""
        start_time = time.time()
        
        # Generate request ID for tracking
        request_id = self._generate_request_id()
        
        # Add request ID to request state
        request.state.request_id = request_id
        
        # Log request
        self._log_request(request, request_id)
        
        try:
            # Process request
            response = await call_next(request)
            
            # Add security headers
            self._add_security_headers(response, request)
            
            # Add request tracking headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Response-Time"] = f"{(time.time() - start_time) * 1000:.2f}ms"
            
            # Log response
            self._log_response(request, response, request_id, time.time() - start_time)
            
            return response
            
        except Exception as e:
            logger.error(f"Request {request_id} failed: {e}")
            raise
    
    def _add_security_headers(self, response: Response, request: Request):
        """Add security headers to response"""
        for header, value in self.headers.items():
            # Skip certain headers for API endpoints
            if request.url.path.startswith("/api/") and header in ["X-Frame-Options"]:
                continue
                
            # Conditional headers
            if header == "Strict-Transport-Security" and not self.enable_hsts:
                continue
            elif header == "Content-Security-Policy" and not self.enable_csp:
                continue
            elif header == "Server" and self.hide_server_info:
                continue
                
            response.headers[header] = value
        
        # Add CORS headers for API endpoints
        if request.url.path.startswith("/api/"):
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Request-ID"
            response.headers["Access-Control-Expose-Headers"] = "X-Request-ID, X-Response-Time"
    
    def _generate_request_id(self) -> str:
        """Generate unique request ID"""
        return f"req_{secrets.token_hex(8)}"
    
    def _log_request(self, request: Request, request_id: str):
        """Log incoming request"""
        client_ip = self._get_client_ip(request)
        user_agent = request.headers.get("user-agent", "unknown")
        
        logger.info(
            f"Request {request_id}: {request.method} {request.url.path} "
            f"from {client_ip} ({user_agent[:50]})"
        )
    
    def _log_response(self, request: Request, response: Response, request_id: str, duration: float):
        """Log response"""
        logger.info(
            f"Response {request_id}: {response.status_code} "
            f"in {duration * 1000:.2f}ms"
        )
        
        # Log security events
        if response.status_code == 401:
            logger.warning(f"Unauthorized access attempt: {request_id}")
        elif response.status_code == 403:
            logger.warning(f"Forbidden access attempt: {request_id}")
        elif response.status_code >= 500:
            logger.error(f"Server error: {request_id} - {response.status_code}")
    
    def _get_client_ip(self, request: Request) -> str:
        """Get client IP address from request"""
        # Check for forwarded headers (reverse proxy)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # Fallback to direct connection
        if hasattr(request, "client") and request.client:
            return request.client.host
        
        return "unknown"

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Simple rate limiting middleware
    """
    
    def __init__(self, app, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests = {}  # In production, use Redis
        self.window_size = 60  # 1 minute window
    
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Apply rate limiting"""
        client_ip = self._get_client_ip(request)
        current_time = time.time()
        
        # Clean old entries
        self._cleanup_old_requests(current_time)
        
        # Check rate limit
        if self._is_rate_limited(client_ip, current_time):
            logger.warning(f"Rate limit exceeded for {client_ip}")
            return Response(
                content='{"detail":"Rate limit exceeded"}',
                status_code=429,
                media_type="application/json",
                headers={
                    "X-RateLimit-Limit": str(self.requests_per_minute),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(current_time) + 60),
                    "Retry-After": "60"
                }
            )
        
        # Record request
        self._record_request(client_ip, current_time)
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        remaining = max(0, self.requests_per_minute - len(self.requests.get(client_ip, [])))
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(current_time) + 60)
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """Get client IP address"""
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        if hasattr(request, "client") and request.client:
            return request.client.host
        
        return "unknown"
    
    def _is_rate_limited(self, client_ip: str, current_time: float) -> bool:
        """Check if client is rate limited"""
        if client_ip not in self.requests:
            return False
        
        recent_requests = [
            req_time for req_time in self.requests[client_ip]
            if current_time - req_time < self.window_size
        ]
        
        return len(recent_requests) >= self.requests_per_minute
    
    def _record_request(self, client_ip: str, current_time: float):
        """Record a request for rate limiting"""
        if client_ip not in self.requests:
            self.requests[client_ip] = []
        
        self.requests[client_ip].append(current_time)
    
    def _cleanup_old_requests(self, current_time: float):
        """Clean up old request records"""
        for client_ip in list(self.requests.keys()):
            self.requests[client_ip] = [
                req_time for req_time in self.requests[client_ip]
                if current_time - req_time < self.window_size
            ]
            
            # Remove empty entries
            if not self.requests[client_ip]:
                del self.requests[client_ip]

class AuditLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for audit logging of API requests
    """
    
    def __init__(self, app, enable_audit: bool = True):
        super().__init__(app)
        self.enable_audit = enable_audit
        
        # Sensitive endpoints that should always be audited
        self.always_audit = {
            "/api/tasks/",
            "/api/sources/",
            "/v1/replay/",
            "/api/llm/",
        }
        
        # Skip audit for these endpoints
        self.skip_audit = {
            "/healthz",
            "/metrics",
            "/docs",
            "/openapi.json"
        }
    
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Log API requests for audit purposes"""
        if not self.enable_audit:
            return await call_next(request)
        
        # Skip certain endpoints
        if any(request.url.path.startswith(skip) for skip in self.skip_audit):
            return await call_next(request)
        
        start_time = time.time()
        request_id = getattr(request.state, "request_id", "unknown")
        
        # Log request
        should_audit = (
            any(request.url.path.startswith(audit) for audit in self.always_audit) or
            request.method in ["POST", "PUT", "DELETE"]
        )
        
        if should_audit:
            await self._log_audit_event(request, "REQUEST_START", request_id)
        
        try:
            response = await call_next(request)
            
            # Log response for audited endpoints
            if should_audit:
                await self._log_audit_event(
                    request, 
                    "REQUEST_COMPLETE", 
                    request_id,
                    {
                        "status_code": response.status_code,
                        "duration_ms": (time.time() - start_time) * 1000
                    }
                )
            
            return response
            
        except Exception as e:
            # Log errors
            if should_audit:
                await self._log_audit_event(
                    request,
                    "REQUEST_ERROR",
                    request_id,
                    {
                        "error": str(e),
                        "duration_ms": (time.time() - start_time) * 1000
                    }
                )
            raise
    
    async def _log_audit_event(
        self, 
        request: Request, 
        event_type: str, 
        request_id: str,
        additional_data: dict = None
    ):
        """Log audit event"""
        try:
            audit_data = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "request_id": request_id,
                "event_type": event_type,
                "method": request.method,
                "path": request.url.path,
                "client_ip": self._get_client_ip(request),
                "user_agent": request.headers.get("user-agent", ""),
                "additional_data": additional_data or {}
            }
            
            # In production, this would write to audit log database
            logger.info(f"AUDIT: {json.dumps(audit_data)}")
            
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
    
    def _get_client_ip(self, request: Request) -> str:
        """Get client IP address"""
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        if hasattr(request, "client") and request.client:
            return request.client.host
        
        return "unknown"
