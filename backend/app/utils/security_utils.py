"""
Security utility functions and helpers.

This module provides utility functions for security operations,
session management, and access control validation.
"""

import logging
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Tuple
from functools import wraps
from fastapi import HTTPException, Request, status

from ..core.security import (
    CredentialManager, SessionManager, DatabaseAccessController,
    DataPersistenceController, AccessLevel, CredentialType,
    SecurityError, CredentialError, AccessControlError
)

# Configure logging
logger = logging.getLogger(__name__)


def generate_secure_token(length: int = 32) -> str:
    """
    Generate a cryptographically secure random token.
    
    Args:
        length: Length of the token in bytes
        
    Returns:
        URL-safe base64 encoded token
    """
    return secrets.token_urlsafe(length)


def hash_sensitive_data(data: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """
    Hash sensitive data with salt for secure storage.
    
    Args:
        data: Data to hash
        salt: Optional salt (generates new one if not provided)
        
    Returns:
        Tuple of (hashed_data, salt)
    """
    if salt is None:
        salt = secrets.token_hex(16)
    
    # Create hash with salt
    hash_input = f"{data}{salt}".encode('utf-8')
    hashed = hashlib.sha256(hash_input).hexdigest()
    
    return hashed, salt


def verify_hashed_data(data: str, hashed_data: str, salt: str) -> bool:
    """
    Verify data against its hash.
    
    Args:
        data: Original data to verify
        hashed_data: Previously hashed data
        salt: Salt used for hashing
        
    Returns:
        True if data matches hash, False otherwise
    """
    computed_hash, _ = hash_sensitive_data(data, salt)
    return computed_hash == hashed_data


def validate_session_permissions(required_permissions: List[str]):
    """
    Decorator to validate session permissions for API endpoints.
    
    Args:
        required_permissions: List of required permissions
        
    Returns:
        Decorator function
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract request from arguments
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            
            if not request:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Request object not found"
                )
            
            # Check session
            session_id = getattr(request.state, 'session_id', None)
            if not session_id:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Valid session required"
                )
            
            # TODO: Implement permission checking logic
            # For now, just validate session exists
            session_manager = SessionManager()
            if not session_manager.is_session_valid(session_id):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Session expired or invalid"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


def require_read_only_access(func):
    """
    Decorator to ensure database operations are read-only.
    
    Args:
        func: Function to decorate
        
    Returns:
        Decorated function
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except AccessControlError as e:
            logger.warning(f"Read-only access violation: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation not allowed: {str(e)}"
            )
    return wrapper


def log_security_event(event_type: str, session_id: str, details: Dict[str, Any]) -> None:
    """
    Log a security event for audit purposes.
    
    Args:
        event_type: Type of security event
        session_id: Session ID associated with the event
        details: Additional event details
    """
    try:
        persistence_controller = DataPersistenceController()
        persistence_controller.log_data_operation(
            operation_type=f"security_{event_type}",
            data_description=f"Security event: {event_type}",
            operator_id=session_id,
            details=details
        )
    except Exception as e:
        logger.error(f"Failed to log security event: {str(e)}")


class SecurityContext:
    """
    Context manager for security operations within a session.
    
    Provides a convenient way to manage security state and cleanup
    resources when operations complete.
    """
    
    def __init__(self, session_id: str):
        """
        Initialize security context.
        
        Args:
            session_id: Session ID for the context
        """
        self.session_id = session_id
        self.credential_manager = CredentialManager()
        self.session_manager = SessionManager()
        self.access_controller = DatabaseAccessController()
        self.persistence_controller = DataPersistenceController()
        
        self._temp_credentials: List[str] = []
        self._temp_connections: List[str] = []
    
    def __enter__(self):
        """Enter the security context."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit the security context and cleanup resources."""
        self.cleanup()
    
    def store_temporary_credential(self, credential_id: str, credential_type: CredentialType,
                                 credentials: Dict[str, Any]) -> str:
        """
        Store a temporary credential that will be cleaned up on exit.
        
        Args:
            credential_id: Unique identifier for the credential
            credential_type: Type of credential
            credentials: Credential data
            
        Returns:
            Stored credential ID
        """
        stored_id = self.credential_manager.store_credential(
            credential_id=credential_id,
            credential_type=credential_type,
            credentials=credentials,
            access_level=AccessLevel.READ_ONLY
        )
        
        self._temp_credentials.append(stored_id)
        return stored_id
    
    def register_temporary_connection(self, connection_id: str) -> None:
        """
        Register a connection for cleanup on exit.
        
        Args:
            connection_id: ID of the connection to track
        """
        self._temp_connections.append(connection_id)
    
    def cleanup(self) -> None:
        """Clean up temporary resources."""
        # Clean up temporary credentials
        for cred_id in self._temp_credentials:
            try:
                self.credential_manager.delete_credential(cred_id)
            except Exception as e:
                logger.error(f"Failed to cleanup credential {cred_id}: {str(e)}")
        
        # Unregister temporary connections
        for conn_id in self._temp_connections:
            try:
                self.access_controller.unregister_connection(conn_id)
            except Exception as e:
                logger.error(f"Failed to unregister connection {conn_id}: {str(e)}")
        
        # Clear tracking lists
        self._temp_credentials.clear()
        self._temp_connections.clear()


class AccessControlValidator:
    """
    Utility class for validating access control requirements.
    
    Provides methods to check permissions, validate operations,
    and enforce security policies.
    """
    
    def __init__(self):
        """Initialize the access control validator."""
        self.session_manager = SessionManager()
        self.credential_manager = CredentialManager()
        self.access_controller = DatabaseAccessController()
    
    def validate_session_access(self, session_id: str, resource_type: str,
                              operation: str) -> bool:
        """
        Validate that a session has access to perform an operation.
        
        Args:
            session_id: Session ID to validate
            resource_type: Type of resource being accessed
            operation: Operation being performed
            
        Returns:
            True if access is allowed, False otherwise
        """
        # Check if session is valid
        if not self.session_manager.is_session_valid(session_id):
            return False
        
        # TODO: Implement more granular permission checking
        # For now, all valid sessions have access to all operations
        return True
    
    def validate_database_operation(self, connection_id: str, query: str) -> bool:
        """
        Validate that a database operation is allowed.
        
        Args:
            connection_id: Database connection ID
            query: SQL query to validate
            
        Returns:
            True if operation is allowed, False otherwise
        """
        try:
            return self.access_controller.validate_query(connection_id, query)
        except AccessControlError:
            return False
    
    def check_rate_limits(self, identifier: str, operation: str) -> bool:
        """
        Check if an identifier is within rate limits for an operation.
        
        Args:
            identifier: Identifier to check (IP, session, etc.)
            operation: Type of operation
            
        Returns:
            True if within limits, False if rate limited
        """
        # TODO: Implement rate limiting logic
        # For now, always allow operations
        return True
    
    def validate_data_persistence(self, session_id: str, data_description: str) -> bool:
        """
        Validate that data persistence is allowed for a session.
        
        Args:
            session_id: Session ID requesting persistence
            data_description: Description of data to persist
            
        Returns:
            True if persistence is allowed, False otherwise
        """
        # Check if session has any approved persistence requests
        # This is a simplified check - in practice, you'd check specific request IDs
        return True  # For now, allow all persistence operations


def create_security_headers() -> Dict[str, str]:
    """
    Create standard security headers for HTTP responses.
    
    Returns:
        Dictionary of security headers
    """
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Cache-Control": "no-store, no-cache, must-revalidate, private",
        "Pragma": "no-cache"
    }


