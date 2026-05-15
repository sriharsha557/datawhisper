"""
Security middleware for automatic session management and access control.

This module provides middleware components that automatically handle
session management, access control, and security logging for all requests.
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Callable, Dict, Any, Optional, Set
from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from .security import (
    SessionManager, CredentialManager, DataPersistenceController,
    SecurityError, AccessControlError
)

# Shared security manager instances (singleton pattern)
_shared_session_manager = None
_shared_credential_manager = None
_shared_persistence_controller = None

def get_session_manager() -> SessionManager:
    """Get the shared session manager instance."""
    global _shared_session_manager
    if _shared_session_manager is None:
        _shared_session_manager = SessionManager()
        logger.info("Created new shared session manager instance")
    else:
        logger.info("Using existing shared session manager instance")
    return _shared_session_manager

def get_credential_manager() -> CredentialManager:
    """Get the shared credential manager instance."""
    global _shared_credential_manager
    if _shared_credential_manager is None:
        _shared_credential_manager = CredentialManager()
    return _shared_credential_manager

def get_persistence_controller() -> DataPersistenceController:
    """Get the shared persistence controller instance."""
    global _shared_persistence_controller
    if _shared_persistence_controller is None:
        _shared_persistence_controller = DataPersistenceController()
    return _shared_persistence_controller

# Configure logging
logger = logging.getLogger(__name__)


class SecurityMiddleware(BaseHTTPMiddleware):
    """
    Middleware for handling security concerns across all requests.
    
    Provides automatic session management, access control validation,
    and security logging for all API endpoints.
    """
    
    def __init__(
        self,
        app: ASGIApp,
        session_timeout: timedelta = timedelta(hours=8),
        rate_limit_requests: int = 100,
        rate_limit_window: timedelta = timedelta(minutes=1),
        protected_paths: Optional[Set[str]] = None
    ):
        """
        Initialize the security middleware.
        
        Args:
            app: ASGI application
            session_timeout: Maximum session duration
            rate_limit_requests: Maximum requests per window
            rate_limit_window: Rate limiting time window
            protected_paths: Set of paths that require authentication
        """
        super().__init__(app)
        
        # Use shared security components
        self.session_manager = get_session_manager()
        self.credential_manager = get_credential_manager()
        self.persistence_controller = get_persistence_controller()
        
        # Rate limiting configuration
        self.rate_limit_requests = rate_limit_requests
        self.rate_limit_window = rate_limit_window
        self.request_counts: Dict[str, list] = {}
        
        # Protected paths (require valid session)
        self.protected_paths = protected_paths or {
            "/api/v1/data-sources",
            "/api/v1/profiling",
            "/api/v1/modeling",
            "/api/v1/kpis",
            "/api/v1/visualizations"
        }
        
        # Paths that don't require session validation
        self.public_paths = {
            "/docs",
            "/redoc",
            "/openapi.json",
            "/health",
            "/api/v1/security/sessions"  # Session creation endpoint
        }
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request through security middleware.
        
        Args:
            request: Incoming HTTP request
            call_next: Next middleware or endpoint handler
            
        Returns:
            HTTP response
        """
        start_time = time.time()
        
        try:
            # Skip security checks for public paths
            if self._is_public_path(request.url.path):
                response = await call_next(request)
                return self._add_security_headers(response)
            
            # Rate limiting check
            client_ip = self._get_client_ip(request)
            if not self._check_rate_limit(client_ip):
                logger.warning(f"Rate limit exceeded for IP: {client_ip}")
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Rate limit exceeded"}
                )
            
            # Session validation
            session_id = self._extract_session_id(request)
            if not session_id and self._requires_session(request.url.path):
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={"detail": "Valid session required"}
                )
            
            if session_id:
                if not self.session_manager.is_session_valid(session_id):
                    return JSONResponse(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        content={"detail": "Session expired or invalid"}
                    )
                
                # Update session activity
                self.session_manager.update_session_activity(session_id)
                
                # Add session ID to request state
                request.state.session_id = session_id
            
            # Process the request
            response = await call_next(request)
            
            # Log successful request
            self._log_request(request, response, start_time, success=True)
            
            # Add security headers
            return self._add_security_headers(response)
            
        except SecurityError as e:
            logger.warning(f"Security error: {str(e)}")
            self._log_request(request, None, start_time, success=False, error=str(e))
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": str(e)}
            )
        except Exception as e:
            logger.error(f"Unexpected error in security middleware: {str(e)}")
            self._log_request(request, None, start_time, success=False, error=str(e))
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Internal server error"}
            )
    
    def _is_public_path(self, path: str) -> bool:
        """
        Check if a path is public (doesn't require authentication).
        
        Args:
            path: Request path
            
        Returns:
            True if path is public, False otherwise
        """
        return any(path.startswith(public_path) for public_path in self.public_paths)
    
    def _requires_session(self, path: str) -> bool:
        """
        Check if a path requires a valid session.
        
        Args:
            path: Request path
            
        Returns:
            True if session is required, False otherwise
        """
        return any(path.startswith(protected_path) for protected_path in self.protected_paths)
    
    def _get_client_ip(self, request: Request) -> str:
        """
        Extract client IP address from request.
        
        Args:
            request: HTTP request
            
        Returns:
            Client IP address
        """
        # Check for forwarded headers first
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fall back to direct client IP
        return request.client.host if request.client else "unknown"
    
    def _check_rate_limit(self, client_ip: str) -> bool:
        """
        Check if client IP is within rate limits.
        
        Args:
            client_ip: Client IP address
            
        Returns:
            True if within limits, False if rate limited
        """
        current_time = datetime.utcnow()
        cutoff_time = current_time - self.rate_limit_window
        
        # Initialize or clean up request history for this IP
        if client_ip not in self.request_counts:
            self.request_counts[client_ip] = []
        
        # Remove old requests outside the window
        self.request_counts[client_ip] = [
            req_time for req_time in self.request_counts[client_ip]
            if req_time > cutoff_time
        ]
        
        # Check if within rate limit
        if len(self.request_counts[client_ip]) >= self.rate_limit_requests:
            return False
        
        # Add current request
        self.request_counts[client_ip].append(current_time)
        return True
    
    def _extract_session_id(self, request: Request) -> Optional[str]:
        """
        Extract session ID from request headers.
        
        Args:
            request: HTTP request
            
        Returns:
            Session ID if found, None otherwise
        """
        # Try Authorization header (Bearer token)
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            return auth_header[7:]  # Remove "Bearer " prefix
        
        # Try custom session header
        session_header = request.headers.get("X-Session-ID")
        if session_header:
            return session_header
        
        return None
    
    def _add_security_headers(self, response: Response) -> Response:
        """
        Add security headers to response.
        
        Args:
            response: HTTP response
            
        Returns:
            Response with security headers added
        """
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Add CORS headers for development
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Session-ID"
        
        return response
    
    def _log_request(self, request: Request, response: Optional[Response], 
                    start_time: float, success: bool, error: Optional[str] = None) -> None:
        """
        Log request details for audit purposes.
        
        Args:
            request: HTTP request
            response: HTTP response (if available)
            start_time: Request start time
            success: Whether request was successful
            error: Error message if request failed
        """
        duration = time.time() - start_time
        client_ip = self._get_client_ip(request)
        session_id = getattr(request.state, 'session_id', None)
        
        log_details = {
            'method': request.method,
            'path': request.url.path,
            'client_ip': client_ip,
            'user_agent': request.headers.get("User-Agent", "unknown"),
            'duration_ms': round(duration * 1000, 2),
            'success': success
        }
        
        if response:
            log_details['status_code'] = response.status_code
        
        if error:
            log_details['error'] = error
        
        # Log to persistence controller if session is available
        if session_id:
            try:
                self.persistence_controller.log_data_operation(
                    operation_type='api_request',
                    data_description=f"{request.method} {request.url.path}",
                    operator_id=session_id,
                    details=log_details
                )
            except Exception as e:
                logger.error(f"Failed to log request to persistence controller: {str(e)}")
        
        # Also log to standard logger
        if success:
            logger.info(f"Request completed: {request.method} {request.url.path} - {duration:.3f}s")
        else:
            logger.warning(f"Request failed: {request.method} {request.url.path} - {error}")


