"""
Property-based tests for DataProfiler.

These tests validate universal properties that should hold across all valid inputs
using Hypothesis for property-based testing.
"""

import pytest
from hypothesis import given, strategies as st, assume, settings
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any

from app.services.data_profiler import (
    DataProfiler, 
    DataSampler,
    ColumnType, 
    CardinalityLevel,
    DateFormat,
    DataProfile,
    ColumnProfile,
    profile_and_preview
)


# Strategies for generating test data
@st.composite
def numeric_column_data(draw):
    """Generate numeric column data with various characteristics."""
    size = draw(st.integers(min_value=10, max_value=1000))
    
    # Choose numeric type
    numeric_type = draw(st.sampled_from(['int', 'float', 'mixed']))
    
    if numeric_type == 'int':
        values = draw(st.lists(
            st.integers(min_value=-1000000, max_value=1000000),
            min_size=size, max_size=size
        ))
    elif numeric_type == 'float':
        values = draw(st.lists(
            st.floats(min_value=-1000000.0, max_value=1000000.0, allow_nan=False, allow_infinity=False),
            min_size=size, max_size=size
        ))
    else:  # mixed
        int_values = draw(st.lists(st.integers(min_value=-1000, max_value=1000), min_size=size//2, max_size=size//2))
        float_values = draw(st.lists(st.floats(min_value=-1000.0, max_value=1000.0, allow_nan=False, allow_infinity=False), min_size=size-len(int_values), max_size=size-len(int_values)))
        values = int_values + float_values
        draw(st.randoms()).shuffle(values)
    
    # Add some null values
    null_percentage = draw(st.floats(min_value=0.0, max_value=0.3))
    null_count = int(len(values) * null_percentage)
    
    if null_count > 0:
        null_indices = draw(st.lists(
            st.integers(min_value=0, max_value=len(values)-1),
            min_size=null_count, max_size=null_count, unique=True
        ))
        for idx in null_indices:
            values[idx] = None
    
    return values, null_percentage


@st.composite
def categorical_column_data(draw):
    """Generate categorical column data with controlled cardinality."""
    size = draw(st.integers(min_value=10, max_value=1000))
    
    # Choose cardinality level
    cardinality_level = draw(st.sampled_from(['low', 'medium', 'high']))
    
    if cardinality_level == 'low':
        unique_values = draw(st.lists(
            st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))),
            min_size=2, max_size=8, unique=True
        ))
    elif cardinality_level == 'medium':
        unique_values = draw(st.lists(
            st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))),
            min_size=10, max_size=50, unique=True
        ))
    else:  # high
        unique_values = draw(st.lists(
            st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))),
            min_size=100, max_size=min(500, size), unique=True
        ))
    
    # Generate values with repetition
    values = []
    for _ in range(size):
        values.append(draw(st.sampled_from(unique_values)))
    
    # Add some null values
    null_percentage = draw(st.floats(min_value=0.0, max_value=0.2))
    null_count = int(len(values) * null_percentage)
    
    if null_count > 0:
        null_indices = draw(st.lists(
            st.integers(min_value=0, max_value=len(values)-1),
            min_size=null_count, max_size=null_count, unique=True
        ))
        for idx in null_indices:
            values[idx] = None
    
    return values, len(unique_values), null_percentage


@st.composite
def date_column_data(draw):
    """Generate date column data with various formats."""
    size = draw(st.integers(min_value=10, max_value=1000))
    
    # Choose date format
    date_format = draw(st.sampled_from(['datetime', 'iso_date', 'us_date', 'timestamp']))
    
    # Generate base dates
    start_date = datetime(2020, 1, 1)
    end_date = datetime(2024, 12, 31)
    date_range = (end_date - start_date).days
    
    values = []
    for _ in range(size):
        random_days = draw(st.integers(min_value=0, max_value=date_range))
        date_value = start_date + timedelta(days=random_days)
        
        if date_format == 'datetime':
            values.append(date_value)
        elif date_format == 'iso_date':
            values.append(date_value.strftime('%Y-%m-%d'))
        elif date_format == 'us_date':
            values.append(date_value.strftime('%m/%d/%Y'))
        elif date_format == 'timestamp':
            values.append(int(date_value.timestamp()))
    
    # Add some null values
    null_percentage = draw(st.floats(min_value=0.0, max_value=0.1))
    null_count = int(len(values) * null_percentage)
    
    if null_count > 0:
        null_indices = draw(st.lists(
            st.integers(min_value=0, max_value=len(values)-1),
            min_size=null_count, max_size=null_count, unique=True
        ))
        for idx in null_indices:
            values[idx] = None
    
    return values, date_format, null_percentage


