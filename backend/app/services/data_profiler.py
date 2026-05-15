"""
Data Profiler for analyzing dataset characteristics and structure.

This module provides the DataProfiler class that handles:
- Automatic column type detection (numeric, categorical, date, text)
- Null percentage calculation for all columns
- Cardinality analysis and classification
- Date/timestamp field detection with format recognition
- Statistical analysis for numeric columns
"""

import logging
import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Tuple
from enum import Enum
import pandas as pd
import numpy as np
from pydantic import BaseModel, Field

# Configure logging
logger = logging.getLogger(__name__)


class ColumnType(str, Enum):
    """Supported column data types."""
    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    DATE = "date"
    TEXT = "text"
    BOOLEAN = "boolean"
    UNKNOWN = "unknown"


class CardinalityLevel(str, Enum):
    """Cardinality classification levels."""
    LOW = "low"        # < 10 unique values
    MEDIUM = "medium"  # 10-100 unique values
    HIGH = "high"      # > 100 unique values


class DateFormat(str, Enum):
    """Common date formats detected."""
    ISO_DATE = "YYYY-MM-DD"
    US_DATE = "MM/DD/YYYY"
    EU_DATE = "DD/MM/YYYY"
    ISO_DATETIME = "YYYY-MM-DD HH:MM:SS"
    TIMESTAMP = "Unix Timestamp"
    UNKNOWN = "Unknown"


class ColumnStatistics(BaseModel):
    """Statistical information for numeric columns."""
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    mean: Optional[float] = None
    median: Optional[float] = None
    std_dev: Optional[float] = None
    q25: Optional[float] = None
    q75: Optional[float] = None


class CardinalityInfo(BaseModel):
    """Cardinality analysis information."""
    unique_count: int
    total_count: int
    cardinality_ratio: float
    level: CardinalityLevel
    top_values: List[Any] = Field(default_factory=list)


class ColumnProfile(BaseModel):
    """Complete profile information for a single column."""
    name: str
    data_type: ColumnType
    cardinality: CardinalityInfo
    null_count: int
    null_percentage: float
    unique_values: List[Any] = Field(default_factory=list)
    statistics: Optional[ColumnStatistics] = None
    date_format: Optional[DateFormat] = None
    sample_values: List[Any] = Field(default_factory=list)


class DataProfile(BaseModel):
    """Complete profile information for a dataset."""
    source_name: str
    row_count: int
    column_count: int
    column_profiles: Dict[str, ColumnProfile]
    data_quality_score: float
    profiling_timestamp: str
    memory_usage_mb: Optional[float] = None


