import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useWorkflow, WorkflowStep } from '../../contexts/WorkflowContext';
import WorkflowNavigation from './WorkflowNavigation';
import AdaptiveGuidance from './AdaptiveGuidance';
import ErrorBoundary from '../Common/ErrorBoundary';
import { modelingApi } from '../../services/api';

// Import step components
import FileUpload from '../DataSource/FileUpload';
import DatabaseConnection from '../DataSource/DatabaseConnection';
import ConnectionStatus from '../DataSource/ConnectionStatus';
import DataProfileDisplay from '../DataProfiling/DataProfileDisplay';
import DataPreviewTable from '../DataProfiling/DataPreviewTable';
import ProfilingProgress from '../DataProfiling/ProfilingProgress';
import ProfilingInitiator from '../DataProfiling/ProfilingInitiator';
import MetadataEnhancementInitiator from '../MetadataEnhancement/MetadataEnhancementInitiator';
import EnhancedMetadataDisplay from '../MetadataEnhancement/EnhancedMetadataDisplay';
import FactDimensionSuggestions from '../DimensionalModeling/FactDimensionSuggestions';
import SchemaDesigner from '../DimensionalModeling/SchemaDesigner';
import GrainDefinition from '../DimensionalModeling/GrainDefinition';
import StarSchemaVisualization from '../DimensionalModeling/StarSchemaVisualization';
import KPISuggestions from '../KPI/KPISuggestions';
import CustomKPIForm from '../KPI/CustomKPIForm';
import KPIMetadataDisplay from '../KPI/KPIMetadataDisplay';
import SmartChartRenderer from '../Visualization/SmartChartRenderer';
import ChartTypeSelector from '../Visualization/ChartTypeSelector';
import DimensionalFilters from '../Visualization/DimensionalFilters';

interface WorkflowContainerProps {
  className?: string;
}