@st.composite
def boolean_column_data(draw):
    """Generate boolean column data."""
    size = draw(st.integers(min_value=10, max_value=1000))
    
    # Choose boolean representation
    bool_format = draw(st.sampled_from(['native', 'string_tf', 'string_yn', 'numeric_01']))
    
    values = []
    for _ in range(size):
        bool_val = draw(st.booleans())
        
        if bool_format == 'native':
            values.append(bool_val)
        elif bool_format == 'string_tf':
            values.append('true' if bool_val else 'false')
        elif bool_format == 'string_yn':
            values.append('yes' if bool_val else 'no')
        elif bool_format == 'numeric_01':
            values.append(1 if bool_val else 0)
    
    # Add some null values
    null_percentage = draw(st.floats(min_value=0.0, max_value=0.1))
    null_count = int(len(values) * null_percentage)
    
    if null_count > 0:
        null_indices = draw(st.lists(
            st.integers(min_value=0, max_value=len(values)-1),
            min_size=null_count, max_size=null_count, unique=True
        ))
        for idx in null_indices:
            values[idx] = None
    
    return values, null_percentage


@st.composite
def text_column_data(draw):
    """Generate text column data with longer strings."""
    size = draw(st.integers(min_value=10, max_value=1000))
    
    values = []
    for _ in range(size):
        # Generate longer text strings
        text_length = draw(st.integers(min_value=50, max_value=500))
        text_value = draw(st.text(
            min_size=text_length, 
            max_size=text_length,
            alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters=' .,!?-')
        ))
        values.append(text_value)
    
    # Add some null values
    null_percentage = draw(st.floats(min_value=0.0, max_value=0.1))
    null_count = int(len(values) * null_percentage)
    
    if null_count > 0:
        null_indices = draw(st.lists(
            st.integers(min_value=0, max_value=len(values)-1),
            min_size=null_count, max_size=null_count, unique=True
        ))
        for idx in null_indices:
            values[idx] = None
    
    return values, null_percentage


@st.composite
def mixed_dataframe(draw):
    """Generate a DataFrame with mixed column types."""
    num_columns = draw(st.integers(min_value=2, max_value=10))
    
    data = {}
    expected_types = {}
    expected_nulls = {}
    
    for i in range(num_columns):
        column_name = f'col_{i}'
        column_type = draw(st.sampled_from(['numeric', 'categorical', 'date', 'boolean', 'text']))
        
        if column_type == 'numeric':
            values, null_pct = draw(numeric_column_data())
            expected_types[column_name] = ColumnType.NUMERIC
        elif column_type == 'categorical':
            values, unique_count, null_pct = draw(categorical_column_data())
            expected_types[column_name] = ColumnType.CATEGORICAL
        elif column_type == 'date':
            values, date_fmt, null_pct = draw(date_column_data())
            expected_types[column_name] = ColumnType.DATE
        elif column_type == 'boolean':
            values, null_pct = draw(boolean_column_data())
            expected_types[column_name] = ColumnType.BOOLEAN
        else:  # text
            values, null_pct = draw(text_column_data())
            expected_types[column_name] = ColumnType.TEXT
        
        data[column_name] = values
        expected_nulls[column_name] = null_pct
    
    df = pd.DataFrame(data)
    return df, expected_types, expected_nulls