class DataProfiler:
    """
    Analyzes datasets to extract metadata and statistical information.
    
    Provides comprehensive data profiling including type detection,
    cardinality analysis, null pattern analysis, and statistical summaries.
    """
    
    def __init__(self, sample_size: int = 100):
        """
        Initialize the DataProfiler.
        
        Args:
            sample_size: Number of sample values to store per column
        """
        self.sample_size = sample_size
        
        # Date format patterns for detection
        self.date_patterns = [
            (r'^\d{4}-\d{2}-\d{2}$', DateFormat.ISO_DATE),
            (r'^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}', DateFormat.ISO_DATETIME),
            (r'^\d{1,2}/\d{1,2}/\d{4}$', DateFormat.US_DATE),
            (r'^\d{1,2}/\d{1,2}/\d{2}$', DateFormat.US_DATE),
            (r'^\d{1,2}-\d{1,2}-\d{4}$', DateFormat.EU_DATE),
            (r'^\d{1,2}\.\d{1,2}\.\d{4}$', DateFormat.EU_DATE),
        ]
    
    def detect_column_type(self, series: pd.Series) -> Tuple[ColumnType, Optional[DateFormat]]:
        """
        Detect the data type of a pandas Series.
        
        Args:
            series: pandas Series to analyze
            
        Returns:
            Tuple of (ColumnType, Optional[DateFormat])
        """
        # Remove null values for analysis
        non_null_series = series.dropna()
        
        if len(non_null_series) == 0:
            return ColumnType.UNKNOWN, None
        
        # Check for datetime type first (pandas datetime columns)
        if pd.api.types.is_datetime64_any_dtype(series):
            return ColumnType.DATE, DateFormat.ISO_DATETIME
        
        # Check for boolean type first
        if self._is_boolean_column(non_null_series):
            return ColumnType.BOOLEAN, None
        
        # Check for numeric type
        if self._is_numeric_column(non_null_series):
            return ColumnType.NUMERIC, None
        
        # Check for date type (string-based dates)
        date_format = self._detect_date_format(non_null_series)
        if date_format != DateFormat.UNKNOWN:
            return ColumnType.DATE, date_format
        
        # Check if it's categorical or text
        if self._is_categorical_column(non_null_series):
            return ColumnType.CATEGORICAL, None
        else:
            return ColumnType.TEXT, None
    
    def _is_boolean_column(self, series: pd.Series) -> bool:
        """Check if a series contains boolean values."""
        # Check pandas boolean type
        if series.dtype == 'bool':
            return True
        
        # Check for boolean-like string values
        unique_values = set(str(v).lower() for v in series.unique())
        boolean_patterns = [
            {'true', 'false'},
            {'yes', 'no'},
            {'y', 'n'},
            {'1', '0'},
            {'on', 'off'},
            {'enabled', 'disabled'}
        ]
        
        return any(unique_values.issubset(pattern) for pattern in boolean_patterns)
    
    def _is_numeric_column(self, series: pd.Series) -> bool:
        """Check if a series contains numeric values."""
        # Check pandas numeric types
        if pd.api.types.is_numeric_dtype(series):
            return True
        
        # Try to convert to numeric
        try:
            pd.to_numeric(series, errors='raise')
            return True
        except (ValueError, TypeError):
            # Check if most values are numeric (allowing some text)
            numeric_count = 0
            for value in series.head(min(100, len(series))):
                try:
                    float(str(value))
                    numeric_count += 1
                except (ValueError, TypeError):
                    continue
            
            # Consider numeric if > 80% of values are numeric
            return numeric_count / min(100, len(series)) > 0.8
    
    def _detect_date_format(self, series: pd.Series) -> DateFormat:
        """Detect date format in a series."""
        # Check pandas datetime type
        if pd.api.types.is_datetime64_any_dtype(series):
            return DateFormat.ISO_DATETIME
        
        # Sample some values for pattern matching
        sample_values = series.head(min(50, len(series))).astype(str)
        
        # Check for Unix timestamps (numeric values that could be timestamps)
        if self._is_timestamp_column(series):
            return DateFormat.TIMESTAMP
        
        # Check string patterns
        format_scores = {fmt: 0 for _, fmt in self.date_patterns}
        
        for value in sample_values:
            value_str = str(value).strip()
            for pattern, date_format in self.date_patterns:
                if re.match(pattern, value_str):
                    format_scores[date_format] += 1
        
        # Find the format with the highest score
        best_format = max(format_scores.items(), key=lambda x: x[1])
        
        # Require at least 50% match rate
        if best_format[1] / len(sample_values) >= 0.5:
            return best_format[0]
        
        # Try pandas date parsing as last resort
        try:
            pd.to_datetime(sample_values.head(10), errors='raise')
            return DateFormat.ISO_DATETIME
        except:
            pass
        
        return DateFormat.UNKNOWN
    
    def _is_timestamp_column(self, series: pd.Series) -> bool:
        """Check if a series contains Unix timestamps."""
        if not pd.api.types.is_numeric_dtype(series):
            return False
        
        # Check if values are in reasonable timestamp range
        # (between 1970 and 2050 in seconds or milliseconds)
        min_timestamp = 0  # 1970-01-01
        max_timestamp_sec = 2524608000  # 2050-01-01 in seconds
        max_timestamp_ms = 2524608000000  # 2050-01-01 in milliseconds
        
        sample_values = series.dropna().head(min(50, len(series)))
        
        if len(sample_values) == 0:
            return False
        
        # Check if values are in timestamp range
        timestamp_count = 0
        for value in sample_values:
            try:
                val = float(value)
                if min_timestamp <= val <= max_timestamp_sec or min_timestamp <= val <= max_timestamp_ms:
                    timestamp_count += 1
            except (ValueError, TypeError):
                continue
        
        # Consider timestamp if > 80% of values are in valid range
        return timestamp_count / len(sample_values) > 0.8
    
    def _is_categorical_column(self, series: pd.Series) -> bool:
        """Determine if a column should be treated as categorical."""
        unique_count = series.nunique()
        total_count = len(series)
        
        if total_count == 0:
            return False
        
        cardinality_ratio = unique_count / total_count
        
        # Consider categorical if:
        # 1. Low cardinality (< 50 unique values)
        # 2. Low cardinality ratio (< 0.5)
        # 3. String values with reasonable length
        
        if unique_count < 50 and cardinality_ratio < 0.5:
            return True
        
        # Check average string length for text vs categorical distinction
        if series.dtype == 'object':
            avg_length = series.astype(str).str.len().mean()
            # Short strings are more likely categorical
            if avg_length < 50 and unique_count < 100:
                return True
        
        return False
    
    def calculate_cardinality(self, series: pd.Series) -> CardinalityInfo:
        """
        Calculate cardinality information for a series.
        
        Args:
            series: pandas Series to analyze
            
        Returns:
            CardinalityInfo object with cardinality analysis
        """
        unique_count = series.nunique()
        total_count = len(series)
        cardinality_ratio = unique_count / total_count if total_count > 0 else 0
        
        # Classify cardinality level
        if unique_count < 10:
            level = CardinalityLevel.LOW
        elif unique_count < 100:
            level = CardinalityLevel.MEDIUM
        else:
            level = CardinalityLevel.HIGH
        
        # Get top values (most frequent)
        top_values = []
        if unique_count > 0:
            value_counts = series.value_counts().head(10)
            top_values = [
                {"value": str(val), "count": int(count)} 
                for val, count in value_counts.items()
            ]
        
        return CardinalityInfo(
            unique_count=unique_count,
            total_count=total_count,
            cardinality_ratio=cardinality_ratio,
            level=level,
            top_values=top_values
        )
    
    def calculate_statistics(self, series: pd.Series) -> Optional[ColumnStatistics]:
        """
        Calculate statistical information for numeric columns.
        
        Args:
            series: pandas Series to analyze
            
        Returns:
            ColumnStatistics object or None for non-numeric columns
        """
        # Only calculate statistics for numeric columns
        if not pd.api.types.is_numeric_dtype(series):
            return None
        
        # Skip boolean columns for statistics
        if series.dtype == 'bool':
            return None
        
        # Remove null values
        numeric_series = pd.to_numeric(series, errors='coerce').dropna()
        
        if len(numeric_series) == 0:
            return None
        
        try:
            return ColumnStatistics(
                min_value=float(numeric_series.min()),
                max_value=float(numeric_series.max()),
                mean=float(numeric_series.mean()),
                median=float(numeric_series.median()),
                std_dev=float(numeric_series.std()),
                q25=float(numeric_series.quantile(0.25)),
                q75=float(numeric_series.quantile(0.75))
            )
        except Exception as e:
            logger.warning(f"Failed to calculate statistics: {str(e)}")
            return None
    
    def analyze_null_patterns(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Analyze null patterns across all columns.
        
        Args:
            df: pandas DataFrame to analyze
            
        Returns:
            Dictionary mapping column names to null percentages
        """
        null_percentages = {}
        
        for column in df.columns:
            null_count = df[column].isnull().sum()
            total_count = len(df)
            null_percentage = (null_count / total_count * 100) if total_count > 0 else 0
            null_percentages[column] = null_percentage
        
        return null_percentages
    
    def get_sample_values(self, series: pd.Series, sample_size: int = None) -> List[Any]:
        """
        Get sample values from a series.
        
        Args:
            series: pandas Series to sample
            sample_size: Number of samples to return
            
        Returns:
            List of sample values
        """
        if sample_size is None:
            sample_size = self.sample_size
        
        # Remove null values and get unique samples
        non_null_series = series.dropna()
        
        if len(non_null_series) == 0:
            return []
        
        # Get a mix of first values and random samples
        sample_values = []
        
        # Add first few values
        first_values = non_null_series.head(min(sample_size // 2, len(non_null_series)))
        sample_values.extend(first_values.tolist())
        
        # Add random samples if we need more
        remaining_size = sample_size - len(sample_values)
        if remaining_size > 0 and len(non_null_series) > len(sample_values):
            try:
                random_samples = non_null_series.sample(
                    min(remaining_size, len(non_null_series) - len(sample_values)),
                    random_state=42
                )
                sample_values.extend(random_samples.tolist())
            except ValueError:
                # If sampling fails, just use what we have
                pass
        
        # Convert to serializable format and remove duplicates while preserving order
        seen = set()
        unique_samples = []
        for val in sample_values:
            # Convert pandas Timestamp and other non-serializable types to strings
            if hasattr(val, 'isoformat'):  # datetime-like objects
                serializable_val = val.isoformat()
            elif hasattr(val, 'item'):  # numpy types
                try:
                    serializable_val = val.item()
                except (ValueError, TypeError):
                    serializable_val = str(val)
            elif isinstance(val, pd.Timestamp) or pd.isna(val):
                serializable_val = str(val) if not pd.isna(val) else None
            else:
                serializable_val = val
            
            # Convert to string for comparison but keep serializable value
            val_str = str(serializable_val)
            if val_str not in seen and serializable_val is not None:
                seen.add(val_str)
                unique_samples.append(serializable_val)
        
        return unique_samples[:sample_size]
    
    def calculate_data_quality_score(self, df: pd.DataFrame, column_profiles: Dict[str, ColumnProfile]) -> float:
        """
        Calculate an overall data quality score for the dataset.
        
        Args:
            df: pandas DataFrame
            column_profiles: Dictionary of column profiles
            
        Returns:
            Data quality score between 0 and 100
        """
        if len(column_profiles) == 0:
            return 0.0
        
        total_score = 0.0
        
        for column_name, profile in column_profiles.items():
            column_score = 100.0
            
            # Penalize high null percentages
            null_penalty = profile.null_percentage * 0.5  # 50% penalty for 100% nulls
            column_score -= null_penalty
            
            # Penalize unknown data types
            if profile.data_type == ColumnType.UNKNOWN:
                column_score -= 20.0
            
            # Bonus for well-defined data types
            if profile.data_type in [ColumnType.NUMERIC, ColumnType.DATE]:
                column_score += 5.0
            
            # Ensure score is not negative
            column_score = max(0.0, column_score)
            total_score += column_score
        
        # Average across all columns
        average_score = total_score / len(column_profiles)
        
        # Ensure score is between 0 and 100
        return max(0.0, min(100.0, average_score))
    
    def profile_column(self, series: pd.Series, column_name: str) -> ColumnProfile:
        """
        Create a complete profile for a single column.
        
        Args:
            series: pandas Series to profile
            column_name: Name of the column
            
        Returns:
            ColumnProfile object with complete analysis
        """
        # Detect column type and date format
        data_type, date_format = self.detect_column_type(series)
        
        # Calculate cardinality
        cardinality = self.calculate_cardinality(series)
        
        # Calculate null information
        null_count = series.isnull().sum()
        null_percentage = (null_count / len(series) * 100) if len(series) > 0 else 0
        
        # Get unique values (limited)
        unique_values = self.get_sample_values(series.drop_duplicates(), 20)
        
        # Calculate statistics for numeric columns
        statistics = self.calculate_statistics(series)
        
        # Get sample values
        sample_values = self.get_sample_values(series)
        
        return ColumnProfile(
            name=column_name,
            data_type=data_type,
            cardinality=cardinality,
            null_count=int(null_count),
            null_percentage=null_percentage,
            unique_values=unique_values,
            statistics=statistics,
            date_format=date_format,
            sample_values=sample_values
        )
    
    def profile_dataset(self, df: pd.DataFrame, source_name: str = "Unknown") -> DataProfile:
        """
        Create a complete profile for a dataset.
        
        Args:
            df: pandas DataFrame to profile
            source_name: Name of the data source
            
        Returns:
            DataProfile object with complete analysis
        """
        logger.info(f"Starting data profiling for dataset: {source_name}")
        
        # Basic dataset information
        row_count = len(df)
        column_count = len(df.columns)
        
        # Calculate memory usage
        memory_usage_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)
        
        # Profile each column
        column_profiles = {}
        for column_name in df.columns:
            try:
                column_profile = self.profile_column(df[column_name], column_name)
                column_profiles[column_name] = column_profile
                logger.debug(f"Profiled column: {column_name} ({column_profile.data_type})")
            except Exception as e:
                logger.error(f"Failed to profile column {column_name}: {str(e)}")
                # Create a minimal profile for failed columns
                column_profiles[column_name] = ColumnProfile(
                    name=column_name,
                    data_type=ColumnType.UNKNOWN,
                    cardinality=CardinalityInfo(
                        unique_count=0,
                        total_count=len(df[column_name]),
                        cardinality_ratio=0.0,
                        level=CardinalityLevel.LOW,
                        top_values=[]
                    ),
                    null_count=df[column_name].isnull().sum(),
                    null_percentage=100.0,
                    unique_values=[],
                    statistics=None,
                    date_format=None,
                    sample_values=[]
                )
        
        # Calculate data quality score
        data_quality_score = self.calculate_data_quality_score(df, column_profiles)
        
        # Create timestamp
        profiling_timestamp = datetime.now().isoformat()
        
        profile = DataProfile(
            source_name=source_name,
            row_count=row_count,
            column_count=column_count,
            column_profiles=column_profiles,
            data_quality_score=data_quality_score,
            profiling_timestamp=profiling_timestamp,
            memory_usage_mb=memory_usage_mb
        )
        
        logger.info(f"Completed data profiling for {source_name}: "
                   f"{row_count} rows, {column_count} columns, "
                   f"quality score: {data_quality_score:.1f}")
        
        return profile
    
    def detect_column_types(self, df: pd.DataFrame) -> Dict[str, ColumnType]:
        """
        Detect column types for all columns in a DataFrame.
        
        Args:
            df: pandas DataFrame to analyze
            
        Returns:
            Dictionary mapping column names to detected types
        """
        column_types = {}
        
        for column_name in df.columns:
            data_type, _ = self.detect_column_type(df[column_name])
            column_types[column_name] = data_type
        
        return column_types
    
    def identify_date_columns(self, df: pd.DataFrame) -> List[str]:
        """
        Identify columns that contain date/timestamp data.
        
        Args:
            df: pandas DataFrame to analyze
            
        Returns:
            List of column names that contain date data
        """
        date_columns = []
        
        for column_name in df.columns:
            data_type, date_format = self.detect_column_type(df[column_name])
            if data_type == ColumnType.DATE and date_format != DateFormat.UNKNOWN:
                date_columns.append(column_name)
        
        return date_columns


class DataSampler:
    """
    Handles data sampling and preview functionality.
    
    Provides methods to extract sample data while preserving structure and types,
    and serialization for frontend consumption.
    """
    
    def __init__(self, default_sample_size: int = 100):
        """
        Initialize the DataSampler.
        
        Args:
            default_sample_size: Default number of rows to sample
        """
        self.default_sample_size = default_sample_size
    
    def extract_sample_data(self, df: pd.DataFrame, sample_size: int = None) -> pd.DataFrame:
        """
        Extract sample data from a DataFrame (first N rows).
        
        Args:
            df: pandas DataFrame to sample
            sample_size: Number of rows to sample (default: self.default_sample_size)
            
        Returns:
            pandas DataFrame containing sample data
        """
        if sample_size is None:
            sample_size = self.default_sample_size
        
        # Ensure we don't sample more rows than available
        actual_sample_size = min(sample_size, len(df))
        
        # Extract first N rows to preserve order and structure
        sample_df = df.head(actual_sample_size).copy()
        
        logger.info(f"Extracted {len(sample_df)} rows from dataset with {len(df)} total rows")
        
        return sample_df
    
    def preserve_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Ensure sample data preserves original structure and types.
        
        Args:
            df: pandas DataFrame to process
            
        Returns:
            pandas DataFrame with preserved types
        """
        # Create a copy to avoid modifying original
        preserved_df = df.copy()
        
        # Log original dtypes for verification
        logger.debug(f"Original dtypes: {dict(df.dtypes)}")
        
        # Ensure numeric columns remain numeric
        for column in preserved_df.columns:
            original_dtype = df[column].dtype
            
            # Preserve numeric types
            if pd.api.types.is_numeric_dtype(original_dtype):
                try:
                    preserved_df[column] = pd.to_numeric(preserved_df[column], errors='coerce')
                except Exception as e:
                    logger.warning(f"Failed to preserve numeric type for column {column}: {str(e)}")
            
            # Preserve datetime types
            elif pd.api.types.is_datetime64_any_dtype(original_dtype):
                try:
                    preserved_df[column] = pd.to_datetime(preserved_df[column], errors='coerce')
                except Exception as e:
                    logger.warning(f"Failed to preserve datetime type for column {column}: {str(e)}")
            
            # Preserve boolean types
            elif original_dtype == 'bool':
                try:
                    preserved_df[column] = preserved_df[column].astype('bool')
                except Exception as e:
                    logger.warning(f"Failed to preserve boolean type for column {column}: {str(e)}")
        
        logger.debug(f"Preserved dtypes: {dict(preserved_df.dtypes)}")
        
        return preserved_df
    
    def serialize_for_frontend(self, df: pd.DataFrame, include_types: bool = True) -> Dict[str, Any]:
        """
        Serialize DataFrame for frontend consumption.
        
        Args:
            df: pandas DataFrame to serialize
            include_types: Whether to include column type information
            
        Returns:
            Dictionary containing serialized data suitable for JSON
        """
        try:
            # Convert DataFrame to records format
            records = []
            
            for _, row in df.iterrows():
                record = {}
                for column in df.columns:
                    value = row[column]
                    
                    # Handle different data types for JSON serialization
                    if pd.isna(value):
                        record[column] = None
                    elif isinstance(value, (np.integer, int)):
                        record[column] = int(value)
                    elif isinstance(value, (np.floating, float)):
                        if np.isnan(value):
                            record[column] = None
                        else:
                            record[column] = float(value)
                    elif isinstance(value, (np.bool_, bool)):
                        record[column] = bool(value)
                    elif isinstance(value, pd.Timestamp):
                        record[column] = value.isoformat()
                    elif isinstance(value, datetime):
                        record[column] = value.isoformat()
                    else:
                        record[column] = str(value)
                
                records.append(record)
            
            # Prepare response structure
            serialized_data = {
                "data": records,
                "row_count": len(df),
                "column_count": len(df.columns),
                "columns": list(df.columns)
            }
            
            # Include type information if requested
            if include_types:
                column_types = {}
                for column in df.columns:
                    dtype = df[column].dtype
                    
                    if pd.api.types.is_numeric_dtype(dtype):
                        if pd.api.types.is_integer_dtype(dtype):
                            column_types[column] = "integer"
                        else:
                            column_types[column] = "float"
                    elif pd.api.types.is_datetime64_any_dtype(dtype):
                        column_types[column] = "datetime"
                    elif dtype == 'bool':
                        column_types[column] = "boolean"
                    else:
                        column_types[column] = "string"
                
                serialized_data["column_types"] = column_types
            
            logger.info(f"Serialized {len(records)} records with {len(df.columns)} columns for frontend")
            
            return serialized_data
            
        except Exception as e:
            logger.error(f"Failed to serialize DataFrame for frontend: {str(e)}")
            raise DataProfilerError(f"Serialization failed: {str(e)}")
    
    def create_preview_summary(self, df: pd.DataFrame, profile: DataProfile) -> Dict[str, Any]:
        """
        Create a comprehensive preview summary combining sample data and profile.
        
        Args:
            df: pandas DataFrame (sample data)
            profile: DataProfile object with profiling results
            
        Returns:
            Dictionary containing preview summary
        """
        # Get serialized sample data
        sample_data = self.serialize_for_frontend(df)
        
        # Create summary statistics
        summary = {
            "sample_data": sample_data,
            "profile_summary": {
                "source_name": profile.source_name,
                "total_rows": profile.row_count,
                "total_columns": profile.column_count,
                "sample_rows": len(df),
                "data_quality_score": profile.data_quality_score,
                "memory_usage_mb": profile.memory_usage_mb,
                "profiling_timestamp": profile.profiling_timestamp
            },
            "column_summary": []
        }
        
        # Add column summaries
        for column_name, column_profile in profile.column_profiles.items():
            column_summary = {
                "name": column_name,
                "type": column_profile.data_type,
                "null_percentage": column_profile.null_percentage,
                "unique_count": column_profile.cardinality.unique_count,
                "cardinality_level": column_profile.cardinality.level
            }
            
            # Add type-specific information
            if column_profile.date_format:
                column_summary["date_format"] = column_profile.date_format
            
            if column_profile.statistics:
                column_summary["statistics"] = {
                    "min": column_profile.statistics.min_value,
                    "max": column_profile.statistics.max_value,
                    "mean": column_profile.statistics.mean,
                    "median": column_profile.statistics.median
                }
            
            # Add top values for categorical columns
            if column_profile.cardinality.level in [CardinalityLevel.LOW, CardinalityLevel.MEDIUM]:
                column_summary["top_values"] = column_profile.cardinality.top_values[:5]
            
            summary["column_summary"].append(column_summary)
        
        return summary
    
    def get_data_preview(self, df: pd.DataFrame, source_name: str = "Unknown", 
                        sample_size: int = None, profiler: DataProfiler = None) -> Dict[str, Any]:
        """
        Get complete data preview including sample data and profiling.
        
        Args:
            df: pandas DataFrame to preview
            source_name: Name of the data source
            sample_size: Number of rows to sample
            profiler: DataProfiler instance (creates new if None)
            
        Returns:
            Dictionary containing complete preview data
        """
        if sample_size is None:
            sample_size = self.default_sample_size
        
        if profiler is None:
            profiler = DataProfiler()
        
        try:
            # Extract sample data
            sample_df = self.extract_sample_data(df, sample_size)
            
            # Preserve data types
            sample_df = self.preserve_data_types(sample_df)
            
            # Profile the full dataset
            profile = profiler.profile_dataset(df, source_name)
            
            # Create comprehensive preview
            preview = self.create_preview_summary(sample_df, profile)
            
            logger.info(f"Created data preview for {source_name}: "
                       f"{len(sample_df)} sample rows from {len(df)} total rows")
            
            return preview
            
        except Exception as e:
            logger.error(f"Failed to create data preview: {str(e)}")
            raise DataProfilerError(f"Preview creation failed: {str(e)}")


class DataProfilerError(Exception):
    """Custom exception for data profiler operations."""
    pass


# Convenience function for quick profiling and preview
def profile_and_preview(df: pd.DataFrame, source_name: str = "Unknown", 
                       sample_size: int = 100) -> Dict[str, Any]:
    """
    Convenience function to profile a dataset and create a preview.
    
    Args:
        df: pandas DataFrame to analyze
        source_name: Name of the data source
        sample_size: Number of rows to include in preview
        
    Returns:
        Dictionary containing complete analysis and preview
    """
    profiler = DataProfiler()
    sampler = DataSampler(sample_size)
    
    return sampler.get_data_preview(df, source_name, sample_size, profiler)