const WorkflowContainer: React.FC<WorkflowContainerProps> = ({ className = '' }) => {
  const { state, setError, setStep, completeStep, setEnhancedMetadata, setDimensionalModel, setDataSource, setDataProfile } = useWorkflow();
  
  // State for dimensional modeling suggestions
  const [modelingSuggestions, setModelingSuggestions] = useState<any[]>([]);
  const [detectedRelationships, setDetectedRelationships] = useState<any[]>([]);
  const [isLoadingSuggestions, setIsLoadingSuggestions] = useState(false);
  const [suggestionsError, setSuggestionsError] = useState<string>('');
  const [llmAvailable, setLlmAvailable] = useState<boolean>(false);

  // State for auto-profiling after sheet change
  const [autoStartProfiling, setAutoStartProfiling] = useState(false);

  // Reset autoStartProfiling when profile is loaded
  useEffect(() => {
    if (state.dataProfile && autoStartProfiling) {
      setAutoStartProfiling(false);
    }
  }, [state.dataProfile, autoStartProfiling]);

  const loadModelingSuggestions = useCallback(async () => {
    if (!state.dataProfile) return;

    try {
      setIsLoadingSuggestions(true);
      setSuggestionsError('');

      // Transform the frontend data profile format to backend format
      const transformedProfile: any = {
        source_name: state.dataProfile.source_name || 'Unknown',
        row_count: state.dataProfile.row_count || 0,
        column_count: state.dataProfile.column_count || 0,
        column_profiles: {} as Record<string, any>,
        data_quality_score: state.dataProfile.data_quality_score || 0,
        profiling_timestamp: state.dataProfile.profiling_timestamp || new Date().toISOString()
      };

      // Transform columns array to column_profiles dictionary
      if (state.dataProfile.columns && Array.isArray(state.dataProfile.columns)) {
        state.dataProfile.columns.forEach((col: any) => {
          transformedProfile.column_profiles[col.name] = {
            name: col.name,
            data_type: col.data_type || 'categorical',
            null_count: col.null_count || 0,
            null_percentage: col.null_percentage || 0,
            cardinality: {
              unique_count: col.cardinality || 0,
              total_count: transformedProfile.row_count,
              cardinality_ratio: col.cardinality ? col.cardinality / transformedProfile.row_count : 0,
              level: col.cardinality_level || 'medium',
              top_values: []
            },
            sample_values: col.sample_values || []
          };
        });
      }

      // Include enhanced metadata if available
      const preferences: any = {};
      if (state.enhancedMetadata) {
        preferences.enhanced_metadata = {
          dataset_description: state.enhancedMetadata.dataset_description,
          business_domain: state.enhancedMetadata.business_domain,
          column_metadata: state.enhancedMetadata.column_metadata.reduce((acc: any, col: any) => {
            acc[col.name] = {
              display_name: col.display_name,
              description: col.description,
              semantic_type: col.semantic_type,
              business_context: col.business_context,
              business_rules: col.business_rules,
              relationships: col.relationships
            };
            return acc;
          }, {})
        };
      }

      // Call the modeling API with the transformed data profile and enhanced metadata
      const response = await modelingApi.suggestModel(transformedProfile, preferences);

      // Store LLM availability status
      setLlmAvailable(response.llm_available);

      // Store detected relationships from the API response
      if (response.suggestions.relationships && Array.isArray(response.suggestions.relationships)) {
        setDetectedRelationships(response.suggestions.relationships);
        console.log('Detected relationships:', response.suggestions.relationships);
      }

      // Convert the API response to the format expected by FactDimensionSuggestions
      const suggestions = [
        // Convert fact tables to suggestions
        ...response.suggestions.fact_tables.map((ft: any) => ({
          id: `fact_${ft.table_name}`,
          type: 'fact' as const,
          tableName: ft.table_name,
          confidence: ft.confidence_score,
          reasoning: ft.reasoning,
          suggestedColumns: ft.measures || [],
          isAccepted: false,
          isRejected: false
        })),
        // Convert dimensions to suggestions
        ...response.suggestions.dimensions.map((dim: any) => ({
          id: `dim_${dim.dimension_name}`,
          type: 'dimension' as const,
          tableName: dim.dimension_name,
          confidence: dim.confidence_score,
          reasoning: dim.reasoning,
          suggestedColumns: dim.attributes || [],
          isAccepted: false,
          isRejected: false
        }))
      ];

      setModelingSuggestions(suggestions);
    } catch (error: any) {
      console.error('Failed to load modeling suggestions:', error);
      setSuggestionsError('Failed to generate modeling suggestions. Please try again.');
      setError(`Modeling suggestions failed: ${error.message || 'Unknown error'}`);
    } finally {
      setIsLoadingSuggestions(false);
    }
  }, [state.dataProfile, state.enhancedMetadata, setError]);

  // Load modeling suggestions when we have a data profile and are on the modeling step
  useEffect(() => {
    if (state.currentStep === WorkflowStep.DIMENSIONAL_MODELING && 
        state.dataProfile && 
        modelingSuggestions.length === 0 && 
        !isLoadingSuggestions) {
      loadModelingSuggestions();
    }
  }, [state.currentStep, state.dataProfile, modelingSuggestions.length, isLoadingSuggestions, loadModelingSuggestions]);

  const handleAcceptSuggestion = (suggestionId: string) => {
    setModelingSuggestions(prev => 
      prev.map(s => s.id === suggestionId ? { ...s, isAccepted: true, isRejected: false } : s)
    );
  };

  const handleRejectSuggestion = (suggestionId: string) => {
    setModelingSuggestions(prev => 
      prev.map(s => s.id === suggestionId ? { ...s, isRejected: true, isAccepted: false } : s)
    );
  };

  const handleModifySuggestion = (suggestionId: string, modifications: any) => {
    setModelingSuggestions(prev =>
      prev.map(s => s.id === suggestionId ? { ...s, ...modifications } : s)
    );
  };

  // Handle sheet changes from DataProfileDisplay
  const handleDataSourceSheetChange = (updatedDataSource: any) => {
    console.log('Sheet changed in WorkflowContainer, updating data source:', updatedDataSource);
    setDataSource(updatedDataSource);
    // Clear the existing profile to force re-profiling
    setDataProfile(null);
    // Trigger auto-profiling for the new sheet
    setAutoStartProfiling(true);
    console.log('Cleared data profile and will auto-profile the new sheet');
  };

  // Convert accepted suggestions to dimensional model
  const dimensionalModel = useMemo(() => {
    const acceptedSuggestions = modelingSuggestions.filter(s => s.isAccepted);

    const factTables = acceptedSuggestions
      .filter(s => s.type === 'fact')
      .map(s => ({
        name: s.tableName,
        measures: s.suggestedColumns.map((col: string) => ({
          name: col,
          aggregationType: 'sum' as const,
          dataType: 'numeric' as const
        })),
        foreignKeys: [],
        grain: [],
        sourceTable: s.tableName
      }));

    const dimensions = acceptedSuggestions
      .filter(s => s.type === 'dimension')
      .map(s => ({
        name: s.tableName,
        attributes: s.suggestedColumns.map((col: string) => ({
          name: col,
          dataType: 'string' as const,
          isKey: col.toLowerCase().includes('id') || col.toLowerCase().includes('key')
        })),
        primaryKey: s.suggestedColumns.find((col: string) =>
          col.toLowerCase().includes('id') || col.toLowerCase().includes('key')
        ) || s.suggestedColumns[0] || '',
        sourceTable: s.tableName,
        dimensionType: 'standard' as const
      }));

    // Filter relationships to only include those between accepted tables
    const acceptedTableNames = new Set(acceptedSuggestions.map(s => s.tableName));
    const relationships = detectedRelationships.filter(rel =>
      acceptedTableNames.has(rel.from_table) && acceptedTableNames.has(rel.to_table)
    ).map(rel => ({
      fromTable: rel.from_table,
      fromColumn: rel.from_column,
      toTable: rel.to_table,
      toColumn: rel.to_column,
      relationshipType: rel.relationship_type,
      confidenceScore: rel.confidence_score
    }));

    return {
      id: 'current-model',
      name: 'Current Dimensional Model',
      sourceId: state.dataSource?.id || '',
      factTables,
      dimensions,
      relationships
    };
  }, [modelingSuggestions, detectedRelationships, state.dataSource?.id]);

  const renderStepContent = () => {
    switch (state.currentStep) {
      case WorkflowStep.DATA_CONNECTION:
        return (
          <div className="space-y-6">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-gray-900 mb-4">
                Connect Your Data
              </h1>
              <p className="text-lg text-gray-600 max-w-2xl mx-auto">
                Start by connecting to your data sources. Upload CSV/Excel files or connect to databases like PostgreSQL and Snowflake.
              </p>
            </div>

            {/* Adaptive Guidance */}
            <AdaptiveGuidance />

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              <div className="space-y-6">
                <div className="card">
                  <h2 className="text-xl font-semibold text-gray-900 mb-4">
                    Upload Files
                  </h2>
                  <FileUpload />
                </div>
              </div>

              {/* Only show Database Connection if no data source is connected yet */}
              {!state.dataSource && (
                <div className="space-y-6">
                  <div className="card">
                    <h2 className="text-xl font-semibold text-gray-900 mb-4">
                      Connect Database
                    </h2>
                    <DatabaseConnection />
                  </div>
                </div>
              )}
            </div>

            {state.dataSource && (
              <div className="card">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">
                  Connection Status
                </h2>
                <ConnectionStatus dataSource={state.dataSource} />
              </div>
            )}
          </div>
        );

      case WorkflowStep.DATA_PROFILING:
        return (
          <div className="space-y-6">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-gray-900 mb-4">
                Understand Your Data
              </h1>
              <p className="text-lg text-gray-600 max-w-2xl mx-auto">
                Analyze your data characteristics, types, and quality to make informed modeling decisions.
              </p>
            </div>

            {/* Adaptive Guidance */}
            <AdaptiveGuidance />

            {/* Profiling Initiator - Show if we have a data source but no profile yet */}
            {state.dataSource && !state.dataProfile && (
              <ProfilingInitiator
                sourceId={state.dataSource.id}
                sourceName={state.dataSource.name || 'Data Source'}
                autoStart={autoStartProfiling}
              />
            )}

            {state.isLoading && (
              <div className="card text-center">
                <ProfilingProgress steps={[]} />
              </div>
            )}

            {state.dataProfile && (
              <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
                <div className="xl:col-span-2">
                  <div className="card">
                    <h2 className="text-xl font-semibold text-gray-900 mb-4">
                      Data Profile
                    </h2>
                    <DataProfileDisplay
                      profile={state.dataProfile}
                      dataSource={state.dataSource}
                      onSheetChange={handleDataSourceSheetChange}
                    />
                  </div>
                </div>

                <div className="xl:col-span-1">
                  <div className="card">
                    <h2 className="text-xl font-semibold text-gray-900 mb-4">
                      Data Preview
                    </h2>
                    <DataPreviewTable 
                      data={[]} 
                      columns={[]} 
                      isLoading={false}
                    />
                  </div>
                </div>
              </div>
            )}

            {/* Show message if no data source */}
            {!state.dataSource && (
              <div className="card text-center py-12">
                <h3 className="text-lg font-medium text-gray-900 mb-2">
                  No Data Source Connected
                </h3>
                <p className="text-gray-600 mb-4">
                  Please connect a data source first before profiling.
                </p>
                <button
                  onClick={() => setStep(WorkflowStep.DATA_CONNECTION)}
                  className="btn-primary"
                >
                  ← Back to Data Connection
                </button>
              </div>
            )}
          </div>
        );

      case WorkflowStep.METADATA_ENHANCEMENT:
        return (
          <div className="space-y-6">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-gray-900 mb-4">
                Enhance Your Metadata
              </h1>
              <p className="text-lg text-gray-600 max-w-2xl mx-auto">
                Use AI to generate comprehensive column descriptions, semantic types, and business context for better modeling and future analytics.
              </p>
            </div>

            {/* Adaptive Guidance */}
            <AdaptiveGuidance />

            {/* Enhancement Initiator - Show if we have a data profile but no enhanced metadata yet */}
            {state.dataProfile && !state.enhancedMetadata && (
              <MetadataEnhancementInitiator 
                sourceId={state.dataSource?.id || ''}
                profileId={state.dataProfile.id || ''}
                sourceName={state.dataSource?.name || 'Data Source'}
                autoStart={false}
              />
            )}

            {/* Enhanced Metadata Display - Show if we have enhanced metadata */}
            {state.enhancedMetadata && (
              <EnhancedMetadataDisplay 
                enhancedMetadata={state.enhancedMetadata}
                onMetadataUpdate={(updatedMetadata) => {
                  setEnhancedMetadata(updatedMetadata);
                }}
              />
            )}

            {/* Show message if no data profile */}
            {!state.dataProfile && (
              <div className="card text-center py-12">
                <h3 className="text-lg font-medium text-gray-900 mb-2">
                  No Data Profile Available
                </h3>
                <p className="text-gray-600 mb-4">
                  Please complete data profiling first before enhancing metadata.
                </p>
                <button
                  onClick={() => setStep(WorkflowStep.DATA_PROFILING)}
                  className="btn-primary"
                >
                  ← Back to Data Profiling
                </button>
              </div>
            )}
          </div>
        );

      case WorkflowStep.DIMENSIONAL_MODELING:
        return (
          <div className="space-y-6">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-gray-900 mb-4">
                Model Your Data
              </h1>
              <p className="text-lg text-gray-600 max-w-2xl mx-auto">
                Create dimensional models with facts, dimensions, and relationships. 
                {state.enhancedMetadata ? ' Enhanced metadata will improve suggestion quality.' : ' Consider enhancing metadata first for better suggestions.'}
              </p>
            </div>

            {/* Adaptive Guidance */}
            <AdaptiveGuidance />

            <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
              <div className="space-y-6">
                <div className="card">
                  <h2 className="text-xl font-semibold text-gray-900 mb-4">
                    AI Suggestions
                  </h2>
                  {!state.dataProfile ? (
                    <div className="text-center py-8">
                      <p className="text-gray-500">
                        Please complete data profiling first to generate modeling suggestions.
                      </p>
                      <button
                        onClick={() => setStep(WorkflowStep.DATA_PROFILING)}
                        className="mt-4 btn-primary"
                      >
                        ← Back to Data Profiling
                      </button>
                    </div>
                  ) : !state.enhancedMetadata ? (
                    <div className="text-center py-8">
                      <p className="text-gray-500 mb-2">
                        For better modeling suggestions, consider enhancing your metadata first.
                      </p>
                      <p className="text-sm text-gray-400 mb-4">
                        Enhanced metadata provides semantic context that improves AI suggestions.
                      </p>
                      <div className="space-x-3">
                        <button
                          onClick={() => setStep(WorkflowStep.METADATA_ENHANCEMENT)}
                          className="btn-secondary"
                        >
                          ← Enhance Metadata First
                        </button>
                        <button
                          onClick={loadModelingSuggestions}
                          className="btn-primary"
                        >
                          Continue Without Enhancement
                        </button>
                      </div>
                    </div>
                  ) : suggestionsError ? (
                    <div className="text-center py-8">
                      <p className="text-red-600 mb-4">{suggestionsError}</p>
                      <button
                        onClick={loadModelingSuggestions}
                        className="btn-primary"
                      >
                        Retry
                      </button>
                    </div>
                  ) : (
                    <div className="space-y-6">
                      <FactDimensionSuggestions 
                        suggestions={modelingSuggestions}
                        onAcceptSuggestion={handleAcceptSuggestion}
                        onRejectSuggestion={handleRejectSuggestion}
                        onModifySuggestion={handleModifySuggestion}
                        isLoading={isLoadingSuggestions}
                        llmAvailable={llmAvailable}
                      />
                      
                      {/* Next Step Button */}
                      {modelingSuggestions.some(s => s.isAccepted) && (
                        <div className="bg-white border border-gray-200 rounded-lg p-6">
                          <div className="text-center">
                            <h3 className="text-lg font-medium text-gray-900 mb-2">
                              Ready for Next Step
                            </h3>
                            <p className="text-gray-600 mb-4">
                              You've accepted {modelingSuggestions.filter(s => s.isAccepted).length} suggestions. 
                              You can now proceed to define KPIs or view your star schema visualization.
                            </p>
                            <div className="space-x-3">
                              <button
                                onClick={() => {
                                  // Mark dimensional modeling as completed
                                  completeStep(WorkflowStep.DIMENSIONAL_MODELING);
                                  setStep(WorkflowStep.KPI_DEFINITION);
                                }}
                                className="btn-primary"
                              >
                                Continue to KPI Definition →
                              </button>
                              <button
                                onClick={() => {
                                  // Scroll to or highlight the star schema visualization
                                  const schemaElement = document.querySelector('[data-schema-viz]');
                                  if (schemaElement) {
                                    schemaElement.scrollIntoView({ behavior: 'smooth', block: 'center' });
                                  }
                                }}
                                className="btn-secondary"
                              >
                                View Star Schema
                              </button>
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>

                <div className="card">
                  <h2 className="text-xl font-semibold text-gray-900 mb-4">
                    Grain Definition
                  </h2>
                  <GrainDefinition 
                    factTables={[]}
                    onUpdateGrain={() => {}}
                    onValidateGrain={async () => ({ isValid: true, message: '' })}
                    availableColumns={{}}
                  />
                </div>
              </div>

              <div className="space-y-6">
                <div className="card">
                  <h2 className="text-xl font-semibold text-gray-900 mb-4">
                    Schema Designer
                  </h2>
                  <SchemaDesigner 
                    model={dimensionalModel}
                    onUpdateModel={(updatedModel) => {
                      // Update the dimensional model in workflow state
                      setDimensionalModel(updatedModel);
                    }}
                  />
                </div>

                {dimensionalModel.factTables.length > 0 || dimensionalModel.dimensions.length > 0 ? (
                  <div className="card" data-schema-viz>
                    <h2 className="text-xl font-semibold text-gray-900 mb-4">
                      Star Schema
                    </h2>
                    <StarSchemaVisualization model={dimensionalModel} />
                  </div>
                ) : null}
              </div>
            </div>
          </div>
        );

      case WorkflowStep.KPI_DEFINITION:
        return (
          <div className="space-y-6">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-gray-900 mb-4">
                Define Your KPIs
              </h1>
              <p className="text-lg text-gray-600 max-w-2xl mx-auto">
                Identify meaningful metrics and key performance indicators based on your dimensional model.
              </p>
            </div>

            {/* Adaptive Guidance */}
            <AdaptiveGuidance />

            <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
              <div className="space-y-6">
                <div className="card">
                  <h2 className="text-xl font-semibold text-gray-900 mb-4">
                    KPI Suggestions
                  </h2>
                  <KPISuggestions 
                    suggestions={[]}
                    onAcceptSuggestion={() => {}}
                    onRejectSuggestion={() => {}}
                    onCustomizeKPI={() => {}}
                    onCreateCustomKPI={() => {}}
                  />
                </div>

                <div className="card">
                  <h2 className="text-xl font-semibold text-gray-900 mb-4">
                    Custom KPI
                  </h2>
                  <CustomKPIForm 
                    factTables={[]}
                    onSaveKPI={() => {}}
                    onCancel={() => {}}
                    onPreviewSQL={async () => ''}
                  />
                </div>
              </div>

              <div className="xl:col-span-1">
                <div className="card">
                  <h2 className="text-xl font-semibold text-gray-900 mb-4">
                    KPI Overview
                  </h2>
                  <div className="space-y-4">
                    {state.kpis.map((kpi) => (
                      <KPIMetadataDisplay key={kpi.id} kpis={[kpi]} />
                    ))}
                    {state.kpis.length === 0 && (
                      <p className="text-gray-500 text-center py-8">
                        No KPIs defined yet. Use the suggestions or create a custom KPI.
                      </p>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        );

      case WorkflowStep.VISUALIZATION:
        return (
          <div className="space-y-6">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-gray-900 mb-4">
                Preview Your Analytics
              </h1>
              <p className="text-lg text-gray-600 max-w-2xl mx-auto">
                See how your KPIs and data will look in charts and reports before building the full dashboard.
              </p>
            </div>

            {/* Adaptive Guidance */}
            <AdaptiveGuidance />

            <div className="grid grid-cols-1 xl:grid-cols-4 gap-6">
              <div className="xl:col-span-1">
                <div className="card">
                  <h2 className="text-xl font-semibold text-gray-900 mb-4">
                    Chart Options
                  </h2>
                  <ChartTypeSelector 
                    config={{
                      type: 'bar',
                      title: 'Chart',
                      xAxis: '',
                      yAxis: '',
                      groupBy: []
                    }}
                    onConfigChange={() => {}}
                    availableColumns={[]}
                  />
                  
                  <div className="mt-6">
                    <h3 className="text-lg font-medium text-gray-900 mb-3">
                      Filters
                    </h3>
                    <DimensionalFilters 
                      dimensions={[]}
                      activeFilters={[]}
                      onFiltersChange={() => {}}
                    />
                  </div>
                </div>
              </div>

              <div className="xl:col-span-3">
                <div className="card">
                  <h2 className="text-xl font-semibold text-gray-900 mb-4">
                    Visualization Preview
                  </h2>
                  <div className="space-y-4">
                    {state.kpis.map((kpi) => (
                      <SmartChartRenderer 
                        key={kpi.id} 
                        data={[]}
                        config={{
                          type: 'bar',
                          title: 'Chart',
                          xAxis: '',
                          yAxis: '',
                          groupBy: []
                        }}
                      />
                    ))}
                    {state.kpis.length === 0 && (
                      <div className="text-center py-12">
                        <p className="text-gray-500 text-lg">
                          No KPIs to visualize. Please define KPIs in the previous step.
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        );

      default:
        return (
          <div className="text-center py-12">
            <p className="text-gray-500 text-lg">
              Unknown workflow step: {state.currentStep}
            </p>
          </div>
        );
    }
  };

  return (
    <div className={`workflow-container ${className}`}>
      <div className="min-h-screen bg-gray-50">
        <div className="flex">
          {/* Sidebar Navigation */}
          <div className="w-80 bg-white shadow-lg">
            <div className="p-6">
              <WorkflowNavigation />
            </div>
          </div>

          {/* Main Content */}
          <div className="flex-1">
            <div className="p-8">
              <ErrorBoundary
                fallback={
                  <div className="card text-center">
                    <h2 className="text-xl font-semibold text-red-600 mb-4">
                      Something went wrong
                    </h2>
                    <p className="text-gray-600 mb-4">
                      An error occurred while rendering this step. Please try refreshing the page.
                    </p>
                    <button
                      onClick={() => window.location.reload()}
                      className="btn-primary"
                    >
                      Refresh Page
                    </button>
                  </div>
                }
                onError={(error) => {
                  console.error('Workflow step error:', error);
                  setError(`Error in ${state.currentStep}: ${error.message}`);
                }}
              >
                {state.isLoading && (
                  <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
                    <div className="bg-white rounded-lg p-6">
                      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto" />
                      <p className="text-gray-600 mt-4 text-center">
                        Processing your request...
                      </p>
                    </div>
                  </div>
                )}

                {renderStepContent()}
              </ErrorBoundary>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default WorkflowContainer;