class TestDataProfilerProperties:
    """Property-based tests for DataProfiler accuracy."""
    
    @given(numeric_column_data())
    @settings(max_examples=1, deadline=3000)  # 2 examples, 5 second deadline
    def test_property_4_numeric_type_detection_accuracy(self, numeric_data):
        """
        Property 4: Data Profiling Accuracy (Numeric Type Detection)
        
        For any numeric column data, the data profiler should correctly identify 
        the column type as NUMERIC and calculate accurate null percentages.
        
        **Feature: analytics-wireframe-studio, Property 4: Data Profiling Accuracy**
        **Validates: Requirements 2.1, 2.2**
        """
        values, expected_null_pct = numeric_data
        
        # Create DataFrame
        df = pd.DataFrame({'numeric_col': values})
        profiler = DataProfiler()
        
        # Profile the column
        column_profile = profiler.profile_column(df['numeric_col'], 'numeric_col')
        
        # Verify type detection
        assert column_profile.data_type == ColumnType.NUMERIC, f"Expected NUMERIC, got {column_profile.data_type}"
        
        # Verify null percentage accuracy (within 1% tolerance due to rounding)
        actual_null_pct = column_profile.null_percentage
        expected_null_pct_calc = (df['numeric_col'].isnull().sum() / len(df)) * 100
        
        assert abs(actual_null_pct - expected_null_pct_calc) < 1.0, \
            f"Null percentage mismatch: expected {expected_null_pct_calc:.2f}%, got {actual_null_pct:.2f}%"
        
        # Verify statistics are calculated for numeric columns
        if column_profile.null_percentage < 100:  # Only if there are non-null values
            assert column_profile.statistics is not None, "Statistics should be calculated for numeric columns"
            
            # Verify statistics accuracy
            non_null_series = df['numeric_col'].dropna()
            if len(non_null_series) > 0:
                numeric_series = pd.to_numeric(non_null_series, errors='coerce').dropna()
                if len(numeric_series) > 0:
                    assert abs(column_profile.statistics.mean - numeric_series.mean()) < 0.01, \
                        "Mean calculation should be accurate"
                    assert abs(column_profile.statistics.min_value - numeric_series.min()) < 0.01, \
                        "Min calculation should be accurate"
                    assert abs(column_profile.statistics.max_value - numeric_series.max()) < 0.01, \
                        "Max calculation should be accurate"
    
    @given(categorical_column_data())
    @settings(max_examples=1, deadline=3000)
    def test_property_4_categorical_type_detection_accuracy(self, categorical_data):
        """
        Property 4: Data Profiling Accuracy (Categorical Type Detection)
        
        For any categorical column data, the data profiler should correctly identify 
        the column type as CATEGORICAL and classify cardinality levels accurately.
        
        **Feature: analytics-wireframe-studio, Property 4: Data Profiling Accuracy**
        **Validates: Requirements 2.1, 2.3**
        """
        values, expected_unique_count, expected_null_pct = categorical_data
        
        # Create DataFrame
        df = pd.DataFrame({'categorical_col': values})
        profiler = DataProfiler()
        
        # Profile the column
        column_profile = profiler.profile_column(df['categorical_col'], 'categorical_col')
        
        # Verify type detection
        assert column_profile.data_type == ColumnType.CATEGORICAL, \
            f"Expected CATEGORICAL, got {column_profile.data_type}"
        
        # Verify cardinality accuracy
        actual_unique_count = column_profile.cardinality.unique_count
        expected_unique_count_calc = df['categorical_col'].nunique()
        
        assert actual_unique_count == expected_unique_count_calc, \
            f"Unique count mismatch: expected {expected_unique_count_calc}, got {actual_unique_count}"
        
        # Verify cardinality level classification
        if expected_unique_count_calc < 10:
            assert column_profile.cardinality.level == CardinalityLevel.LOW, \
                f"Expected LOW cardinality for {expected_unique_count_calc} unique values"
        elif expected_unique_count_calc < 100:
            assert column_profile.cardinality.level == CardinalityLevel.MEDIUM, \
                f"Expected MEDIUM cardinality for {expected_unique_count_calc} unique values"
        else:
            assert column_profile.cardinality.level == CardinalityLevel.HIGH, \
                f"Expected HIGH cardinality for {expected_unique_count_calc} unique values"
        
        # Verify cardinality ratio accuracy
        expected_ratio = expected_unique_count_calc / len(df) if len(df) > 0 else 0
        assert abs(column_profile.cardinality.cardinality_ratio - expected_ratio) < 0.01, \
            f"Cardinality ratio mismatch: expected {expected_ratio:.3f}, got {column_profile.cardinality.cardinality_ratio:.3f}"
    
    @given(date_column_data())
    @settings(max_examples=1, deadline=3000)
    def test_property_4_date_type_detection_accuracy(self, date_data):
        """
        Property 4: Data Profiling Accuracy (Date Type Detection)
        
        For any date column data, the data profiler should correctly identify 
        the column type as DATE and detect the appropriate date format.
        
        **Feature: analytics-wireframe-studio, Property 4: Data Profiling Accuracy**
        **Validates: Requirements 2.1, 2.4**
        """
        values, expected_format, expected_null_pct = date_data
        
        # Create DataFrame
        df = pd.DataFrame({'date_col': values})
        profiler = DataProfiler()
        
        # Profile the column
        column_profile = profiler.profile_column(df['date_col'], 'date_col')
        
        # Verify type detection
        assert column_profile.data_type == ColumnType.DATE, \
            f"Expected DATE, got {column_profile.data_type}"
        
        # Verify date format detection (allow some flexibility for format detection)
        assert column_profile.date_format is not None, "Date format should be detected"
        assert column_profile.date_format != DateFormat.UNKNOWN, \
            f"Date format should be recognized, got {column_profile.date_format}"
        
        # Verify format mapping (with some tolerance for detection variations)
        format_mapping = {
            'datetime': [DateFormat.ISO_DATETIME],
            'iso_date': [DateFormat.ISO_DATE, DateFormat.ISO_DATETIME],
            'us_date': [DateFormat.US_DATE],
            'timestamp': [DateFormat.TIMESTAMP, DateFormat.ISO_DATETIME]
        }
        
        expected_formats = format_mapping.get(expected_format, [])
        if expected_formats:
            assert column_profile.date_format in expected_formats, \
                f"Expected date format in {expected_formats}, got {column_profile.date_format}"
    
    @given(boolean_column_data())
    @settings(max_examples=1, deadline=3000)
    def test_property_4_boolean_type_detection_accuracy(self, boolean_data):
        """
        Property 4: Data Profiling Accuracy (Boolean Type Detection)
        
        For any boolean column data, the data profiler should correctly identify 
        the column type as BOOLEAN regardless of representation format.
        
        **Feature: analytics-wireframe-studio, Property 4: Data Profiling Accuracy**
        **Validates: Requirements 2.1**
        """
        values, expected_null_pct = boolean_data
        
        # Create DataFrame
        df = pd.DataFrame({'boolean_col': values})
        profiler = DataProfiler()
        
        # Profile the column
        column_profile = profiler.profile_column(df['boolean_col'], 'boolean_col')
        
        # Verify type detection
        assert column_profile.data_type == ColumnType.BOOLEAN, \
            f"Expected BOOLEAN, got {column_profile.data_type}"
        
        # Verify cardinality is appropriate for boolean (should be low)
        assert column_profile.cardinality.level == CardinalityLevel.LOW, \
            f"Boolean columns should have LOW cardinality, got {column_profile.cardinality.level}"
        
        # Verify unique count is reasonable for boolean (2 values + nulls)
        max_expected_unique = 3 if column_profile.null_count > 0 else 2
        assert column_profile.cardinality.unique_count <= max_expected_unique, \
            f"Boolean column should have at most {max_expected_unique} unique values, got {column_profile.cardinality.unique_count}"
    
    @given(text_column_data())
    @settings(max_examples=1, deadline=3000)
    def test_property_4_text_type_detection_accuracy(self, text_data):
        """
        Property 4: Data Profiling Accuracy (Text Type Detection)
        
        For any text column data with longer strings, the data profiler should 
        correctly identify the column type as TEXT (not CATEGORICAL).
        
        **Feature: analytics-wireframe-studio, Property 4: Data Profiling Accuracy**
        **Validates: Requirements 2.1**
        """
        values, expected_null_pct = text_data
        
        # Create DataFrame
        df = pd.DataFrame({'text_col': values})
        profiler = DataProfiler()
        
        # Profile the column
        column_profile = profiler.profile_column(df['text_col'], 'text_col')
        
        # Verify type detection (should be TEXT for longer strings)
        assert column_profile.data_type == ColumnType.TEXT, \
            f"Expected TEXT for long strings, got {column_profile.data_type}"
        
        # Verify no statistics are calculated for text columns
        assert column_profile.statistics is None, \
            "Statistics should not be calculated for text columns"
    
    @given(mixed_dataframe())
    @settings(max_examples=1, deadline=3000)
    def test_property_4_comprehensive_dataset_profiling_accuracy(self, dataframe_data):
        """
        Property 4: Data Profiling Accuracy (Comprehensive Dataset)
        
        For any dataset with mixed column types, the data profiler should correctly 
        identify all column types, calculate exact null percentages, and classify 
        cardinality levels based on actual data characteristics.
        
        **Feature: analytics-wireframe-studio, Property 4: Data Profiling Accuracy**
        **Validates: Requirements 2.1, 2.2, 2.3, 2.4**
        """
        df, expected_types, expected_nulls = dataframe_data
        
        profiler = DataProfiler()
        
        # Profile the entire dataset
        profile = profiler.profile_dataset(df, "Test Dataset")
        
        # Verify basic dataset information
        assert profile.row_count == len(df), \
            f"Row count mismatch: expected {len(df)}, got {profile.row_count}"
        assert profile.column_count == len(df.columns), \
            f"Column count mismatch: expected {len(df.columns)}, got {profile.column_count}"
        
        # Verify all columns are profiled
        assert len(profile.column_profiles) == len(df.columns), \
            f"All columns should be profiled: expected {len(df.columns)}, got {len(profile.column_profiles)}"
        
        # Verify each column profile
        for column_name in df.columns:
            assert column_name in profile.column_profiles, \
                f"Column {column_name} should be in profile"
            
            column_profile = profile.column_profiles[column_name]
            
            # Verify null percentage accuracy
            actual_null_pct = column_profile.null_percentage
            expected_null_pct = (df[column_name].isnull().sum() / len(df)) * 100
            
            assert abs(actual_null_pct - expected_null_pct) < 0.1, \
                f"Null percentage for {column_name}: expected {expected_null_pct:.2f}%, got {actual_null_pct:.2f}%"
            
            # Verify null count accuracy
            expected_null_count = df[column_name].isnull().sum()
            assert column_profile.null_count == expected_null_count, \
                f"Null count for {column_name}: expected {expected_null_count}, got {column_profile.null_count}"
            
            # Verify cardinality accuracy
            expected_unique_count = df[column_name].nunique()
            assert column_profile.cardinality.unique_count == expected_unique_count, \
                f"Unique count for {column_name}: expected {expected_unique_count}, got {column_profile.cardinality.unique_count}"
        
        # Verify data quality score is reasonable (between 0 and 100)
        assert 0 <= profile.data_quality_score <= 100, \
            f"Data quality score should be between 0 and 100, got {profile.data_quality_score}"
        
        # Verify memory usage is calculated
        assert profile.memory_usage_mb is not None, "Memory usage should be calculated"
        assert profile.memory_usage_mb >= 0, "Memory usage should be non-negative"
    
    @given(st.integers(min_value=10, max_value=1000))
    @settings(max_examples=1, deadline=3000)
    def test_property_4_sample_data_consistency_accuracy(self, sample_size):
        """
        Property 4: Data Profiling Accuracy (Sample Data Consistency)
        
        For any dataset, the sample preview should contain exactly min(sample_size, dataset_size) 
        rows and preserve the original column structure and data types.
        
        **Feature: analytics-wireframe-studio, Property 4: Data Profiling Accuracy**
        **Validates: Requirements 2.5**
        """
        # Create a test dataset larger than sample size
        dataset_size = max(sample_size + 100, 200)
        data = {
            'id': range(1, dataset_size + 1),
            'value': np.random.normal(0, 1, dataset_size),
            'category': np.random.choice(['A', 'B', 'C'], dataset_size),
            'is_valid': np.random.choice([True, False], dataset_size)
        }
        df = pd.DataFrame(data)
        
        sampler = DataSampler()
        
        # Extract sample data
        sample_df = sampler.extract_sample_data(df, sample_size)
        
        # Verify sample size accuracy
        expected_sample_size = min(sample_size, len(df))
        assert len(sample_df) == expected_sample_size, \
            f"Sample size should be {expected_sample_size}, got {len(sample_df)}"
        
        # Verify column structure preservation
        assert list(sample_df.columns) == list(df.columns), \
            f"Column structure should be preserved: expected {list(df.columns)}, got {list(sample_df.columns)}"
        
        # Verify data type preservation
        preserved_df = sampler.preserve_data_types(sample_df)
        
        for column in df.columns:
            original_dtype = df[column].dtype
            preserved_dtype = preserved_df[column].dtype
            
            # Check type compatibility (allow some flexibility for type preservation)
            if pd.api.types.is_numeric_dtype(original_dtype):
                assert pd.api.types.is_numeric_dtype(preserved_dtype), \
                    f"Numeric type should be preserved for {column}: original {original_dtype}, preserved {preserved_dtype}"
            elif pd.api.types.is_datetime64_any_dtype(original_dtype):
                assert pd.api.types.is_datetime64_any_dtype(preserved_dtype), \
                    f"Datetime type should be preserved for {column}: original {original_dtype}, preserved {preserved_dtype}"
            elif original_dtype == 'bool':
                # Boolean type might be preserved as bool or object
                assert preserved_dtype in ['bool', 'object'], \
                    f"Boolean type should be preserved for {column}: original {original_dtype}, preserved {preserved_dtype}"
        
        # Verify serialization works without errors
        serialized = sampler.serialize_for_frontend(preserved_df)
        
        assert 'data' in serialized, "Serialized data should contain 'data' key"
        assert 'columns' in serialized, "Serialized data should contain 'columns' key"
        assert len(serialized['data']) == len(preserved_df), \
            f"Serialized data should have {len(preserved_df)} records, got {len(serialized['data'])}"
        assert serialized['columns'] == list(preserved_df.columns), \
            "Serialized columns should match DataFrame columns"
    
    @given(mixed_dataframe())
    @settings(max_examples=1, deadline=3000)
    def test_property_4_integrated_profiling_preview_accuracy(self, dataframe_data):
        """
        Property 4: Data Profiling Accuracy (Integrated Profiling and Preview)
        
        For any dataset, the integrated profile_and_preview function should produce 
        consistent results between profiling and preview components.
        
        **Feature: analytics-wireframe-studio, Property 4: Data Profiling Accuracy**
        **Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5**
        """
        df, expected_types, expected_nulls = dataframe_data
        
        # Use integrated function
        preview = profile_and_preview(df, "Integrated Test", sample_size=50)
        
        # Verify structure
        assert 'sample_data' in preview, "Preview should contain sample_data"
        assert 'profile_summary' in preview, "Preview should contain profile_summary"
        assert 'column_summary' in preview, "Preview should contain column_summary"
        
        # Verify profile summary accuracy
        profile_summary = preview['profile_summary']
        assert profile_summary['total_rows'] == len(df), \
            f"Total rows should be {len(df)}, got {profile_summary['total_rows']}"
        assert profile_summary['total_columns'] == len(df.columns), \
            f"Total columns should be {len(df.columns)}, got {profile_summary['total_columns']}"
        
        # Verify sample data accuracy
        sample_data = preview['sample_data']
        expected_sample_size = min(50, len(df))
        assert sample_data['row_count'] == expected_sample_size, \
            f"Sample row count should be {expected_sample_size}, got {sample_data['row_count']}"
        assert sample_data['column_count'] == len(df.columns), \
            f"Sample column count should be {len(df.columns)}, got {sample_data['column_count']}"
        
        # Verify column summary accuracy
        column_summary = preview['column_summary']
        assert len(column_summary) == len(df.columns), \
            f"Column summary should have {len(df.columns)} entries, got {len(column_summary)}"
        
        # Verify each column summary
        for col_info in column_summary:
            column_name = col_info['name']
            assert column_name in df.columns, f"Column {column_name} should exist in DataFrame"
            
            # Verify null percentage accuracy
            expected_null_pct = (df[column_name].isnull().sum() / len(df)) * 100
            assert abs(col_info['null_percentage'] - expected_null_pct) < 0.1, \
                f"Null percentage for {column_name}: expected {expected_null_pct:.2f}%, got {col_info['null_percentage']:.2f}%"
            
            # Verify unique count accuracy
            expected_unique_count = df[column_name].nunique()
            assert col_info['unique_count'] == expected_unique_count, \
                f"Unique count for {column_name}: expected {expected_unique_count}, got {col_info['unique_count']}"