def sanitize_log_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitize data for logging by removing sensitive information.
    
    Args:
        data: Data dictionary to sanitize
        
    Returns:
        Sanitized data dictionary
    """
    sensitive_keys = {
        'password', 'secret', 'key', 'token', 'credential',
        'auth', 'authorization', 'session_id'
    }
    
    sanitized = {}
    for key, value in data.items():
        key_lower = key.lower()
        
        # Check if key contains sensitive information
        if any(sensitive_key in key_lower for sensitive_key in sensitive_keys):
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = sanitize_log_data(value)
        elif isinstance(value, list):
            sanitized[key] = [
                sanitize_log_data(item) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            sanitized[key] = value
    
    return sanitized


def validate_input_data(data: Dict[str, Any], required_fields: List[str],
                       optional_fields: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Validate input data against required and optional fields.
    
    Args:
        data: Input data to validate
        required_fields: List of required field names
        optional_fields: List of optional field names
        
    Returns:
        Validated data dictionary
        
    Raises:
        HTTPException: If validation fails
    """
    # Check for required fields
    missing_fields = [field for field in required_fields if field not in data]
    if missing_fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Missing required fields: {', '.join(missing_fields)}"
        )
    
    # Filter to only allowed fields
    allowed_fields = set(required_fields)
    if optional_fields:
        allowed_fields.update(optional_fields)
    
    validated_data = {
        key: value for key, value in data.items()
        if key in allowed_fields
    }
    
    return validated_data