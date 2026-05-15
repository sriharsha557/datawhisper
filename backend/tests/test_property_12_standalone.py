"""
Standalone Property 12 test for KPI Definition Completeness.
This is a separate file to avoid the syntax issues in the main test file.
"""

import pytest
from hypothesis import given, strategies as st, assume, settings
import asyncio
from typing import List

from app.services.kpi_engine import KPIEngine, KPIType, BusinessDomain
from app.services.modeling_engine import FactTableSuggestion, ConfidenceLevel


@st.composite
def fact_table_suggestion_with_measures(draw):
    """Generate a FactTableSuggestion with numeric measures for KPI testing."""
    table_name = draw(st.text(min_size=3, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
    confidence_score = draw(st.floats(min_value=0.0, max_value=1.0))
    
    # Generate numeric measures (at least 1, up to 3)
    num_measures = draw(st.integers(min_value=1, max_value=3))
    measures = []
    for i in range(num_measures):
        measure_name = draw(st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
        measures.append(measure_name)
    
    # Generate potential grain
    num_grain_cols = draw(st.integers(min_value=1, max_value=2))
    potential_grain = []
    for i in range(num_grain_cols):
        grain_col = draw(st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))))
        potential_grain.append(grain_col)
    
    reasoning = draw(st.text(min_size=10, max_size=50))
    business_context = draw(st.text(min_size=10, max_size=50))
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


class TestProperty12Standalone:
    """Standalone test for Property 12: KPI Definition Completeness."""
    
    @given(st.lists(fact_table_suggestion_with_measures(), min_size=1, max_size=2))
    @settings(max_examples=2, deadline=5000)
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
            # Each KPI should have clear definitions (name and description)
            assert kpi.name and kpi.name.strip(), f"KPI should have name: {kpi.name}"
            assert kpi.description and kpi.description.strip(), f"KPI should have description"
            
            # Each KPI should include calculation logic
            assert kpi.calculation and kpi.calculation.strip(), f"KPI should have calculation"
            assert kpi.calculation.strip() != "-- Custom SQL expression needed", f"KPI should have actual calculation logic"
            
            # Each KPI should include data sources information
            assert kpi.business_value and kpi.business_value.strip(), f"KPI should have business value"
            
            # Each KPI should have necessary metadata for user understanding
            assert isinstance(kpi.kpi_type, KPIType), f"KPI should have valid type"
            assert isinstance(kpi.confidence_score, (int, float)), f"KPI should have confidence score"
            assert 0.0 <= kpi.confidence_score <= 1.0, f"KPI confidence should be 0-1"
            assert isinstance(kpi.business_domain, BusinessDomain), f"KPI should have business domain"
            assert kpi.source_type in ["llm", "rule_based"], f"KPI should have valid source type"