class SessionCleanupMiddleware(BaseHTTPMiddleware):
    """
    Middleware for automatic cleanup of expired sessions and resources.
    
    Periodically cleans up expired sessions, credentials, and temporary data
    to prevent memory leaks and maintain security.
    """
    
    def __init__(
        self,
        app: ASGIApp,
        cleanup_interval: timedelta = timedelta(hours=1),
        max_session_age: timedelta = timedelta(days=1),
        max_credential_age: timedelta = timedelta(days=7)
    ):
        """
        Initialize the session cleanup middleware.
        
        Args:
            app: ASGI application
            cleanup_interval: How often to run cleanup
            max_session_age: Maximum age for sessions
            max_credential_age: Maximum age for credentials
        """
        super().__init__(app)
        
        self.cleanup_interval = cleanup_interval
        self.max_session_age = max_session_age
        self.max_credential_age = max_credential_age
        self.last_cleanup = datetime.utcnow()
        
        # Initialize security components
        self.session_manager = get_session_manager()
        self.credential_manager = get_credential_manager()
        self.persistence_controller = get_persistence_controller()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and perform cleanup if needed.
        
        Args:
            request: Incoming HTTP request
            call_next: Next middleware or endpoint handler
            
        Returns:
            HTTP response
        """
        # Check if cleanup is needed
        current_time = datetime.utcnow()
        if current_time - self.last_cleanup > self.cleanup_interval:
            await self._perform_cleanup()
            self.last_cleanup = current_time
        
        # Process the request normally
        return await call_next(request)
    
    async def _perform_cleanup(self) -> None:
        """
        Perform cleanup of expired resources.
        """
        try:
            logger.info("Starting automatic resource cleanup")
            
            # Clean up expired sessions
            expired_sessions = self.session_manager.cleanup_expired_sessions(
                self.credential_manager
            )
            
            # Clean up expired credentials
            expired_credentials = self.credential_manager.cleanup_expired_credentials(
                self.max_credential_age
            )
            
            # Clean up old persistence requests
            old_requests = self.persistence_controller.cleanup_old_requests()
            
            logger.info(
                f"Cleanup completed: {expired_sessions} sessions, "
                f"{expired_credentials} credentials, {old_requests} requests"
            )
            
        except Exception as e:
            logger.error(f"Error during automatic cleanup: {str(e)}")


class DataPersistenceMiddleware(BaseHTTPMiddleware):
    """
    Middleware for controlling data persistence operations.
    
    Intercepts requests that might persist data and ensures proper
    authorization before allowing the operation to proceed.
    """
    
    def __init__(
        self,
        app: ASGIApp,
        persistence_paths: Optional[Set[str]] = None
    ):
        """
        Initialize the data persistence middleware.
        
        Args:
            app: ASGI application
            persistence_paths: Set of paths that involve data persistence
        """
        super().__init__(app)
        
        # Paths that involve data persistence (excluding file uploads for now)
        self.persistence_paths = persistence_paths or {
            "/api/v1/modeling/save",
            "/api/v1/kpis/save"
        }
        
        self.persistence_controller = get_persistence_controller()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and check persistence permissions.
        
        Args:
            request: Incoming HTTP request
            call_next: Next middleware or endpoint handler
            
        Returns:
            HTTP response
        """
        # Check if this is a persistence operation
        if not self._is_persistence_operation(request):
            return await call_next(request)
        
        # Check for persistence permission header
        persistence_request_id = request.headers.get("X-Persistence-Request-ID")
        if not persistence_request_id:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "detail": "Data persistence operation requires permission. "
                             "Request permission first using /api/v1/security/persistence/request"
                }
            )
        
        # Validate persistence permission
        if not self.persistence_controller.is_persistence_allowed(persistence_request_id):
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={
                    "detail": "Data persistence not authorized for this request"
                }
            )
        
        # Log the persistence operation
        session_id = getattr(request.state, 'session_id', 'unknown')
        self.persistence_controller.log_data_operation(
            operation_type='persist',
            data_description=f"Data persistence via {request.url.path}",
            operator_id=session_id,
            details={
                'persistence_request_id': persistence_request_id,
                'method': request.method,
                'path': request.url.path
            }
        )
        
        # Process the request
        return await call_next(request)
    
    def _is_persistence_operation(self, request: Request) -> bool:
        """
        Check if request involves data persistence.
        
        Args:
            request: HTTP request
            
        Returns:
            True if operation involves persistence, False otherwise
        """
        # Check if path matches persistence paths
        path_matches = any(
            request.url.path.startswith(persistence_path)
            for persistence_path in self.persistence_paths
        )
        
        # Also check for specific methods that typically involve persistence
        method_matches = request.method in ["POST", "PUT", "PATCH"]
        
        return path_matches and method_matches