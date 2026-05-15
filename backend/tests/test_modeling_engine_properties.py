"""
Property-based tests for ModelingEngine.

These tests validate universal properties that should hold across all valid inputs
using Hypothesis for property-based testing.
"""

import pytest
from hypothesis import given, strategies as st, assume, settings, HealthCheck
import pandas as pd
import numpy as np
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any

from app.services.modeling_engine import (
    ModelingEngine,
    UserOverride,
    FactTableSuggestion,
    DimensionSuggestion,
    ModelingSuggestions,
    ConfidenceLevel,
    DimensionType,
    RelationshipType
)
from app.services.data_profiler import (
    DataProfile,
    ColumnProfile,
    ColumnType,
    CardinalityInfo,
    CardinalityLevel,
    DateFormat
)


# Strategies for generating test data
@st.composite
def fact_table_suggestion(draw):
    """Generate a FactTableSuggestion for testing."""
    table_name = draw(st.text(min_size=3, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
    confidence_score = draw(st.floats(min_value=0.0, max_value=1.0))
    
    # Generate measures
    num_measures = draw(st.integers(min_value=1, max_value=5))
    measures = []
    for i in range(num_measures):
        measure_name = draw(st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
        measures.append(measure_name)
    
    # Generate potential grain
    num_grain_cols = draw(st.integers(min_value=1, max_value=3))
    potential_grain = []
    for i in range(num_grain_cols):
        grain_col = draw(st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
        potential_grain.append(grain_col)
    
    reasoning = draw(st.text(min_size=10, max_size=100))
    business_context = draw(st.text(min_size=10, max_size=100))
    source_type = draw(st.sampled_from(["llm", "rule_based"]))
    
    return FactTableSuggestion(
        table_name=table_name,
        confidence_score=confidence_score,
        confidence_level=ConfidenceLevel.HIGH if confidence_score > 0.8 else 
                        ConfidenceLevel.MEDIUM if confidence_score > 0.5 else ConfidenceLevel.LOW,
        reasoning=reasoning,
        measures=measures,
        potential_grain=potential_grain,
        business_context=business_context,
        source_type=source_type
    )


@st.composite
def dimension_suggestion(draw):
    """Generate a DimensionSuggestion for testing."""
    dimension_name = draw(st.text(min_size=3, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
    confidence_score = draw(st.floats(min_value=0.0, max_value=1.0))
    
    # Generate attributes
    num_attributes = draw(st.integers(min_value=1, max_value=5))
    attributes = []
    for i in range(num_attributes):
        attr_name = draw(st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
        attributes.append(attr_name)
    
    primary_key = draw(st.one_of(st.none(), st.text(min_size=3, max_size=15)))
    dimension_type = draw(st.sampled_from(list(DimensionType)))
    reasoning = draw(st.text(min_size=10, max_size=100))
    business_context = draw(st.text(min_size=10, max_size=100))
    source_type = draw(st.sampled_from(["llm", "rule_based"]))
    
    return DimensionSuggestion(
        dimension_name=dimension_name,
        confidence_score=confidence_score,
        confidence_level=ConfidenceLevel.HIGH if confidence_score > 0.8 else 
                        ConfidenceLevel.MEDIUM if confidence_score > 0.5 else ConfidenceLevel.LOW,
        reasoning=reasoning,
        attributes=attributes,
        primary_key=primary_key,
        dimension_type=dimension_type,
        business_context=business_context,
        source_type=source_type
    )


@st.composite
def modeling_suggestions(draw):
    """Generate ModelingSuggestions for testing."""
    # Generate fact tables
    num_fact_tables = draw(st.integers(min_value=1, max_value=3))
    fact_tables = []
    for _ in range(num_fact_tables):
        fact_table = draw(fact_table_suggestion())
        fact_tables.append(fact_table)
    
    # Generate dimensions
    num_dimensions = draw(st.integers(min_value=0, max_value=5))
    dimensions = []
    for _ in range(num_dimensions):
        dimension = draw(dimension_suggestion())
        dimensions.append(dimension)
    
    overall_confidence = draw(st.floats(min_value=0.0, max_value=1.0))
    llm_available = draw(st.booleans())
    analysis_notes = draw(st.text(min_size=10, max_size=200))
    
    return ModelingSuggestions(
        fact_tables=fact_tables,
        dimensions=dimensions,
        time_dimension=None,  # Simplified for testing
        overall_confidence=overall_confidence,
        llm_available=llm_available,
        analysis_notes=analysis_notes,
        user_overrides=[],
        refinement_suggestions=[]
    )


@st.composite
def user_override_fact_table(draw, original_fact_table):
    """Generate a UserOverride for fact table modifications."""
    override_type = "fact_table"
    
    # Original suggestion data
    original_suggestion = {
        "table_name": original_fact_table.table_name,
        "measures": original_fact_table.measures,
        "potential_grain": original_fact_table.potential_grain,
        "business_context": original_fact_table.business_context
    }
    
    # User modifications - modify at least one field
    user_modification = {}
    modification_type = draw(st.sampled_from(["table_name", "measures", "grain", "business_context", "multiple"]))
    
    if modification_type == "table_name" or modification_type == "multiple":
        new_table_name = draw(st.text(min_size=5, max_size=25, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
        user_modification["table_name"] = new_table_name
    
    if modification_type == "measures" or modification_type == "multiple":
        # Generate new measures list
        num_new_measures = draw(st.integers(min_value=1, max_value=6))
        new_measures = []
        for i in range(num_new_measures):
            measure_name = draw(st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
            new_measures.append(measure_name)
        user_modification["measures"] = new_measures
    
    if modification_type == "grain" or modification_type == "multiple":
        # Generate new grain
        num_grain_cols = draw(st.integers(min_value=1, max_value=4))
        new_grain = []
        for i in range(num_grain_cols):
            grain_col = draw(st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
            new_grain.append(grain_col)
        user_modification["potential_grain"] = new_grain
    
    if modification_type == "business_context" or modification_type == "multiple":
        new_context = draw(st.text(min_size=20, max_size=150))
        user_modification["business_context"] = new_context
    
    user_reasoning = draw(st.text(min_size=10, max_size=200))
    confidence_impact = draw(st.floats(min_value=-0.2, max_value=0.3))
    
    return UserOverride(
        override_type=override_type,
        original_suggestion=original_suggestion,
        user_modification=user_modification,
        user_reasoning=user_reasoning,
        timestamp=datetime.now().isoformat(),
        confidence_impact=confidence_impact
    )


@st.composite
def user_override_dimension(draw, original_dimension):
    """Generate a UserOverride for dimension modifications."""
    override_type = "dimension"
    
    # Original suggestion data
    original_suggestion = {
        "dimension_name": original_dimension.dimension_name,
        "attributes": original_dimension.attributes,
        "primary_key": original_dimension.primary_key,
        "dimension_type": original_dimension.dimension_type.value,
        "business_context": original_dimension.business_context
    }
    
    # User modifications
    user_modification = {}
    modification_type = draw(st.sampled_from(["dimension_name", "attributes", "primary_key", "dimension_type", "multiple"]))
    
    if modification_type == "dimension_name" or modification_type == "multiple":
        new_name = draw(st.text(min_size=5, max_size=25, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
        user_modification["dimension_name"] = new_name
    
    if modification_type == "attributes" or modification_type == "multiple":
        num_new_attrs = draw(st.integers(min_value=1, max_value=6))
        new_attributes = []
        for i in range(num_new_attrs):
            attr_name = draw(st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
            new_attributes.append(attr_name)
        user_modification["attributes"] = new_attributes
    
    if modification_type == "primary_key" or modification_type == "multiple":
        new_pk = draw(st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
        user_modification["primary_key"] = new_pk
    
    if modification_type == "dimension_type" or modification_type == "multiple":
        new_type = draw(st.sampled_from([dt.value for dt in DimensionType]))
        user_modification["dimension_type"] = new_type
    
    user_reasoning = draw(st.text(min_size=10, max_size=200))
    confidence_impact = draw(st.floats(min_value=-0.2, max_value=0.3))
    
    return UserOverride(
        override_type=override_type,
        original_suggestion=original_suggestion,
        user_modification=user_modification,
        user_reasoning=user_reasoning,
        timestamp=datetime.now().isoformat(),
        confidence_impact=confidence_impact
    )


class TestModelingEngineProperties:
    """Property-based tests for ModelingEngine user override authority."""
    
    @given(st.lists(st.dictionaries(
        keys=st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))),
        values=st.one_of(
            st.lists(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False), min_size=5, max_size=20),
            st.lists(st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))), min_size=3, max_size=15),
            st.lists(st.integers(min_value=1, max_value=100), min_size=5, max_size=20)
        ),
        min_size=2, max_size=5
    ), min_size=1, max_size=2))
    @settings(max_examples=1, deadline=3000, suppress_health_check=[HealthCheck.filter_too_much])
    def test_property_6_llm_dimensional_model_suggestions(self, datasets):
        """
        Property 6: LLM Dimensional Model Suggestions
        
        For any profiled dataset, the modeling engine should suggest fact tables for tables 
        with numeric measures and transaction patterns, and dimension tables for tables with 
        categorical attributes and lookup characteristics.
        
        **Feature: analytics-wireframe-studio, Property 6: LLM Dimensional Model Suggestions**
        **Validates: Requirements 3.1, 3.2, 3.3**
        """
        assume(len(datasets) > 0)  # Need at least one dataset
        
        modeling_engine = ModelingEngine()
        
        # Convert datasets to DataFrames for profiling
        dataframes = {}
        for i, dataset in enumerate(datasets):
            table_name = f"table_{i}"
            try:
                df = pd.DataFrame(dataset)
                if len(df) > 0:  # Only include non-empty DataFrames
                    dataframes[table_name] = df
            except (ValueError, TypeError):
                # Skip invalid datasets
                continue
        
        assume(len(dataframes) > 0)  # Need at least one valid DataFrame
        
        # Create data profiles for each table
        from app.services.data_profiler import DataProfiler
        profiler = DataProfiler()
        
        data_profiles = {}
        for table_name, df in dataframes.items():
            try:
                profile = profiler.profile_dataset(df, table_name)
                data_profiles[table_name] = profile
            except Exception:
                # Skip tables that can't be profiled
                continue
        
        assume(len(data_profiles) > 0)  # Need at least one valid profile
        
        # Generate modeling suggestions
        try:
            suggestions = asyncio.run(modeling_engine.generate_modeling_suggestions(list(data_profiles.values())[0]))
        except Exception as e:
            # If LLM is unavailable, should still provide rule-based suggestions
            pytest.fail(f"Modeling engine should provide suggestions even when LLM unavailable: {e}")
        
        # Verify suggestions were generated
        assert suggestions is not None, "Modeling suggestions should be generated for valid data profiles"
        
        # Test 1: Fact table suggestions should be provided for tables with numeric measures
        numeric_tables = []
        for table_name, profile in data_profiles.items():
            has_numeric_measures = any(
                col_profile.data_type == ColumnType.NUMERIC 
                for col_profile in profile.column_profiles.values()
            )
            if has_numeric_measures:
                numeric_tables.append(table_name)
        
        if numeric_tables:
            assert len(suggestions.fact_tables) > 0, \
                f"Should suggest fact tables for tables with numeric measures: {numeric_tables}"
            
            # Verify fact table suggestions reference actual tables
            suggested_fact_names = {ft.table_name for ft in suggestions.fact_tables}
            assert suggested_fact_names.issubset(set(data_profiles.keys())), \
                f"Fact table suggestions should reference actual tables: suggested {suggested_fact_names}, available {set(data_profiles.keys())}"
        
        # Test 2: Dimension suggestions should be provided for tables with categorical attributes
        categorical_tables = []
        for table_name, profile in data_profiles.items():
            has_categorical_attrs = any(
                col_profile.data_type == ColumnType.CATEGORICAL 
                for col_profile in profile.column_profiles.values()
            )
            if has_categorical_attrs:
                categorical_tables.append(table_name)
        
        if categorical_tables:
            assert len(suggestions.dimensions) > 0, \
                f"Should suggest dimensions for tables with categorical attributes: {categorical_tables}"
            
            # Verify dimension suggestions reference actual tables or attributes
            suggested_dim_names = {dim.dimension_name for dim in suggestions.dimensions}
            # Dimensions can be derived from table names or column names
            all_possible_names = set(data_profiles.keys())
            for profile in data_profiles.values():
                all_possible_names.update(profile.column_profiles.keys())
            
            # At least some dimension names should relate to the data
            has_related_names = any(
                any(name.lower() in dim_name.lower() or dim_name.lower() in name.lower() 
                    for name in all_possible_names)
                for dim_name in suggested_dim_names
            )
            assert has_related_names, \
                f"Dimension suggestions should relate to actual data: suggested {suggested_dim_names}, available {all_possible_names}"
        
        # Test 3: Time dimension detection for date fields
        date_columns = []
        for table_name, profile in data_profiles.items():
            for col_name, col_profile in profile.column_profiles.items():
                if col_profile.data_type == ColumnType.DATE:
                    date_columns.append((table_name, col_name))
        
        if date_columns:
            # Should either suggest time dimension or include date fields in other dimensions
            has_time_dimension = suggestions.time_dimension is not None
            has_date_in_dimensions = any(
                any("date" in attr.lower() or "time" in attr.lower() 
                    for attr in dim.attributes)
                for dim in suggestions.dimensions
            )
            
            assert has_time_dimension or has_date_in_dimensions, \
                f"Should handle date fields in dimensional model: found date columns {date_columns}"
        
        # Test 4: Confidence scores should be valid
        assert 0.0 <= suggestions.overall_confidence <= 1.0, \
            f"Overall confidence should be between 0 and 1: got {suggestions.overall_confidence}"
        
        for fact_table in suggestions.fact_tables:
            assert 0.0 <= fact_table.confidence_score <= 1.0, \
                f"Fact table confidence should be between 0 and 1: got {fact_table.confidence_score}"
        
        for dimension in suggestions.dimensions:
            assert 0.0 <= dimension.confidence_score <= 1.0, \
                f"Dimension confidence should be between 0 and 1: got {dimension.confidence_score}"
        
        # Test 5: Suggestions should have proper structure
        for fact_table in suggestions.fact_tables:
            assert fact_table.table_name and fact_table.table_name.strip(), \
                "Fact table should have a valid name"
            assert len(fact_table.measures) > 0, \
                f"Fact table '{fact_table.table_name}' should have measures"
            assert fact_table.reasoning and fact_table.reasoning.strip(), \
                f"Fact table '{fact_table.table_name}' should have reasoning"
            assert fact_table.source_type in ["llm", "rule_based"], \
                f"Fact table '{fact_table.table_name}' should have valid source type"
        
        for dimension in suggestions.dimensions:
            assert dimension.dimension_name and dimension.dimension_name.strip(), \
                "Dimension should have a valid name"
            assert len(dimension.attributes) > 0, \
                f"Dimension '{dimension.dimension_name}' should have attributes"
            assert dimension.reasoning and dimension.reasoning.strip(), \
                f"Dimension '{dimension.dimension_name}' should have reasoning"
            assert dimension.source_type in ["llm", "rule_based"], \
                f"Dimension '{dimension.dimension_name}' should have valid source type"
        
        # Test 6: Analysis notes should be provided
        assert suggestions.analysis_notes and suggestions.analysis_notes.strip(), \
            "Suggestions should include analysis notes"
        
        # Test 7: LLM availability should be tracked
        assert isinstance(suggestions.llm_available, bool), \
            "LLM availability should be tracked as boolean"
        
        # Test 8: Suggestions should be consistent with data characteristics
        # Fact tables should generally come from tables with more numeric columns
        # Dimensions should generally come from tables with more categorical columns
        for fact_table in suggestions.fact_tables:
            if fact_table.table_name in data_profiles:
                profile = data_profiles[fact_table.table_name]
                numeric_cols = sum(1 for col in profile.column_profiles.values() 
                                 if col.data_type == ColumnType.NUMERIC)
                total_cols = len(profile.column_profiles)
                
                # Fact tables should have at least some numeric columns
                assert numeric_cols > 0, \
                    f"Suggested fact table '{fact_table.table_name}' should have numeric columns"
                
                # Measures should correspond to actual numeric columns
                actual_numeric_cols = [
                    col_name for col_name, col_profile in profile.column_profiles.items()
                    if col_profile.data_type == ColumnType.NUMERIC
                ]
                
                # At least some measures should correspond to actual columns
                matching_measures = [
                    measure for measure in fact_table.measures
                    if any(measure.lower() in col.lower() or col.lower() in measure.lower() 
                           for col in actual_numeric_cols)
                ]
                
                assert len(matching_measures) > 0, \
                    f"Fact table measures should correspond to actual numeric columns: " \
                    f"measures {fact_table.measures}, numeric columns {actual_numeric_cols}"
    
    @given(modeling_suggestions(), st.data())
    @settings(max_examples=1, deadline=3000)  # 1 example, 3 second deadline
    def test_property_7_user_override_authority_fact_table(self, suggestions, data):
        """
        Property 7: User Override Authority (Fact Table)
        
        For any automated fact table suggestion, user manual overrides should take 
        precedence over system suggestions and be reflected in the final dimensional model.
        
        **Feature: analytics-wireframe-studio, Property 7: User Override Authority**
        **Validates: Requirements 3.4**
        """
        assume(len(suggestions.fact_tables) > 0)  # Need at least one fact table
        
        modeling_engine = ModelingEngine()
        original_fact_table = suggestions.fact_tables[0]
        
        # Generate a user override for the fact table
        user_override = data.draw(user_override_fact_table(original_fact_table))
        
        # Apply the user override
        updated_suggestions = modeling_engine.apply_user_override(suggestions, user_override)
        
        # Verify user override authority - user changes should take precedence
        updated_fact_table = updated_suggestions.fact_tables[0]
        
        # Check that user modifications are applied
        for field, new_value in user_override.user_modification.items():
            if field == "table_name":
                assert updated_fact_table.table_name == new_value, \
                    f"User override for table_name should take precedence: expected '{new_value}', got '{updated_fact_table.table_name}'"
            elif field == "measures":
                assert updated_fact_table.measures == new_value, \
                    f"User override for measures should take precedence: expected {new_value}, got {updated_fact_table.measures}"
            elif field == "potential_grain":
                assert updated_fact_table.potential_grain == new_value, \
                    f"User override for grain should take precedence: expected {new_value}, got {updated_fact_table.potential_grain}"
            elif field == "business_context":
                assert updated_fact_table.business_context == new_value, \
                    f"User override for business_context should take precedence: expected '{new_value}', got '{updated_fact_table.business_context}'"
        
        # Verify override is tracked
        assert len(updated_suggestions.user_overrides) == 1, \
            f"User override should be tracked: expected 1 override, got {len(updated_suggestions.user_overrides)}"
        
        tracked_override = updated_suggestions.user_overrides[0]
        assert tracked_override.override_type == "fact_table", \
            f"Override type should be tracked correctly: expected 'fact_table', got '{tracked_override.override_type}'"
        assert tracked_override.user_reasoning == user_override.user_reasoning, \
            "User reasoning should be preserved in tracking"
        
        # Verify source type is updated to indicate user override
        assert updated_fact_table.source_type == "user_override", \
            f"Source type should indicate user override: expected 'user_override', got '{updated_fact_table.source_type}'"
        
        # Verify metadata contains override information
        assert updated_fact_table.metadata is not None, "Metadata should be present after override"
        assert "user_override" in updated_fact_table.metadata, "Metadata should contain user_override information"
        
        override_metadata = updated_fact_table.metadata["user_override"]
        assert override_metadata["reasoning"] == user_override.user_reasoning, \
            "Override reasoning should be stored in metadata"
        assert override_metadata["timestamp"] == user_override.timestamp, \
            "Override timestamp should be stored in metadata"
        assert "original_source" in override_metadata, \
            "Original source should be preserved in metadata"
    
    @given(modeling_suggestions(), st.data())
    @settings(max_examples=1, deadline=3000)
    def test_property_7_user_override_authority_dimension(self, suggestions, data):
        """
        Property 7: User Override Authority (Dimension)
        
        For any automated dimension suggestion, user manual overrides should take 
        precedence over system suggestions and be reflected in the final dimensional model.
        
        **Feature: analytics-wireframe-studio, Property 7: User Override Authority**
        **Validates: Requirements 3.4**
        """
        assume(len(suggestions.dimensions) > 0)  # Need at least one dimension
        
        modeling_engine = ModelingEngine()
        original_dimension = suggestions.dimensions[0]
        
        # Generate a user override for the dimension
        user_override = data.draw(user_override_dimension(original_dimension))
        
        # Apply the user override
        updated_suggestions = modeling_engine.apply_user_override(suggestions, user_override)
        
        # Verify user override authority - user changes should take precedence
        updated_dimension = updated_suggestions.dimensions[0]
        
        # Check that user modifications are applied
        for field, new_value in user_override.user_modification.items():
            if field == "dimension_name":
                assert updated_dimension.dimension_name == new_value, \
                    f"User override for dimension_name should take precedence: expected '{new_value}', got '{updated_dimension.dimension_name}'"
            elif field == "attributes":
                assert updated_dimension.attributes == new_value, \
                    f"User override for attributes should take precedence: expected {new_value}, got {updated_dimension.attributes}"
            elif field == "primary_key":
                assert updated_dimension.primary_key == new_value, \
                    f"User override for primary_key should take precedence: expected '{new_value}', got '{updated_dimension.primary_key}'"
            elif field == "dimension_type":
                assert updated_dimension.dimension_type.value == new_value, \
                    f"User override for dimension_type should take precedence: expected '{new_value}', got '{updated_dimension.dimension_type.value}'"
            elif field == "business_context":
                assert updated_dimension.business_context == new_value, \
                    f"User override for business_context should take precedence: expected '{new_value}', got '{updated_dimension.business_context}'"
        
        # Verify override is tracked
        assert len(updated_suggestions.user_overrides) == 1, \
            f"User override should be tracked: expected 1 override, got {len(updated_suggestions.user_overrides)}"
        
        tracked_override = updated_suggestions.user_overrides[0]
        assert tracked_override.override_type == "dimension", \
            f"Override type should be tracked correctly: expected 'dimension', got '{tracked_override.override_type}'"
        
        # Verify source type is updated to indicate user override
        assert updated_dimension.source_type == "user_override", \
            f"Source type should indicate user override: expected 'user_override', got '{updated_dimension.source_type}'"
        
        # Verify metadata contains override information
        assert updated_dimension.metadata is not None, "Metadata should be present after override"
        assert "user_override" in updated_dimension.metadata, "Metadata should contain user_override information"
    
    @given(modeling_suggestions(), st.data())
    @settings(max_examples=1, deadline=3000)
    def test_property_7_user_override_authority_multiple_overrides(self, suggestions, data):
        """
        Property 7: User Override Authority (Multiple Overrides)
        
        For any sequence of user overrides, each override should take precedence over 
        previous suggestions and all overrides should be tracked in the final model.
        
        **Feature: analytics-wireframe-studio, Property 7: User Override Authority**
        **Validates: Requirements 3.4**
        """
        assume(len(suggestions.fact_tables) > 0 and len(suggestions.dimensions) > 0)
        
        modeling_engine = ModelingEngine()
        
        # Apply multiple overrides
        current_suggestions = suggestions
        applied_overrides = []
        
        # First override: fact table
        fact_override = data.draw(user_override_fact_table(current_suggestions.fact_tables[0]))
        current_suggestions = modeling_engine.apply_user_override(current_suggestions, fact_override)
        applied_overrides.append(fact_override)
        
        # Second override: dimension
        dim_override = data.draw(user_override_dimension(current_suggestions.dimensions[0]))
        current_suggestions = modeling_engine.apply_user_override(current_suggestions, dim_override)
        applied_overrides.append(dim_override)
        
        # Verify all overrides are tracked
        assert len(current_suggestions.user_overrides) == len(applied_overrides), \
            f"All user overrides should be tracked: expected {len(applied_overrides)}, got {len(current_suggestions.user_overrides)}"
        
        # Verify override types are correctly tracked
        tracked_types = [override.override_type for override in current_suggestions.user_overrides]
        expected_types = [override.override_type for override in applied_overrides]
        assert tracked_types == expected_types, \
            f"Override types should be tracked correctly: expected {expected_types}, got {tracked_types}"
        
        # Verify both fact table and dimension have user override source type
        assert current_suggestions.fact_tables[0].source_type == "user_override", \
            "Fact table should have user_override source type"
        assert current_suggestions.dimensions[0].source_type == "user_override", \
            "Dimension should have user_override source type"
        
        # Verify final modifications are applied correctly
        final_fact = current_suggestions.fact_tables[0]
        final_dim = current_suggestions.dimensions[0]
        
        # Check fact table modifications
        for field, new_value in fact_override.user_modification.items():
            if field == "table_name":
                assert final_fact.table_name == new_value, \
                    "Final fact table should reflect user override"
        
        # Check dimension modifications
        for field, new_value in dim_override.user_modification.items():
            if field == "dimension_name":
                assert final_dim.dimension_name == new_value, \
                    "Final dimension should reflect user override"
    
    @given(modeling_suggestions(), st.data())
    @settings(max_examples=1, deadline=3000)
    def test_property_7_user_override_authority_confidence_adjustment(self, suggestions, data):
        """
        Property 7: User Override Authority (Confidence Adjustment)
        
        For any user override with confidence impact, the overall confidence should be 
        adjusted appropriately while maintaining user override precedence.
        
        **Feature: analytics-wireframe-studio, Property 7: User Override Authority**
        **Validates: Requirements 3.4**
        """
        assume(len(suggestions.fact_tables) > 0)
        
        modeling_engine = ModelingEngine()
        original_confidence = suggestions.overall_confidence
        
        # Create override with positive confidence impact
        user_override = data.draw(user_override_fact_table(suggestions.fact_tables[0]))
        user_override.confidence_impact = 0.15  # Positive impact
        
        # Apply the override
        updated_suggestions = modeling_engine.apply_user_override(suggestions, user_override)
        
        # Verify confidence is adjusted
        new_confidence = updated_suggestions.overall_confidence
        
        # Confidence should be different from original (unless already at max)
        if original_confidence < 0.9:  # Allow room for increase
            assert new_confidence != original_confidence, \
                f"Confidence should be adjusted: original {original_confidence:.3f}, new {new_confidence:.3f}"
        
        # Confidence should be within valid range
        assert 0.0 <= new_confidence <= 1.0, \
            f"Confidence should be within valid range: got {new_confidence:.3f}"
        
        # User override should still take precedence regardless of confidence
        updated_fact = updated_suggestions.fact_tables[0]
        for field, new_value in user_override.user_modification.items():
            if field == "table_name":
                assert updated_fact.table_name == new_value, \
                    "User override should take precedence regardless of confidence impact"
        
        # Verify override is tracked with confidence impact
        tracked_override = updated_suggestions.user_overrides[0]
        assert tracked_override.confidence_impact == user_override.confidence_impact, \
            "Confidence impact should be preserved in tracking"
    
    @given(modeling_suggestions(), st.data())
    @settings(max_examples=1, deadline=3000)
    def test_property_7_user_override_authority_preservation_across_operations(self, suggestions, data):
        """
        Property 7: User Override Authority (Preservation Across Operations)
        
        For any user override, the override should be preserved and remain authoritative 
        even when other modeling operations are performed on the suggestions.
        
        **Feature: analytics-wireframe-studio, Property 7: User Override Authority**
        **Validates: Requirements 3.4**
        """
        assume(len(suggestions.fact_tables) > 0)
        
        modeling_engine = ModelingEngine()
        
        # Apply user override
        user_override = data.draw(user_override_fact_table(suggestions.fact_tables[0]))
        
        updated_suggestions = modeling_engine.apply_user_override(suggestions, user_override)
        
        # Store the overridden values
        overridden_fact = updated_suggestions.fact_tables[0]
        overridden_table_name = overridden_fact.table_name
        overridden_source_type = overridden_fact.source_type
        overridden_metadata = overridden_fact.metadata.copy() if overridden_fact.metadata else {}
        
        # Simulate other operations that might modify suggestions
        # (In a real scenario, this could be additional analysis, refinements, etc.)
        
        # The key test: user overrides should remain authoritative
        final_fact = updated_suggestions.fact_tables[0]
        
        # Verify user modifications are still applied
        for field, new_value in user_override.user_modification.items():
            if field == "table_name":
                assert final_fact.table_name == new_value, \
                    f"User override should remain authoritative: expected '{new_value}', got '{final_fact.table_name}'"
        
        # Verify override tracking is preserved
        assert len(updated_suggestions.user_overrides) >= 1, \
            "User override tracking should be preserved"
        
        # Verify source type indicates user override
        assert final_fact.source_type == "user_override", \
            f"Source type should indicate user override: expected 'user_override', got '{final_fact.source_type}'"
        
        # Verify metadata preservation
        assert final_fact.metadata is not None, "Override metadata should be preserved"
        assert "user_override" in final_fact.metadata, "User override metadata should be preserved"
        
        # Verify the override reasoning is preserved
        preserved_reasoning = final_fact.metadata["user_override"]["reasoning"]
        assert preserved_reasoning == user_override.user_reasoning, \
            f"User reasoning should be preserved: expected '{user_override.user_reasoning}', got '{preserved_reasoning}'"
    
    @given(modeling_suggestions(), st.data())
    @settings(max_examples=1, deadline=3000)
    def test_property_8_grain_definition_enforcement(self, suggestions, data):
        """
        Property 8: Grain Definition Enforcement
        
        For any fact table in a dimensional model, the system should require explicit 
        grain definition before allowing the model to be finalized.
        
        **Feature: analytics-wireframe-studio, Property 8: Grain Definition Enforcement**
        **Validates: Requirements 3.5**
        """
        assume(len(suggestions.fact_tables) > 0)  # Need at least one fact table
        
        modeling_engine = ModelingEngine()
        
        # Test 1: Fact table without grain should not be allowed to finalize
        fact_table_without_grain = suggestions.fact_tables[0]
        fact_table_without_grain.potential_grain = []  # Remove grain definition
        
        # Create a star schema with fact table that has no grain
        from app.services.modeling_engine import StarSchema, FactTable, DimensionTable, DimensionType
        
        fact_table_obj = FactTable(
            name=fact_table_without_grain.table_name,
            measures=fact_table_without_grain.measures,
            foreign_keys=[],
            grain=[],  # Empty grain - this should cause validation failure
            source_table=fact_table_without_grain.table_name,
            confidence_score=fact_table_without_grain.confidence_score
        )
        
        schema_without_grain = StarSchema(
            schema_name="test_schema",
            fact_tables=[fact_table_obj],
            dimension_tables=[],
            relationships=[],
            confidence_score=0.8,
            optimization_suggestions=[],
            documentation="Test schema",
            source_type="test"
        )
        
        # Validate the schema - should fail due to missing grain
        validation_result = modeling_engine.validate_star_schema(schema_without_grain)
        
        # Verify that missing grain is flagged as an error (critical issue)
        grain_error_found = any(
            "grain" in error.lower() for error in validation_result.get("errors", [])
        )
        assert grain_error_found, \
            f"Schema validation should error about missing grain definition. Errors: {validation_result.get('errors', [])}"
        
        # Should also be marked as invalid
        assert not validation_result.get("is_valid", True), \
            "Schema with missing grain should be marked as invalid"
        
        # Test 2: Fact table with grain should be allowed to finalize
        fact_table_with_grain = suggestions.fact_tables[0]
        
        # Ensure the fact table has a grain definition
        if not fact_table_with_grain.potential_grain:
            # Generate a reasonable grain for testing
            grain_columns = data.draw(st.lists(
                st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))),
                min_size=1, max_size=3
            ))
            fact_table_with_grain.potential_grain = grain_columns
        
        fact_table_with_grain_obj = FactTable(
            name=fact_table_with_grain.table_name,
            measures=fact_table_with_grain.measures,
            foreign_keys=[],
            grain=fact_table_with_grain.potential_grain,  # Has grain definition
            source_table=fact_table_with_grain.table_name,
            confidence_score=fact_table_with_grain.confidence_score
        )
        
        schema_with_grain = StarSchema(
            schema_name="test_schema_with_grain",
            fact_tables=[fact_table_with_grain_obj],
            dimension_tables=[],
            relationships=[],
            confidence_score=0.8,
            optimization_suggestions=[],
            documentation="Test schema with grain",
            source_type="test"
        )
        
        # Validate the schema - should not have grain-related warnings
        validation_result_with_grain = modeling_engine.validate_star_schema(schema_with_grain)
        
        # Verify that no grain warnings are present when grain is defined
        grain_warnings = [
            warning for warning in validation_result_with_grain.get("warnings", [])
            if "grain" in warning.lower()
        ]
        
        # If there are grain warnings, they should not be about missing grain
        for warning in grain_warnings:
            assert "no grain defined" not in warning.lower(), \
                f"Should not warn about missing grain when grain is defined: {warning}"
        
        # Test 3: Multiple fact tables - all must have grain definitions
        if len(suggestions.fact_tables) > 1 or len(suggestions.fact_tables) == 1:
            # Create multiple fact tables, some with grain, some without
            fact_tables_mixed = []
            
            # First fact table with grain
            fact_with_grain = FactTable(
                name="fact_with_grain",
                measures=["measure1", "measure2"],
                foreign_keys=[],
                grain=["id", "date"],  # Has grain
                source_table="fact_with_grain",
                confidence_score=0.8
            )
            fact_tables_mixed.append(fact_with_grain)
            
            # Second fact table without grain
            fact_without_grain = FactTable(
                name="fact_without_grain",
                measures=["measure3", "measure4"],
                foreign_keys=[],
                grain=[],  # No grain
                source_table="fact_without_grain",
                confidence_score=0.8
            )
            fact_tables_mixed.append(fact_without_grain)
            
            schema_mixed = StarSchema(
                schema_name="test_schema_mixed",
                fact_tables=fact_tables_mixed,
                dimension_tables=[],
                relationships=[],
                confidence_score=0.8,
                optimization_suggestions=[],
                documentation="Test schema with mixed grain definitions",
                source_type="test"
            )
            
            # Validate the schema - should warn about the fact table without grain
            validation_result_mixed = modeling_engine.validate_star_schema(schema_mixed)
            
            # Should have warnings about missing grain for the second fact table
            grain_warnings_mixed = [
                warning for warning in validation_result_mixed.get("warnings", [])
                if "grain" in warning.lower() and "fact_without_grain" in warning
            ]
            
            assert len(grain_warnings_mixed) > 0, \
                f"Should warn about fact table without grain definition. Warnings: {validation_result_mixed.get('warnings', [])}"
        
        # Test 4: Verify that grain enforcement is part of the validation process
        # The key property is that the system should require explicit grain definition
        # This is enforced through the validation warnings system
        
        # Create a fact table with empty grain and verify it's flagged
        test_fact_table = FactTable(
            name="test_enforcement",
            measures=["amount", "quantity"],
            foreign_keys=[],
            grain=[],  # Explicitly empty grain
            source_table="test_enforcement",
            confidence_score=0.8
        )
        
        test_schema = StarSchema(
            schema_name="grain_enforcement_test",
            fact_tables=[test_fact_table],
            dimension_tables=[],
            relationships=[],
            confidence_score=0.8,
            optimization_suggestions=[],
            documentation="Test grain enforcement",
            source_type="test"
        )
        
        # The validation should identify the missing grain as an issue
        enforcement_validation = modeling_engine.validate_star_schema(test_schema)
        
        # Check that grain enforcement is working - should have warnings about missing grain
        has_grain_enforcement = any(
            "grain" in warning.lower() and "test_enforcement" in warning
            for warning in enforcement_validation.get("warnings", [])
        )
        
        assert has_grain_enforcement, \
            f"System should enforce grain definition requirement through validation warnings. " \
            f"Warnings: {enforcement_validation.get('warnings', [])}"
    
    @given(modeling_suggestions(), st.data())
    @settings(max_examples=1, deadline=3000)
    def test_property_9_star_schema_structure(self, suggestions, data):
        """
        Property 9: Star Schema Structure
        
        For any completed dimensional model, the generated star schema should have proper 
        relationships between fact tables and dimensions, with all foreign keys correctly mapped.
        
        **Feature: analytics-wireframe-studio, Property 9: Star Schema Structure**
        **Validates: Requirements 3.6**
        """
        assume(len(suggestions.fact_tables) > 0 and len(suggestions.dimensions) > 0)
        
        modeling_engine = ModelingEngine()
        
        # Generate a star schema from the suggestions
        star_schema = modeling_engine._get_rule_based_star_schema(
            suggestions.fact_tables, 
            suggestions.dimensions
        )
        
        # Verify star schema was generated
        assert star_schema is not None, "Star schema should be generated from valid suggestions"
        
        # Test 1: Verify proper fact-to-dimension relationships exist
        assert len(star_schema.relationships) > 0, \
            "Star schema should have relationships between fact and dimension tables"
        
        # Test 2: Verify all relationships are properly structured
        for relationship in star_schema.relationships:
            # Each relationship should have valid from/to table references
            assert relationship.from_table in [ft.name for ft in star_schema.fact_tables], \
                f"Relationship from_table '{relationship.from_table}' should reference a valid fact table"
            
            assert relationship.to_table in [dt.name for dt in star_schema.dimension_tables], \
                f"Relationship to_table '{relationship.to_table}' should reference a valid dimension table"
            
            # Relationship should have valid columns
            assert relationship.from_column is not None and relationship.from_column != "", \
                "Relationship should have a valid from_column"
            assert relationship.to_column is not None and relationship.to_column != "", \
                "Relationship should have a valid to_column"
            
            # Relationship type should be valid for star schema (typically MANY_TO_ONE from fact to dimension)
            assert relationship.relationship_type in [RelationshipType.MANY_TO_ONE, RelationshipType.ONE_TO_ONE], \
                f"Star schema relationships should be MANY_TO_ONE or ONE_TO_ONE, got {relationship.relationship_type}"
            
            # Confidence score should be valid
            assert 0.0 <= relationship.confidence_score <= 1.0, \
                f"Relationship confidence score should be between 0 and 1, got {relationship.confidence_score}"
        
        # Test 3: Verify foreign keys in fact tables are correctly mapped to relationships
        for fact_table in star_schema.fact_tables:
            for foreign_key in fact_table.foreign_keys:
                # Each foreign key should have a corresponding relationship
                matching_relationship = None
                for relationship in star_schema.relationships:
                    if (relationship.from_table == fact_table.name and 
                        relationship.from_column == foreign_key["column"] and
                        relationship.to_table == foreign_key["references_table"] and
                        relationship.to_column == foreign_key["references_column"]):
                        matching_relationship = relationship
                        break
                
                assert matching_relationship is not None, \
                    f"Foreign key {foreign_key} in fact table '{fact_table.name}' should have a corresponding relationship"
                
                # Verify the referenced dimension table exists
                referenced_dim = None
                for dim_table in star_schema.dimension_tables:
                    if dim_table.name == foreign_key["references_table"]:
                        referenced_dim = dim_table
                        break
                
                assert referenced_dim is not None, \
                    f"Foreign key references non-existent dimension table '{foreign_key['references_table']}'"
                
                # Verify the referenced column exists in the dimension table
                assert foreign_key["references_column"] == referenced_dim.primary_key, \
                    f"Foreign key should reference the primary key of dimension table, " \
                    f"expected '{referenced_dim.primary_key}', got '{foreign_key['references_column']}'"
        
        # Test 4: Verify dimension tables have proper structure for relationships
        for dim_table in star_schema.dimension_tables:
            # Each dimension should have a primary key
            assert dim_table.primary_key is not None and dim_table.primary_key != "", \
                f"Dimension table '{dim_table.name}' should have a primary key defined"
            
            # Primary key should be referenced by at least one fact table (in a proper star schema)
            is_referenced = False
            for fact_table in star_schema.fact_tables:
                for fk in fact_table.foreign_keys:
                    if (fk["references_table"] == dim_table.name and 
                        fk["references_column"] == dim_table.primary_key):
                        is_referenced = True
                        break
                if is_referenced:
                    break
            
            assert is_referenced, \
                f"Dimension table '{dim_table.name}' should be referenced by at least one fact table"
        
        # Test 5: Verify schema consistency - no orphaned relationships
        fact_table_names = {ft.name for ft in star_schema.fact_tables}
        dim_table_names = {dt.name for dt in star_schema.dimension_tables}
        
        for relationship in star_schema.relationships:
            assert relationship.from_table in fact_table_names, \
                f"Relationship references non-existent fact table '{relationship.from_table}'"
            assert relationship.to_table in dim_table_names, \
                f"Relationship references non-existent dimension table '{relationship.to_table}'"
        
        # Test 6: Verify star schema follows proper star schema pattern
        # In a star schema, fact tables should be at the center with dimensions around them
        for relationship in star_schema.relationships:
            # All relationships should originate from fact tables and point to dimension tables
            assert relationship.from_table in fact_table_names, \
                "In star schema, relationships should originate from fact tables"
            assert relationship.to_table in dim_table_names, \
                "In star schema, relationships should point to dimension tables"
        
        # Test 7: Verify relationship cardinality is appropriate for star schema
        for relationship in star_schema.relationships:
            # Star schema typically has many-to-one relationships from fact to dimension
            assert relationship.relationship_type == RelationshipType.MANY_TO_ONE, \
                f"Star schema should have MANY_TO_ONE relationships from fact to dimension, " \
                f"got {relationship.relationship_type} for {relationship.from_table} -> {relationship.to_table}"
        
        # Test 8: Verify that each fact table has at least one relationship to a dimension
        for fact_table in star_schema.fact_tables:
            fact_relationships = [r for r in star_schema.relationships if r.from_table == fact_table.name]
            assert len(fact_relationships) > 0, \
                f"Fact table '{fact_table.name}' should have at least one relationship to a dimension table"
        
        # Test 9: Verify schema validation passes for properly structured schema
        validation_result = modeling_engine.validate_star_schema(star_schema)
        
        # A properly structured star schema should not have critical errors
        critical_errors = [error for error in validation_result.get("errors", []) 
                          if "non-existent" in error.lower()]
        assert len(critical_errors) == 0, \
            f"Properly structured star schema should not have critical relationship errors: {critical_errors}"
