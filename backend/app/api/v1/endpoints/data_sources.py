"""
Data source management endpoints for file uploads and database connections.

Provides REST API endpoints for:
- File uploads (CSV, Excel)
- Database connections (PostgreSQL, Snowflake)
- Table listing from connected databases
- Error handling with descriptive messages
"""

import logging
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, UploadFile, File, status, Depends
from pydantic import BaseModel, Field

from app.services.data_source_manager import (
    DataSourceManager, DatabaseType, FileType, 
    DataSourceError, FileValidationError, DatabaseConnectionError,
    SourceInfo, TableInfo
)
from app.api.v1.endpoints.auth import get_current_user_from_token, get_optional_user_from_token

logger = logging.getLogger(__name__)

router = APIRouter()

# Global data source manager instance
_data_source_manager = DataSourceManager()

# In-memory storage for data sources (in production, use database)
_data_sources: Dict[str, Dict[str, Any]] = {}


# Request/Response Models
class DatabaseConnectionRequest(BaseModel):
    """Request model for database connection."""
    database_type: str = Field(..., description="Type of database: postgresql or snowflake")
    host: Optional[str] = Field(None, description="Database host (PostgreSQL)")
    port: Optional[int] = Field(None, description="Database port (PostgreSQL)")
    account: Optional[str] = Field(None, description="Snowflake account identifier")
    username: str = Field(..., description="Database username")
    password: str = Field(..., description="Database password")
    database: str = Field(..., description="Database name")
    schema: Optional[str] = Field(None, description="Schema name (Snowflake)")
    warehouse: Optional[str] = Field(None, description="Warehouse name (Snowflake)")
    name: str = Field(..., description="Friendly name for this connection")


class DataSourceResponse(BaseModel):
    """Response model for data source information."""
    id: str = Field(..., description="Unique identifier for the data source")
    name: str = Field(..., description="Friendly name of the data source")
    source_type: str = Field(..., description="Type of source: file or database")
    file_type: Optional[str] = Field(None, description="File type if applicable")
    database_type: Optional[str] = Field(None, description="Database type if applicable")
    row_count: int = Field(..., description="Number of rows in the data source")
    column_count: int = Field(..., description="Number of columns")
    created_at: str = Field(..., description="Creation timestamp")
    status: str = Field(..., description="Status of the data source")
    sheets: Optional[List[str]] = Field(None, description="List of sheet names for Excel files")
    active_sheet: Optional[str] = Field(None, description="Currently active sheet name")
    preview_data: Optional[List[Dict[str, Any]]] = Field(None, description="Preview of the data (first 10 rows)")


class TableListResponse(BaseModel):
    """Response model for table listing."""
    tables: List[Dict[str, Any]] = Field(..., description="List of available tables")
    total_count: int = Field(..., description="Total number of tables")
    database_type: str = Field(..., description="Type of database")


class ErrorResponse(BaseModel):
    """Response model for error messages."""
    error: str = Field(..., description="Error message")
    error_code: str = Field(..., description="Error code for categorization")
    details: Optional[str] = Field(None, description="Additional error details")
    suggested_action: Optional[str] = Field(None, description="Suggested action to resolve")


# Helper functions
def _create_error_response(error: Exception, error_code: str) -> ErrorResponse:
    """Create a standardized error response."""
    error_msg = str(error)
    suggested_action = None
    
    if isinstance(error, FileValidationError):
        if "empty" in error_msg.lower():
            suggested_action = "Please upload a file with data"
        elif "encoding" in error_msg.lower():
            suggested_action = "Please ensure the file is properly encoded (UTF-8 or Latin-1)"
        elif "format" in error_msg.lower():
            suggested_action = "Please upload a valid CSV or Excel file"
    
    elif isinstance(error, DatabaseConnectionError):
        if "connection" in error_msg.lower():
            suggested_action = "Please verify your database credentials and network connectivity"
        elif "required field" in error_msg.lower():
            suggested_action = "Please provide all required connection parameters"
        elif "unsupported" in error_msg.lower():
            suggested_action = "Please use a supported database type (PostgreSQL or Snowflake)"
    
    return ErrorResponse(
        error=error_msg,
        error_code=error_code,
        details=error_msg,
        suggested_action=suggested_action
    )


