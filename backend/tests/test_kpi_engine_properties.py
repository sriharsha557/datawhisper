"""
Property-based tests for KPIEngine.

These tests validate universal properties that should hold across all valid inputs
using Hypothesis for property-based testing.
"""

import pytest
from hypothesis import given, strategies as st, assume, settings
import pandas as pd
import numpy as np
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any

from app.services.kpi_engine import (
    KPIEngine,
    KPISuggestion,
    KPICollection,
    KPIType,
    BusinessDomain,
    KPIDefinition,
    CustomKPIRequest,
    KPIBinding
)
from app.services.modeling_engine import (
    FactTableSuggestion,
    DimensionSuggestion,
    ConfidenceLevel,
    DimensionType
)


# Strategies for generating test data
@st.composite
def fact_table_suggestion_with_measures(draw):
    """Generate a FactTableSuggestion with numeric measures for KPI testing."""
    table_name = draw(st.text(min_size=3, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
    confidence_score = draw(st.floats(min_value=0.0, max_value=1.0))
    
    # Generate numeric measures (at least 1, up to 5)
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
def dimension_suggestion_for_kpi(draw):
    """Generate a DimensionSuggestion for KPI testing."""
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


class TestKPIEngineProperties:
    """Property-based tests for KPIEngine LLM KPI suggestion completeness."""
    
    @given(st.lists(fact_table_suggestion_with_measures(), min_size=1, max_size=2),
           st.lists(dimension_suggestion_for_kpi(), min_size=0, max_size=2))
    @settings(max_examples=1, deadline=3000)  # 5 examples, 10 second deadline
    def test_property_10_llm_kpi_suggestion_completeness(self, fact_tables, dimensions):
        """
        Property 10: LLM KPI Suggestion Completeness
        
        For any fact table with numeric measures, the system should suggest basic KPIs 
        (count, sum, average) for all applicable numeric columns.
        
        **Feature: analytics-wireframe-studio, Property 10: LLM KPI Suggestion Completeness**
        **Validates: Requirements 4.1**
        """
        assume(len(fact_tables) > 0)  # Need at least one fact table
        assume(all(len(ft.measures) > 0 for ft in fact_tables))  # All fact tables must have measures
        
        kpi_engine = KPIEngine()
        
        # Generate KPI suggestions for the fact tables and dimensions (run async method synchronously)
        kpi_collection = asyncio.run(kpi_engine.suggest_kpis(fact_tables, dimensions))
        
        # Verify that KPI collection was generated
        assert kpi_collection is not None, "KPI collection should be generated for valid fact tables"
        
        # Verify that basic KPIs are suggested for each fact table with numeric measures
        all_suggested_kpis = kpi_collection.basic_kpis + kpi_collection.advanced_kpis
        
        # Test 1: Count KPI should be suggested for each fact table
        for fact_table in fact_tables:
            count_kpis = [
                kpi for kpi in all_suggested_kpis 
                if kpi.kpi_type == KPIType.COUNT and 
                (fact_table.table_name.lower() in kpi.name.lower() or kpi.calculation == "COUNT(*)")
            ]
            assert len(count_kpis) > 0, \
                f"Count KPI should be suggested for fact table '{fact_table.table_name}'"
        
        # Test 2: Sum KPI should be suggested for each numeric measure
        for fact_table in fact_tables:
            for measure in fact_table.measures:
                sum_kpis = [
                    kpi for kpi in all_suggested_kpis 
                    if kpi.kpi_type == KPIType.SUM and 
                    (measure.lower() in kpi.name.lower() or 
                     measure in kpi.measures_used or
                     f"SUM({measure})" in kpi.calculation)
                ]
                assert len(sum_kpis) > 0, \
                    f"Sum KPI should be suggested for numeric measure '{measure}' in fact table '{fact_table.table_name}'"
        
        # Test 3: Average KPI should be suggested for each numeric measure
        for fact_table in fact_tables:
            for measure in fact_table.measures:
                avg_kpis = [
                    kpi for kpi in all_suggested_kpis 
                    if kpi.kpi_type == KPIType.AVERAGE and 
                    (measure.lower() in kpi.name.lower() or 
                     measure in kpi.measures_used or
                     f"AVG({measure})" in kpi.calculation)
                ]
                assert len(avg_kpis) > 0, \
                    f"Average KPI should be suggested for numeric measure '{measure}' in fact table '{fact_table.table_name}'"
        
        # Test 4: Verify completeness - all basic KPI types should be represented
        suggested_kpi_types = {kpi.kpi_type for kpi in all_suggested_kpis}
        basic_kpi_types = {KPIType.COUNT, KPIType.SUM, KPIType.AVERAGE}
        
        assert basic_kpi_types.issubset(suggested_kpi_types), \
            f"All basic KPI types should be suggested: expected {basic_kpi_types}, got {suggested_kpi_types}"
        
        # Test 5: Verify that each suggested KPI has proper structure
        for kpi in all_suggested_kpis:
            # KPI should have a name
            assert kpi.name is not None and kpi.name.strip() != "", \
                f"KPI should have a non-empty name: got '{kpi.name}'"
            
            # KPI should have a description
            assert kpi.description is not None and kpi.description.strip() != "", \
                f"KPI '{kpi.name}' should have a non-empty description"
            
            # KPI should have a calculation
            assert kpi.calculation is not None and kpi.calculation.strip() != "", \
                f"KPI '{kpi.name}' should have a non-empty calculation"
            
            # KPI should have a business value explanation
            assert kpi.business_value is not None and kpi.business_value.strip() != "", \
                f"KPI '{kpi.name}' should have a non-empty business value explanation"
            
            # KPI should have a valid confidence score
            assert 0.0 <= kpi.confidence_score <= 1.0, \
                f"KPI '{kpi.name}' should have a confidence score between 0 and 1: got {kpi.confidence_score}"
            
            # KPI should have a valid business domain
            assert isinstance(kpi.business_domain, BusinessDomain), \
                f"KPI '{kpi.name}' should have a valid business domain: got {kpi.business_domain}"
            
            # KPI should have a valid source type
            assert kpi.source_type in ["llm", "rule_based"], \
                f"KPI '{kpi.name}' should have a valid source type: got '{kpi.source_type}'"
        
        # Test 6: Verify that measures are properly used in KPI suggestions
        all_fact_measures = []
        for fact_table in fact_tables:
            all_fact_measures.extend(fact_table.measures)
        
        # For non-count KPIs, at least one measure should be used
        non_count_kpis = [kpi for kpi in all_suggested_kpis if kpi.kpi_type != KPIType.COUNT]
        for kpi in non_count_kpis:
            # Either measures_used should be populated, or the calculation should reference a measure
            has_measures = len(kpi.measures_used) > 0
            calculation_references_measure = any(
                measure in kpi.calculation for measure in all_fact_measures
            )
            
            assert has_measures or calculation_references_measure, \
                f"Non-count KPI '{kpi.name}' should reference at least one measure. " \
                f"Measures used: {kpi.measures_used}, Calculation: {kpi.calculation}"
        
        # Test 7: Verify that KPI collection metadata is properly populated
        assert kpi_collection.model_name is not None and kpi_collection.model_name.strip() != "", \
            "KPI collection should have a model name"
        
        assert isinstance(kpi_collection.business_domain, BusinessDomain), \
            f"KPI collection should have a valid business domain: got {kpi_collection.business_domain}"
        
        assert 0.0 <= kpi_collection.overall_confidence <= 1.0, \
            f"KPI collection should have a valid overall confidence: got {kpi_collection.overall_confidence}"
        
        assert kpi_collection.generation_notes is not None and kpi_collection.generation_notes.strip() != "", \
            "KPI collection should have generation notes"
        
        assert isinstance(kpi_collection.llm_available, bool), \
            f"KPI collection should indicate LLM availability: got {kpi_collection.llm_available}"
        
        # Test 8: Verify minimum number of KPIs based on input
        total_measures = sum(len(ft.measures) for ft in fact_tables)
        total_fact_tables = len(fact_tables)
        
        # Minimum expected KPIs:
        # - 1 count KPI per fact table
        # - 1 sum KPI per measure
        # - 1 average KPI per measure
        minimum_expected_kpis = total_fact_tables + (2 * total_measures)
        
        total_suggested_kpis = len(all_suggested_kpis)
        assert total_suggested_kpis >= minimum_expected_kpis, \
            f"Should suggest at least {minimum_expected_kpis} basic KPIs " \
            f"({total_fact_tables} count + {total_measures} sum + {total_measures} average), " \
            f"but got {total_suggested_kpis} KPIs"
        
        # Test 9: Verify that KPIs are properly categorized
        basic_kpi_count = len(kpi_collection.basic_kpis)
        advanced_kpi_count = len(kpi_collection.advanced_kpis)
        
        # Basic KPIs should include count, sum, and average
        basic_types_in_basic = {kpi.kpi_type for kpi in kpi_collection.basic_kpis}
        expected_basic_types = {KPIType.COUNT, KPIType.SUM, KPIType.AVERAGE}
        
        assert expected_basic_types.issubset(basic_types_in_basic), \
            f"Basic KPIs should include count, sum, and average types: " \
            f"expected {expected_basic_types}, got {basic_types_in_basic}"
        
        # Test 10: Verify deduplication works properly
        # Check that there are no duplicate KPIs based on name and calculation
        kpi_signatures = set()
        for kpi in all_suggested_kpis:
            signature = (kpi.name.lower(), kpi.calculation.lower())
            assert signature not in kpi_signatures, \
                f"Duplicate KPI found: '{kpi.name}' with calculation '{kpi.calculation}'"
            kpi_signatures.add(signature)
    
    @given(st.lists(fact_table_suggestion_with_measures(), min_size=1, max_size=2),
           st.lists(dimension_suggestion_for_kpi(), min_size=0, max_size=2))
    @settings(max_examples=1, deadline=3000)  # 5 examples, 10 second deadline
    def test_property_11_kpi_binding_integrity(self, fact_tables, dimensions):
        """
        Property 11: KPI Binding Integrity
        
        For any defined KPI, it should be correctly bound to its source fact table and measures, 
        with the binding preserved through model changes.
        
        **Feature: analytics-wireframe-studio, Property 11: KPI Binding Integrity**
        **Validates: Requirements 4.2, 4.3**
        """
        assume(len(fact_tables) > 0)  # Need at least one fact table
        assume(all(len(ft.measures) > 0 for ft in fact_tables))  # All fact tables must have measures
        
        kpi_engine = KPIEngine()
        
        # Generate KPI suggestions for the fact tables and dimensions
        kpi_collection = asyncio.run(kpi_engine.suggest_kpis(fact_tables, dimensions))
        
        # Verify that KPI collection was generated
        assert kpi_collection is not None, "KPI collection should be generated for valid fact tables"
        
        all_suggested_kpis = kpi_collection.basic_kpis + kpi_collection.advanced_kpis
        assume(len(all_suggested_kpis) > 0)  # Need at least one KPI to test binding
        
        # Test 1: Each KPI should be bindable to at least one fact table
        for kpi in all_suggested_kpis:
            binding_found = False
            best_binding = None
            best_confidence = 0.0
            
            for fact_table in fact_tables:
                binding = kpi_engine.bind_kpi_to_fact_table(kpi, fact_table, dimensions)
                
                # Verify binding structure is complete
                assert binding is not None, f"Binding should be created for KPI '{kpi.name}' and fact table '{fact_table.table_name}'"
                assert binding.kpi_name == kpi.name, f"Binding should preserve KPI name: expected '{kpi.name}', got '{binding.kpi_name}'"
                assert binding.fact_table == fact_table.table_name, f"Binding should reference correct fact table: expected '{fact_table.table_name}', got '{binding.fact_table}'"
                
                # Verify binding confidence is valid
                assert 0.0 <= binding.binding_confidence <= 1.0, \
                    f"Binding confidence should be between 0 and 1: got {binding.binding_confidence}"
                
                # Verify semantic validation structure
                assert isinstance(binding.semantic_validation, dict), \
                    f"Semantic validation should be a dictionary for KPI '{kpi.name}'"
                
                required_validation_keys = ["measure_matches", "dimension_matches", "grain_compatible", "missing_measures", "missing_dimensions"]
                for key in required_validation_keys:
                    assert key in binding.semantic_validation, \
                        f"Semantic validation should contain '{key}' for KPI '{kpi.name}'"
                
                # Track best binding for this KPI
                if binding.binding_confidence > best_confidence:
                    best_confidence = binding.binding_confidence
                    best_binding = binding
                    binding_found = True
            
            assert binding_found, f"KPI '{kpi.name}' should be bindable to at least one fact table"
            assert best_binding is not None, f"Best binding should be found for KPI '{kpi.name}'"
        
        # Test 2: KPIs with measures should have measure bindings
        for kpi in all_suggested_kpis:
            if kpi.measures_used:  # KPI uses measures
                for fact_table in fact_tables:
                    binding = kpi_engine.bind_kpi_to_fact_table(kpi, fact_table, dimensions)
                    
                    # Check if any measures can be bound
                    bindable_measures = []
                    for kpi_measure in kpi.measures_used:
                        for fact_measure in fact_table.measures:
                            # Simple similarity check - if measures are similar, they should be bindable
                            if (kpi_measure.lower() in fact_measure.lower() or 
                                fact_measure.lower() in kpi_measure.lower() or
                                kpi_measure.lower() == fact_measure.lower()):
                                bindable_measures.append(kpi_measure)
                                break
                    
                    # If measures are bindable, they should appear in measure_bindings
                    for bindable_measure in bindable_measures:
                        if bindable_measure in binding.measure_bindings:
                            bound_fact_measure = binding.measure_bindings[bindable_measure]
                            assert bound_fact_measure in fact_table.measures, \
                                f"Bound measure '{bound_fact_measure}' should exist in fact table '{fact_table.table_name}' measures: {fact_table.measures}"
        
        # Test 3: KPIs with dimensions should have dimension bindings when possible
        for kpi in all_suggested_kpis:
            if kpi.dimensions_used and dimensions:  # KPI uses dimensions and dimensions are available
                for fact_table in fact_tables:
                    binding = kpi_engine.bind_kpi_to_fact_table(kpi, fact_table, dimensions)
                    
                    # Check if any dimensions can be bound
                    bindable_dimensions = []
                    for kpi_dimension in kpi.dimensions_used:
                        for dimension in dimensions:
                            # Check dimension name similarity
                            if (kpi_dimension.lower() in dimension.dimension_name.lower() or 
                                dimension.dimension_name.lower() in kpi_dimension.lower() or
                                kpi_dimension.lower() == dimension.dimension_name.lower()):
                                bindable_dimensions.append(kpi_dimension)
                                break
                            # Check dimension attributes similarity
                            for attr in dimension.attributes:
                                if (kpi_dimension.lower() in attr.lower() or 
                                    attr.lower() in kpi_dimension.lower() or
                                    kpi_dimension.lower() == attr.lower()):
                                    bindable_dimensions.append(kpi_dimension)
                                    break
                    
                    # If dimensions are bindable, they should appear in dimension_bindings
                    for bindable_dimension in bindable_dimensions:
                        if bindable_dimension in binding.dimension_bindings:
                            bound_dimension = binding.dimension_bindings[bindable_dimension]
                            dimension_names = [d.dimension_name for d in dimensions]
                            assert bound_dimension in dimension_names, \
                                f"Bound dimension '{bound_dimension}' should exist in available dimensions: {dimension_names}"
        
        # Test 4: Binding consistency - same KPI should produce same binding for same fact table
        if len(all_suggested_kpis) > 0 and len(fact_tables) > 0:
            test_kpi = all_suggested_kpis[0]
            test_fact_table = fact_tables[0]
            
            # Create binding twice
            binding1 = kpi_engine.bind_kpi_to_fact_table(test_kpi, test_fact_table, dimensions)
            binding2 = kpi_engine.bind_kpi_to_fact_table(test_kpi, test_fact_table, dimensions)
            
            # Bindings should be identical
            assert binding1.kpi_name == binding2.kpi_name, "Binding KPI name should be consistent"
            assert binding1.fact_table == binding2.fact_table, "Binding fact table should be consistent"
            assert binding1.measure_bindings == binding2.measure_bindings, "Measure bindings should be consistent"
            assert binding1.dimension_bindings == binding2.dimension_bindings, "Dimension bindings should be consistent"
            assert binding1.grain_compatibility == binding2.grain_compatibility, "Grain compatibility should be consistent"
            assert binding1.binding_confidence == binding2.binding_confidence, "Binding confidence should be consistent"
            assert binding1.semantic_validation == binding2.semantic_validation, "Semantic validation should be consistent"
        
        # Test 5: Grain compatibility validation
        for kpi in all_suggested_kpis:
            for fact_table in fact_tables:
                binding = kpi_engine.bind_kpi_to_fact_table(kpi, fact_table, dimensions)
                
                # If KPI has dimensions, check grain compatibility logic
                if kpi.dimensions_used:
                    kpi_grain_elements = set(kpi.dimensions_used)
                    fact_grain_elements = set(fact_table.potential_grain)
                    
                    # Grain compatibility should be True if KPI dimensions are subset of fact grain
                    expected_compatibility = kpi_grain_elements.issubset(fact_grain_elements)
                    assert binding.grain_compatibility == expected_compatibility, \
                        f"Grain compatibility should be {expected_compatibility} for KPI '{kpi.name}' " \
                        f"with dimensions {kpi.dimensions_used} and fact grain {fact_table.potential_grain}"
                else:
                    # KPIs without dimensions should always be grain compatible
                    assert binding.grain_compatibility == True, \
                        f"KPI '{kpi.name}' without dimensions should be grain compatible"
        
        # Test 6: Binding confidence calculation
        for kpi in all_suggested_kpis:
            for fact_table in fact_tables:
                binding = kpi_engine.bind_kpi_to_fact_table(kpi, fact_table, dimensions)
                
                # Calculate expected confidence components
                expected_measure_confidence = len(binding.measure_bindings) / max(len(kpi.measures_used), 1)
                expected_dimension_confidence = (len(binding.dimension_bindings) / max(len(kpi.dimensions_used), 1) 
                                               if kpi.dimensions_used else 1.0)
                expected_grain_confidence = 1.0 if binding.grain_compatibility else 0.5
                
                expected_binding_confidence = (expected_measure_confidence + expected_dimension_confidence + expected_grain_confidence) / 3
                
                # Allow small floating point differences
                assert abs(binding.binding_confidence - expected_binding_confidence) < 0.001, \
                    f"Binding confidence calculation incorrect for KPI '{kpi.name}': " \
                    f"expected {expected_binding_confidence}, got {binding.binding_confidence}"
        
        # Test 7: Semantic validation completeness
        for kpi in all_suggested_kpis:
            for fact_table in fact_tables:
                binding = kpi_engine.bind_kpi_to_fact_table(kpi, fact_table, dimensions)
                
                # Verify semantic validation counts
                assert binding.semantic_validation["measure_matches"] == len(binding.measure_bindings), \
                    f"Measure matches count should equal measure bindings count for KPI '{kpi.name}'"
                
                assert binding.semantic_validation["dimension_matches"] == len(binding.dimension_bindings), \
                    f"Dimension matches count should equal dimension bindings count for KPI '{kpi.name}'"
                
                assert binding.semantic_validation["grain_compatible"] == binding.grain_compatibility, \
                    f"Grain compatible flag should match binding grain compatibility for KPI '{kpi.name}'"
                
                # Verify missing measures list
                expected_missing_measures = [m for m in kpi.measures_used if m not in binding.measure_bindings]
                assert binding.semantic_validation["missing_measures"] == expected_missing_measures, \
                    f"Missing measures list incorrect for KPI '{kpi.name}': " \
                    f"expected {expected_missing_measures}, got {binding.semantic_validation['missing_measures']}"
                
                # Verify missing dimensions list
                expected_missing_dimensions = [d for d in kpi.dimensions_used if d not in binding.dimension_bindings]
                assert binding.semantic_validation["missing_dimensions"] == expected_missing_dimensions, \
                    f"Missing dimensions list incorrect for KPI '{kpi.name}': " \
                    f"expected {expected_missing_dimensions}, got {binding.semantic_validation['missing_dimensions']}"
    
    @given(st.lists(fact_table_suggestion_with_measures(), min_size=1, max_size=2))
    @settings(max_examples=1, deadline=3000)
    def test_property_12_kpi_definition_completeness(self, fact_tables):
        """
        Property 12: KPI Definition Completeness
        
        For any displayed KPI, the definition should include calculation logic, data sources, 
        and all necessary metadata for user understanding.
        
        **Feature: analytics-wireframe-studio, Property 12: KPI Definition Completeness**
        **Validates: Requirements 4.4**
        """
        assume(len(fact_tables) > 0)
        assume(all(len(ft.measures) > 0 for ft in fact_tables))
        
        kpi_engine = KPIEngine()
        kpi_collection = asyncio.run(kpi_engine.suggest_kpis(fact_tables, []))
        
        assert kpi_collection is not None, "KPI collection should be generated"
        all_kpis = kpi_collection.basic_kpis + kpi_collection.advanced_kpis
        assume(len(all_kpis) > 0)
        
        # Test basic completeness requirements from requirement 4.4
        for kpi in all_kpis:
            assert kpi.name and kpi.name.strip(), f"KPI should have name: {kpi.name}"
            assert kpi.description and kpi.description.strip(), f"KPI should have description"
            assert kpi.calculation and kpi.calculation.strip(), f"KPI should have calculation"
            assert kpi.business_value and kpi.business_value.strip(), f"KPI should have business value"
    
    @given(st.lists(fact_table_suggestion_with_measures(), min_size=1, max_size=2))
    @settings(max_examples=1, deadline=3000)
    def test_property_12_kpi_definition_completeness(self, fact_tables):
        """
        Property 12: KPI Definition Completeness
        
        For any displayed KPI, the definition should include calculation logic, data sources, 
        and all necessary metadata for user understanding.
        
        **Feature: analytics-wireframe-studio, Property 12: KPI Definition Completeness**
        **Validates: Requirements 4.4**
        """
        assume(len(fact_tables) > 0)
        assume(all(len(ft.measures) > 0 for ft in fact_tables))
        
        kpi_engine = KPIEngine()
        kpi_collection = asyncio.run(kpi_engine.suggest_kpis(fact_tables, []))
        
        assert kpi_collection is not None, "KPI collection should be generated"
        all_kpis = kpi_collection.basic_kpis + kpi_collection.advanced_kpis
        assume(len(all_kpis) > 0)
        
        # Test basic completeness requirements from requirement 4.4
        for kpi in all_kpis:
            assert kpi.name and kpi.name.strip(), f"KPI should have name: {kpi.name}"
            assert kpi.description and kpi.description.strip(), f"KPI should have description"
            assert kpi.calculation and kpi.calculation.strip(), f"KPI should have calculation"
            assert kpi.business_value and kpi.business_value.strip(), f"KPI should have business value"
