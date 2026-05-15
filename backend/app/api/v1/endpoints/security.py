"""
Security API endpoints for access control and session management.

This module provides REST API endpoints for managing security features
including session management, access control, and audit logging.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Depends, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from ....core.security import (
    CredentialManager, SessionManager, DataPersistenceController,
    AccessLevel, CredentialType, SecurityError, CredentialError, AccessControlError
)
from ....core.middleware import (
    get_session_manager, get_credential_manager, get_persistence_controller
)

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter()

# Security scheme
security = HTTPBearer(auto_error=False)


class SessionCreateRequest(BaseModel):
    """Request model for creating a new session."""
    session_id: Optional[str] = None


class SessionResponse(BaseModel):
    """Response model for session information."""
    session_id: str
    created_at: str
    last_activity: str
    is_valid: bool
    credential_count: int
    temporary_data_keys: List[str]


class CredentialStoreRequest(BaseModel):
    """Request model for storing credentials."""
    credential_id: str
    credential_type: str
    credentials: Dict[str, Any]
    access_level: str = "read_only"
    metadata: Optional[Dict[str, Any]] = None


class CredentialResponse(BaseModel):
    """Response model for credential information."""
    id: str
    type: str
    access_level: str
    created_at: str
    last_accessed: Optional[str]
    metadata: Dict[str, Any]


class PersistenceRequest(BaseModel):
    """Request model for data persistence permission."""
    data_description: str
    data_size: Optional[int] = None


class PersistenceResponse(BaseModel):
    """Response model for persistence request."""
    request_id: str
    status: str
    requested_at: str


class AuditLogResponse(BaseModel):
    """Response model for audit log entries."""
    entries: List[Dict[str, Any]]
    total_count: int


class AccessControlStats(BaseModel):
    """Response model for access control statistics."""
    connection_id: str
    access_level: str
    created_at: str
    query_count: int
    blocked_attempts: int


# Use shared security managers
credential_manager = get_credential_manager()
session_manager = get_session_manager()
persistence_controller = get_persistence_controller()


def get_session_id(request: Request, 
                  credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> str:
    """
    Extract session ID from request headers.
    
    Args:
        request: FastAPI request object
        credentials: Optional HTTP bearer credentials
        
    Returns:
        Session ID
        
    Raises:
        HTTPException: If no valid session is found
    """
    # Try to get session ID from Authorization header
    if credentials and credentials.credentials:
        session_id = credentials.credentials
        if session_manager.is_session_valid(session_id):
            session_manager.update_session_activity(session_id)
            return session_id
    
    # Try to get session ID from custom header
    session_id = request.headers.get("X-Session-ID")
    if session_id and session_manager.is_session_valid(session_id):
        session_manager.update_session_activity(session_id)
        return session_id
    
    # No valid session found
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Valid session required"
    )


def log_access_attempt(request: Request, session_id: str, success: bool, 
                      operation: str, details: Optional[Dict[str, Any]] = None) -> None:
    """
    Log an access attempt for audit purposes.
    
    Args:
        request: FastAPI request object
        session_id: Session ID of the requester
        success: Whether the access attempt was successful
        operation: Type of operation attempted
        details: Optional additional details
    """
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("User-Agent", "unknown")
    
    log_details = {
        'client_ip': client_ip,
        'user_agent': user_agent,
        'success': success,
        **(details or {})
    }
    
    persistence_controller.log_data_operation(
        operation_type=f"access_{operation}",
        data_description=f"Access attempt: {operation}",
        operator_id=session_id,
        details=log_details
    )


@router.post("/sessions", response_model=SessionResponse)
async def create_session(
    request: Request,
    session_request: SessionCreateRequest
) -> SessionResponse:
    """
    Create a new user session.
    
    Args:
        request: FastAPI request object
        session_request: Session creation request
        
    Returns:
        Session information
    """
    try:
        session_id = session_manager.create_session(session_request.session_id)
        logger.info(f"Session created with manager instance: {id(session_manager)}")
        
        # Log the session creation
        log_access_attempt(
            request, session_id, True, "session_create",
            {'requested_session_id': session_request.session_id}
        )
        
        session_info = session_manager.get_session_info(session_id)
        if not session_info:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve session information"
            )
        
        return SessionResponse(**session_info)
        
    except Exception as e:
        logger.error(f"Failed to create session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create session: {str(e)}"
        )


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session_info(
    session_id: str,
    request: Request
) -> SessionResponse:
    """
    Get information about a session.
    
    Args:
        session_id: ID of the session to retrieve
        request: FastAPI request object
        
    Returns:
        Session information
    """
    try:
        # Extract session ID from request headers for validation
        request_session_id = None
        
        # Try Authorization header
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            request_session_id = auth_header[7:]
        
        # Try custom header
        if not request_session_id:
            request_session_id = request.headers.get("X-Session-ID")
        
        # Check if user is requesting their own session
        if session_id != request_session_id:
            log_access_attempt(
                request, request_session_id or "unknown", False, "session_access",
                {'requested_session_id': session_id, 'reason': 'unauthorized'}
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Cannot access other user's session"
            )
        
        session_info = session_manager.get_session_info(session_id)
        logger.info(f"Session lookup with manager instance: {id(session_manager)}")
        if not session_info:
            logger.warning(f"Session {session_id} not found in manager {id(session_manager)}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        log_access_attempt(
            request, request_session_id, True, "session_access",
            {'requested_session_id': session_id}
        )
        
        return SessionResponse(**session_info)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session info: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve session information: {str(e)}"
        )


@router.delete("/sessions/{session_id}")
async def cleanup_session(
    session_id: str,
    request: Request,
    current_session: str = Depends(get_session_id)
) -> Dict[str, str]:
    """
    Clean up a session and all associated resources.
    
    Args:
        session_id: ID of the session to clean up
        request: FastAPI request object
        current_session: Current session ID from dependencies
        
    Returns:
        Cleanup confirmation
    """
    try:
        # Check if user is cleaning up their own session
        if session_id != current_session:
            log_access_attempt(
                request, current_session, False, "session_cleanup",
                {'requested_session_id': session_id, 'reason': 'unauthorized'}
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Cannot clean up other user's session"
            )
        
        success = session_manager.cleanup_session(session_id, credential_manager)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        log_access_attempt(
            request, session_id, True, "session_cleanup",
            {'cleaned_session_id': session_id}
        )
        
        return {"message": f"Session {session_id} cleaned up successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cleanup session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cleanup session: {str(e)}"
        )


@router.post("/credentials", response_model=Dict[str, str])
async def store_credential(
    credential_request: CredentialStoreRequest,
    request: Request,
    session_id: str = Depends(get_session_id)
) -> Dict[str, str]:
    """
    Store credentials securely.
    
    Args:
        credential_request: Credential storage request
        request: FastAPI request object
        session_id: Current session ID
        
    Returns:
        Credential storage confirmation
    """
    try:
        # Validate credential type and access level
        try:
            cred_type = CredentialType(credential_request.credential_type)
            access_level = AccessLevel(credential_request.access_level)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid credential type or access level: {str(e)}"
            )
        
        # Store the credential
        stored_id = credential_manager.store_credential(
            credential_id=credential_request.credential_id,
            credential_type=cred_type,
            credentials=credential_request.credentials,
            access_level=access_level,
            metadata=credential_request.metadata or {}
        )
        
        # Associate with session
        session_manager.add_credential_to_session(session_id, stored_id)
        
        log_access_attempt(
            request, session_id, True, "credential_store",
            {
                'credential_id': credential_request.credential_id,
                'credential_type': credential_request.credential_type
            }
        )
        
        return {"message": f"Credential {stored_id} stored successfully"}
        
    except CredentialError as e:
        log_access_attempt(
            request, session_id, False, "credential_store",
            {'credential_id': credential_request.credential_id, 'error': str(e)}
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Failed to store credential: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to store credential: {str(e)}"
        )


@router.get("/credentials", response_model=List[CredentialResponse])
async def list_credentials(
    credential_type: Optional[str] = None,
    request: Request = None,
    session_id: str = Depends(get_session_id)
) -> List[CredentialResponse]:
    """
    List stored credentials (metadata only).
    
    Args:
        credential_type: Optional filter by credential type
        request: FastAPI request object
        session_id: Current session ID
        
    Returns:
        List of credential metadata
    """
    try:
        # Validate credential type if provided
        cred_type_filter = None
        if credential_type:
            try:
                cred_type_filter = CredentialType(credential_type)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid credential type: {credential_type}"
                )
        
        credentials = credential_manager.list_credentials(cred_type_filter)
        
        log_access_attempt(
            request, session_id, True, "credential_list",
            {'credential_type_filter': credential_type, 'count': len(credentials)}
        )
        
        return [CredentialResponse(**cred) for cred in credentials]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to list credentials: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list credentials: {str(e)}"
        )


@router.post("/persistence/request", response_model=PersistenceResponse)
async def request_data_persistence(
    persistence_request: PersistenceRequest,
    request: Request,
    session_id: str = Depends(get_session_id)
) -> PersistenceResponse:
    """
    Request permission to persist data.
    
    Args:
        persistence_request: Data persistence request
        request: FastAPI request object
        session_id: Current session ID
        
    Returns:
        Persistence request information
    """
    try:
        request_id = f"persist_{session_id}_{datetime.utcnow().timestamp()}"
        
        stored_request_id = persistence_controller.request_persistence_permission(
            request_id=request_id,
            data_description=persistence_request.data_description,
            requester_id=session_id,
            data_size=persistence_request.data_size
        )
        
        log_access_attempt(
            request, session_id, True, "persistence_request",
            {
                'request_id': stored_request_id,
                'data_description': persistence_request.data_description,
                'data_size': persistence_request.data_size
            }
        )
        
        return PersistenceResponse(
            request_id=stored_request_id,
            status="pending",
            requested_at=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Failed to request data persistence: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to request data persistence: {str(e)}"
        )


@router.get("/audit-log", response_model=AuditLogResponse)
async def get_audit_log(
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    request: Request = None,
    session_id: str = Depends(get_session_id)
) -> AuditLogResponse:
    """
    Get security audit log entries.
    
    Args:
        start_time: Optional start time filter (ISO format)
        end_time: Optional end time filter (ISO format)
        request: FastAPI request object
        session_id: Current session ID
        
    Returns:
        Audit log entries
    """
    try:
        # Parse time filters if provided
        start_dt = None
        end_dt = None
        
        if start_time:
            try:
                start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid start_time format. Use ISO format."
                )
        
        if end_time:
            try:
                end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid end_time format. Use ISO format."
                )
        
        # Get audit log entries
        entries = persistence_controller.get_audit_log(start_dt, end_dt)
        
        log_access_attempt(
            request, session_id, True, "audit_log_access",
            {
                'start_time': start_time,
                'end_time': end_time,
                'entries_returned': len(entries)
            }
        )
        
        return AuditLogResponse(
            entries=entries,
            total_count=len(entries)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get audit log: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve audit log: {str(e)}"
        )


@router.post("/cleanup/expired")
async def cleanup_expired_resources(
    request: Request,
    session_id: str = Depends(get_session_id)
) -> Dict[str, int]:
    """
    Clean up expired sessions and credentials.
    
    Args:
        request: FastAPI request object
        session_id: Current session ID
        
    Returns:
        Cleanup statistics
    """
    try:
        # Clean up expired sessions
        expired_sessions = session_manager.cleanup_expired_sessions(credential_manager)
        
        # Clean up expired credentials
        expired_credentials = credential_manager.cleanup_expired_credentials()
        
        # Clean up old persistence requests
        old_requests = persistence_controller.cleanup_old_requests()
        
        log_access_attempt(
            request, session_id, True, "cleanup_expired",
            {
                'expired_sessions': expired_sessions,
                'expired_credentials': expired_credentials,
                'old_requests': old_requests
            }
        )
        
        return {
            "expired_sessions_cleaned": expired_sessions,
            "expired_credentials_cleaned": expired_credentials,
            "old_requests_cleaned": old_requests
        }
        
    except Exception as e:
        logger.error(f"Failed to cleanup expired resources: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cleanup expired resources: {str(e)}"
        )