# Endpoints
@router.post("/upload", response_model=DataSourceResponse)
async def upload_file(
    file: UploadFile = File(..., description="CSV or Excel file to upload"),
    name: Optional[str] = None,
    user_id: Optional[str] = Depends(get_optional_user_from_token)
):
    """
    Upload a CSV or Excel file as a data source.
    
    Accepts CSV and Excel files, validates them, and stores them for analysis.
    Returns information about the uploaded data source.
    
    **Requirements: 1.1, 1.2**
    """
    try:
        # Read file content
        content = await file.read()
        
        if not content:
            raise FileValidationError("Uploaded file is empty")
        
        # Use provided name or generate from filename
        source_name = name or file.filename or f"upload_{uuid.uuid4().hex[:8]}"
        
        logger.info(f"Processing file upload: {file.filename} (size: {len(content)} bytes)")
        
        # Load the file using DataSourceManager
        data = _data_source_manager.load_file(content, file.filename or "unknown")

        # Determine file type
        file_type = _data_source_manager.detect_file_type(content, file.filename or "unknown")

        # Handle different return types (DataFrame for CSV, Dict for Excel)
        sheets_list = None
        active_sheet = None

        if isinstance(data, dict):
            # Excel file with multiple sheets - store all sheets
            sheets_list = list(data.keys())
            active_sheet = sheets_list[0]  # Default to first sheet
            df = data[active_sheet]
            all_sheets_data = data  # Store all sheets
            sheet_info = f"Excel file with {len(data)} sheet(s): {', '.join(sheets_list)}"
            logger.info(f"Loaded Excel file with {len(sheets_list)} sheets: {sheets_list}")
        else:
            # CSV file
            df = data
            all_sheets_data = {"data": df}  # Wrap in dict for consistency
            sheet_info = "CSV file"

        # Generate preview data (first 10 rows)
        preview_data = df.head(10).to_dict('records') if not df.empty else []

        # Generate unique ID for this data source
        source_id = str(uuid.uuid4())

        # Store data source information with all sheets
        _data_sources[source_id] = {
            "id": source_id,
            "name": source_name,
            "source_type": "file",
            "file_type": file_type.value,
            "data": df,  # Current active sheet/data
            "all_sheets": all_sheets_data,  # All sheets data
            "sheets": sheets_list,  # List of sheet names
            "active_sheet": active_sheet,  # Currently active sheet
            "row_count": len(df),
            "column_count": len(df.columns),
            "created_at": datetime.now().isoformat(),
            "status": "ready",
            "file_info": sheet_info
        }

        logger.info(f"File uploaded successfully: {source_id} ({len(df)} rows, {len(df.columns)} columns)")

        return DataSourceResponse(
            id=source_id,
            name=source_name,
            source_type="file",
            file_type=file_type.value,
            row_count=len(df),
            column_count=len(df.columns),
            created_at=datetime.now().isoformat(),
            status="ready",
            sheets=sheets_list,
            active_sheet=active_sheet,
            preview_data=preview_data
        )
        
    except FileValidationError as e:
        logger.error(f"File validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_create_error_response(e, "FILE_VALIDATION_ERROR").dict()
        )
    except DataSourceError as e:
        logger.error(f"Data source error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_create_error_response(e, "DATA_SOURCE_ERROR").dict()
        )
    except Exception as e:
        logger.error(f"Unexpected error during file upload: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.post("/connect", response_model=DataSourceResponse)
async def connect_database(
    connection_request: DatabaseConnectionRequest,
    user_id: str = Depends(get_current_user_from_token)
):
    """
    Establish a connection to a database (PostgreSQL or Snowflake).
    
    Validates credentials, establishes a read-only connection, and stores
    the connection for future use. Returns information about the connection.
    
    **Requirements: 1.3, 1.4**
    """
    try:
        logger.info(f"Attempting database connection: {connection_request.database_type}")
        
        # Validate database type
        try:
            db_type = DatabaseType[connection_request.database_type.upper()]
        except KeyError:
            raise DatabaseConnectionError(
                f"Unsupported database type: {connection_request.database_type}. "
                f"Supported types: postgresql, snowflake"
            )
        
        # Build credentials dictionary
        credentials = {
            "username": connection_request.username,
            "password": connection_request.password,
            "database": connection_request.database,
        }
        
        # Add database-specific credentials
        if db_type == DatabaseType.POSTGRESQL:
            if not connection_request.host:
                raise DatabaseConnectionError("PostgreSQL requires 'host' parameter")
            if not connection_request.port:
                raise DatabaseConnectionError("PostgreSQL requires 'port' parameter")
            
            credentials["host"] = connection_request.host
            credentials["port"] = connection_request.port
        
        elif db_type == DatabaseType.SNOWFLAKE:
            if not connection_request.account:
                raise DatabaseConnectionError("Snowflake requires 'account' parameter")
            
            credentials["account"] = connection_request.account
            if connection_request.schema:
                credentials["schema"] = connection_request.schema
            if connection_request.warehouse:
                credentials["warehouse"] = connection_request.warehouse
        
        # Establish connection
        connection_id = _data_source_manager.connect_database(db_type, credentials)
        
        # Generate unique ID for this data source
        source_id = str(uuid.uuid4())
        
        # Store data source information
        _data_sources[source_id] = {
            "id": source_id,
            "name": connection_request.name,
            "source_type": "database",
            "database_type": db_type.value,
            "connection_id": connection_id,
            "row_count": 0,  # Will be populated when tables are queried
            "column_count": 0,
            "created_at": datetime.now().isoformat(),
            "status": "connected"
        }
        
        logger.info(f"Database connection established: {source_id} ({db_type.value})")
        
        return DataSourceResponse(
            id=source_id,
            name=connection_request.name,
            source_type="database",
            database_type=db_type.value,
            row_count=0,
            column_count=0,
            created_at=datetime.now().isoformat(),
            status="connected"
        )
        
    except DatabaseConnectionError as e:
        logger.error(f"Database connection error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_create_error_response(e, "DATABASE_CONNECTION_ERROR").dict()
        )
    except Exception as e:
        logger.error(f"Unexpected error during database connection: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.get("/{source_id}/tables", response_model=TableListResponse)
async def list_tables(
    source_id: str,
    user_id: str = Depends(get_current_user_from_token)
):
    """
    List all available tables from a connected database.
    
    Returns a list of tables and schemas available in the connected database.
    Only works for database data sources, not file uploads.
    
    **Requirements: 1.3, 1.4**
    """
    try:
        # Validate source exists
        if source_id not in _data_sources:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Data source {source_id} not found"),
                    "SOURCE_NOT_FOUND"
                ).dict()
            )
        
        source_info = _data_sources[source_id]
        
        # Validate it's a database source
        if source_info["source_type"] != "database":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=_create_error_response(
                    Exception("This data source is not a database connection"),
                    "INVALID_SOURCE_TYPE"
                ).dict()
            )
        
        # Get connection ID
        connection_id = source_info.get("connection_id")
        if not connection_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=_create_error_response(
                    Exception("Connection ID not found for this data source"),
                    "INVALID_CONNECTION"
                ).dict()
            )
        
        logger.info(f"Listing tables for data source: {source_id}")
        
        # List tables using DataSourceManager
        tables = _data_source_manager.list_tables(connection_id)
        
        # Convert TableInfo objects to dictionaries
        tables_data = [
            {
                "name": table.name,
                "schema": table.schema,
                "row_count": table.row_count,
                "column_count": table.column_count
            }
            for table in tables
        ]
        
        logger.info(f"Found {len(tables_data)} tables for data source: {source_id}")
        
        return TableListResponse(
            tables=tables_data,
            total_count=len(tables_data),
            database_type=source_info.get("database_type", "unknown")
        )
        
    except HTTPException:
        raise
    except DatabaseConnectionError as e:
        logger.error(f"Database error listing tables: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_create_error_response(e, "DATABASE_ERROR").dict()
        )
    except Exception as e:
        logger.error(f"Unexpected error listing tables: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.get("/{source_id}", response_model=DataSourceResponse)
async def get_data_source(
    source_id: str,
    user_id: str = Depends(get_current_user_from_token)
):
    """
    Get information about a specific data source.
    
    Returns metadata about the data source including type, size, and status.
    """
    try:
        if source_id not in _data_sources:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Data source {source_id} not found"),
                    "SOURCE_NOT_FOUND"
                ).dict()
            )
        
        source = _data_sources[source_id]
        
        return DataSourceResponse(
            id=source["id"],
            name=source["name"],
            source_type=source["source_type"],
            file_type=source.get("file_type"),
            database_type=source.get("database_type"),
            row_count=source.get("row_count", 0),
            column_count=source.get("column_count", 0),
            created_at=source["created_at"],
            status=source.get("status", "unknown")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving data source: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.get("/", response_model=List[DataSourceResponse])
async def list_data_sources(
    user_id: str = Depends(get_current_user_from_token)
):
    """
    List all available data sources.
    
    Returns a list of all uploaded files and database connections.
    """
    try:
        sources = []
        for source in _data_sources.values():
            sources.append(DataSourceResponse(
                id=source["id"],
                name=source["name"],
                source_type=source["source_type"],
                file_type=source.get("file_type"),
                database_type=source.get("database_type"),
                row_count=source.get("row_count", 0),
                column_count=source.get("column_count", 0),
                created_at=source["created_at"],
                status=source.get("status", "unknown")
            ))
        
        return sources
        
    except Exception as e:
        logger.error(f"Error listing data sources: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.delete("/{source_id}")
async def delete_data_source(
    source_id: str,
    user_id: str = Depends(get_current_user_from_token)
):
    """
    Delete a data source and close any associated connections.
    
    Removes the data source from the system and closes database connections.
    """
    try:
        if source_id not in _data_sources:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Data source {source_id} not found"),
                    "SOURCE_NOT_FOUND"
                ).dict()
            )
        
        source = _data_sources[source_id]
        
        # Close database connection if applicable
        if source["source_type"] == "database":
            connection_id = source.get("connection_id")
            if connection_id:
                _data_source_manager.close_connection(connection_id)
        
        # Remove from storage
        del _data_sources[source_id]
        
        logger.info(f"Data source deleted: {source_id}")
        
        return {"message": f"Data source {source_id} deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting data source: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.post("/{source_id}/change-sheet", response_model=DataSourceResponse)
async def change_active_sheet(
    source_id: str,
    sheet_name: str,
    user_id: Optional[str] = Depends(get_optional_user_from_token)
):
    """
    Change the active sheet for an Excel data source.

    Args:
        source_id: ID of the data source
        sheet_name: Name of the sheet to switch to

    Returns:
        Updated data source information with new active sheet
    """
    try:
        if source_id not in _data_sources:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Data source {source_id} not found"
            )

        source = _data_sources[source_id]

        # Check if source has sheets
        if not source.get("sheets"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This data source does not have multiple sheets (not an Excel file)"
            )

        # Check if sheet exists
        if sheet_name not in source["sheets"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Sheet '{sheet_name}' not found. Available sheets: {', '.join(source['sheets'])}"
            )

        # Get data for the requested sheet
        all_sheets = source["all_sheets"]
        df = all_sheets[sheet_name]

        # Update the source with new active sheet
        source["data"] = df
        source["active_sheet"] = sheet_name
        source["row_count"] = len(df)
        source["column_count"] = len(df.columns)

        # Generate new preview data
        preview_data = df.head(10).to_dict('records') if not df.empty else []

        logger.info(f"Changed active sheet for {source_id} to '{sheet_name}' ({len(df)} rows, {len(df.columns)} columns)")

        return DataSourceResponse(
            id=source_id,
            name=source["name"],
            source_type=source["source_type"],
            file_type=source.get("file_type"),
            row_count=len(df),
            column_count=len(df.columns),
            created_at=source["created_at"],
            status=source["status"],
            sheets=source["sheets"],
            active_sheet=sheet_name,
            preview_data=preview_data
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error changing sheet: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to change sheet: {str(e)}"
        )


@router.get("/{source_id}/preview", response_model=Dict[str, Any])
async def get_data_preview(
    source_id: str,
    limit: int = 100,
    user_id: str = Depends(get_current_user_from_token)
):
    """
    Get a preview of the data from a data source.

    Args:
        source_id: ID of the data source
        limit: Maximum number of rows to return (default: 100, max: 1000)

    Returns:
        Dictionary containing preview data and metadata
    """
    try:
        if source_id not in _data_sources:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Data source {source_id} not found"
            )

        source = _data_sources[source_id]
        df = source["data"]

        # Limit the number of rows
        limit = min(limit, 1000)  # Maximum 1000 rows
        preview_df = df.head(limit)

        return {
            "source_id": source_id,
            "source_name": source["name"],
            "active_sheet": source.get("active_sheet"),
            "sheets": source.get("sheets"),
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "preview_rows": len(preview_df),
            "columns": list(df.columns),
            "data": preview_df.to_dict('records')
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting data preview: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get data preview: {str(e)}"
        )


@router.get("/health", tags=["health"])
async def data_sources_health_check():
    """Health check for data source service."""
    try:
        return {
            "status": "healthy",
            "service": "data-sources",
            "active_sources": len(_data_sources),
            "features": {
                "file_upload": True,
                "csv_support": True,
                "excel_support": True,
                "postgresql_support": True,
                "snowflake_support": True,
                "read_only_connections": True,
                "credential_encryption": True,
                "multi_sheet_excel": True,
                "data_preview": True
            }
        }
    except Exception as e:
        logger.error(f"Data sources health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Data sources service health check failed: {str(e)}"
        )
