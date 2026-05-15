import axios, { AxiosError } from 'axios';
import { 
  DataSource, 
  DataProfile, 
  KPI, 
  ChartConfig 
} from '../types';
import { sessionService } from './sessionService';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for adding authentication token
api.interceptors.request.use(
  async (config) => {
    try {
      // Add JWT token to Authorization header if available
      const token = sessionService.getAccessToken();
      if (token) {
        config.headers['Authorization'] = `Bearer ${token}`;
        console.log('Added JWT token to request');
      } else {
        console.warn('No JWT token available for request');
      }
    } catch (error) {
      console.error('Failed to add authentication token:', error);
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for handling common errors
api.interceptors.response.use(
  (response) => {
    return response;
  },
  async (error: AxiosError) => {
    if (error.response?.status === 401) {
      // Handle unauthorized access - token might be expired
      console.error('Unauthorized access - token may be expired');
      // Don't automatically clear auth here, let the auth context handle it
    } else if (error.response?.status && error.response.status >= 500) {
      // Handle server errors
      console.error('Server error:', error.response?.data);
    }
    return Promise.reject(error);
  }
);

// Error handling utility
export const handleApiError = (error: AxiosError): string => {
  if (error.response?.data) {
    const errorData = error.response.data as any;
    
    // Handle the ErrorResponse structure from backend
    if (errorData.error && typeof errorData.error === 'string') {
      return errorData.error;
    }
    
    // Handle FastAPI validation errors
    if (errorData.detail) {
      if (typeof errorData.detail === 'string') {
        return errorData.detail;
      }
      if (errorData.detail.error) {
        return errorData.detail.error;
      }
      if (Array.isArray(errorData.detail)) {
        // Handle validation errors array
        return errorData.detail.map((err: any) => err.msg || err.message || 'Validation error').join(', ');
      }
    }
    
    // Fallback to any string representation
    if (typeof errorData === 'string') {
      return errorData;
    }
  }
  
  return error.message || 'An unexpected error occurred';
};

// Data Sources API
export const dataSourcesApi = {
  // Upload file
  uploadFile: async (file: File, name?: string): Promise<DataSource> => {
    const formData = new FormData();
    formData.append('file', file);
    if (name) {
      formData.append('name', name);
    }
    
    const response = await api.post('/data-sources/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  // Connect to database
  connectDatabase: async (connectionData: {
    database_type: string;
    host?: string;
    port?: number;
    account?: string;
    username: string;
    password: string;
    database: string;
    schema?: string;
    warehouse?: string;
    name: string;
  }): Promise<DataSource> => {
    const response = await api.post('/data-sources/connect', connectionData);
    return response.data;
  },

  // List tables from database
  listTables: async (sourceId: string): Promise<{
    tables: Array<{
      name: string;
      schema?: string;
      row_count?: number;
      column_count?: number;
    }>;
    total_count: number;
    database_type: string;
  }> => {
    const response = await api.get(`/data-sources/${sourceId}/tables`);
    return response.data;
  },

  // Get data source info
  getDataSource: async (sourceId: string): Promise<DataSource> => {
    const response = await api.get(`/data-sources/${sourceId}`);
    return response.data;
  },

  // Change active sheet for Excel files
  changeSheet: async (sourceId: string, sheetName: string): Promise<DataSource> => {
    const response = await api.post(`/data-sources/${sourceId}/change-sheet`, null, {
      params: { sheet_name: sheetName }
    });
    return response.data;
  },

  // Get data preview
  getPreview: async (sourceId: string, limit: number = 100): Promise<{
    source_id: string;
    source_name: string;
    active_sheet?: string;
    sheets?: string[];
    total_rows: number;
    total_columns: number;
    preview_rows: number;
    columns: string[];
    data: any[];
  }> => {
    const response = await api.get(`/data-sources/${sourceId}/preview`, {
      params: { limit }
    });
    return response.data;
  },

  // List all data sources
  listDataSources: async (): Promise<DataSource[]> => {
    const response = await api.get('/data-sources/');
    return response.data;
  },

  // Delete data source
  deleteDataSource: async (sourceId: string): Promise<void> => {
    await api.delete(`/data-sources/${sourceId}`);
  },
};

// Data Profiling API
export const profilingApi = {
  // Analyze data profile
  analyzeProfile: async (sourceId: string, name?: string): Promise<DataProfile> => {
    const response = await api.post('/profiling/analyze', {
      source_id: sourceId,
      name,
    });
    return response.data;
  },

  // Get data preview
  getPreview: async (sourceId: string, limit: number = 100): Promise<{
    id: string;
    source_id: string;
    row_count: number;
    column_count: number;
    columns: string[];
    rows: Array<Record<string, any>>;
    total_rows_in_source: number;
    preview_timestamp: string;
  }> => {
    const response = await api.get(`/profiling/${sourceId}/preview?limit=${limit}`);
    return response.data;
  },

  // Get existing profile
  getProfile: async (sourceId: string): Promise<DataProfile> => {
    const response = await api.get(`/profiling/${sourceId}`);
    return response.data;
  },
};

// Dimensional Modeling API
export const modelingApi = {
  // Generate modeling suggestions
  suggestModel: async (dataProfile: any, preferences?: any): Promise<{
    suggestions: {
      fact_tables: Array<{
        table_name: string;
        confidence_score: number;
        confidence_level: string;
        reasoning: string;
        measures: string[];
        potential_grain: string[];
        business_context: string;
        source_type: string;
      }>;
      dimensions: Array<{
        dimension_name: string;
        confidence_score: number;
        confidence_level: string;
        reasoning: string;
        attributes: string[];
        primary_key: string;
        dimension_type: string;
        business_context: string;
        source_type: string;
      }>;
      time_dimension?: {
        primary_date_column: string;
        confidence_score: number;
        confidence_level: string;
        reasoning: string;
        hierarchies: string[];
        additional_attributes: string[];
        recommended_granularity: string;
        source_type: string;
      };
      relationships?: Array<{
        from_table: string;
        from_column: string;
        to_table: string;
        to_column: string;
        relationship_type: string;
        confidence_score: number;
        reasoning: string;
      }>;
    };
    overall_confidence: number;
    llm_available: boolean;
    analysis_notes: string;
    suggestion_count: number;
  }> => {
    const response = await api.post('/modeling/suggest', {
      data_profile: dataProfile,
      preferences: preferences || {},
    });
    return response.data;
  },

  // Generate star schema
  generateSchema: async (
    factTables: any[],
    dimensions: any[],
    schemaName: string,
    optimizationLevel: string = 'standard'
  ): Promise<{
    schema_id: string;
    schema: any;
    validation_results: any;
    optimization_applied: boolean;
    generation_method: string;
  }> => {
    const response = await api.post('/modeling/generate-schema', {
      fact_tables: factTables,
      dimensions: dimensions,
      schema_name: schemaName,
      optimization_level: optimizationLevel,
    });
    return response.data;
  },

  // Get schema by ID
  getSchema: async (schemaId: string): Promise<{
    schema_id: string;
    schema: any;
    metadata: any;
    created_at: string;
    updated_at: string;
  }> => {
    const response = await api.get(`/modeling/${schemaId}/schema`);
    return response.data;
  },

  // Apply user override
  applyOverride: async (
    overrideType: string,
    originalSuggestion: any,
    userModification: any,
    userReasoning: string,
    confidenceImpact: number = 0.1
  ): Promise<{
    success: boolean;
    message: string;
    updated_suggestions?: any;
    new_confidence?: number;
  }> => {
    const response = await api.post('/modeling/apply-override', {
      override_type: overrideType,
      original_suggestion: originalSuggestion,
      user_modification: userModification,
      user_reasoning: userReasoning,
      confidence_impact: confidenceImpact,
    });
    return response.data;
  },

  // Validate grain definition
  validateGrain: async (
    factTableName: string,
    proposedGrain: string[]
  ): Promise<{
    is_valid: boolean;
    confidence_score: number;
    validation_errors: string[];
    validation_warnings: string[];
    reasoning: string;
    suggested_improvements: string[];
  }> => {
    const response = await api.post('/modeling/validate-grain', {
      fact_table_name: factTableName,
      proposed_grain: proposedGrain,
    });
    return response.data;
  },

  // Get schema refinement suggestions
  suggestRefinements: async (
    schemaName: string,
    factTables: any[],
    dimensionTables: any[],
    relationships: any[] = []
  ): Promise<{
    suggestions: Array<{
      refinement_type: string;
      target_element: string;
      suggestion: string;
      reasoning: string;
      confidence_score: number;
      implementation_steps: string[];
    }>;
    total_suggestions: number;
  }> => {
    const response = await api.post('/modeling/suggest-refinements', {
      schema_name: schemaName,
      fact_tables: factTables,
      dimension_tables: dimensionTables,
      relationships: relationships,
    });
    return response.data;
  },

  // Explain modeling decisions
  explainDecisions: async (
    decisionType: string = 'complete_model',
    context: any = {}
  ): Promise<{
    explanation: string;
    explanation_length: number;
    generated_by: string;
  }> => {
    const response = await api.post('/modeling/explain-decisions', {
      decision_type: decisionType,
      context: context,
    });
    return response.data;
  },
};

// KPI Management API
export const kpiApi = {
  // Suggest KPIs
  suggestKPIs: async (factTableId: string, context?: any): Promise<{
    suggestions: Array<{
      name: string;
      description: string;
      calculation: string;
      confidence_score: number;
      business_context: string;
      measures_used: string[];
      aggregation_type: string;
    }>;
    total_suggestions: number;
    llm_available: boolean;
  }> => {
    const response = await api.post('/kpis/suggest', {
      fact_table_id: factTableId,
      context: context || {},
    });
    return response.data;
  },

  // Define custom KPI
  defineKPI: async (kpiDefinition: {
    name: string;
    description: string;
    calculation: string;
    fact_table: string;
    measures: string[];
    filters?: Record<string, any>;
  }): Promise<KPI> => {
    const response = await api.post('/kpis/define', kpiDefinition);
    return response.data;
  },

  // Get KPI SQL
  getKPISQL: async (kpiId: string): Promise<{
    kpi_id: string;
    sql_query: string;
    explanation: string;
    optimization_notes: string[];
    generated_by: string;
  }> => {
    const response = await api.get(`/kpis/${kpiId}/sql`);
    return response.data;
  },

  // Calculate KPI
  calculateKPI: async (kpiId: string, filters?: Record<string, any>): Promise<{
    kpi_id: string;
    result: any;
    calculation_time: number;
    row_count: number;
    cached: boolean;
  }> => {
    const response = await api.post(`/kpis/${kpiId}/calculate`, {
      filters: filters || {},
    });
    return response.data;
  },

  // Get KPI results
  getKPIResults: async (kpiId: string): Promise<{
    kpi_id: string;
    results: any;
    last_calculated: string;
    cache_status: string;
  }> => {
    const response = await api.get(`/kpis/${kpiId}/results`);
    return response.data;
  },
};

// Visualization API
export const visualizationApi = {
  // Suggest visualizations
  suggestVisualizations: async (
    kpiId: string,
    dataCharacteristics?: any
  ): Promise<{
    suggestions: Array<{
      chart_type: string;
      confidence_score: number;
      reasoning: string;
      configuration: any;
      preview_data: any;
    }>;
    total_suggestions: number;
    llm_available: boolean;
  }> => {
    const response = await api.post('/visualizations/suggest', {
      kpi_id: kpiId,
      data_characteristics: dataCharacteristics || {},
    });
    return response.data;
  },

  // Render visualization
  renderVisualization: async (
    kpiId: string,
    chartConfig: ChartConfig,
    filters?: Record<string, any>
  ): Promise<{
    visualization_id: string;
    chart_data: any;
    chart_config: ChartConfig;
    render_time: number;
  }> => {
    const response = await api.post('/visualizations/render', {
      kpi_id: kpiId,
      chart_config: chartConfig,
      filters: filters || {},
    });
    return response.data;
  },

  // Apply filters
  applyFilters: async (
    visualizationId: string,
    filters: Record<string, any>
  ): Promise<{
    visualization_id: string;
    updated_data: any;
    filter_summary: any;
  }> => {
    const response = await api.post('/visualizations/filter', {
      visualization_id: visualizationId,
      filters: filters,
    });
    return response.data;
  },
};

// Metadata Enhancement API
export const metadataApi = {
  // Enhance data profile with LLM-generated metadata
  enhanceMetadata: async (sourceId: string, profileId: string, contextHints?: any): Promise<{
    id: string;
    source_id: string;
    profile_id: string;
    source_name: string;
    column_metadata: Array<{
      name: string;
      display_name: string;
      description: string;
      semantic_type: string;
      business_context: string;
      data_type: string;
      is_nullable: boolean;
      is_unique: boolean;
      business_rules: string[];
      relationships: string[];
      examples: string[];
      quality_score: number;
      quality_issues: string[];
      quality_recommendations: string[];
      completeness: number;
      confidence_score: number;
      generated_by: string;
      generation_timestamp: string;
    }>;
    dataset_description: string;
    business_domain: string;
    suggested_use_cases: string[];
    data_lineage_hints: string[];
    enhancement_timestamp: string;
    llm_available: boolean;
    overall_confidence: number;
    status: string;
  }> => {
    const response = await api.post('/metadata/enhance', {
      source_id: sourceId,
      profile_id: profileId,
      context_hints: contextHints || {},
      force_regenerate: false
    });
    return response.data;
  },

  // Get enhanced metadata
  getEnhancedMetadata: async (profileId: string): Promise<{
    id: string;
    source_id: string;
    profile_id: string;
    source_name: string;
    column_metadata: Array<any>;
    dataset_description: string;
    business_domain: string;
    suggested_use_cases: string[];
    data_lineage_hints: string[];
    enhancement_timestamp: string;
    llm_available: boolean;
    overall_confidence: number;
    status: string;
  }> => {
    const response = await api.get(`/metadata/${profileId}`);
    return response.data;
  },

  // Update column metadata
  updateColumnMetadata: async (profileId: string, columnName: string, updates: {
    display_name?: string;
    description?: string;
    semantic_type?: string;
    business_context?: string;
    business_rules?: string[];
  }): Promise<any> => {
    const response = await api.put(`/metadata/${profileId}/column/${columnName}`, {
      column_name: columnName,
      ...updates
    });
    return response.data;
  },

  // Get metadata insights
  getMetadataInsights: async (profileId: string): Promise<{
    summary: {
      total_columns: number;
      average_quality_score: number;
      average_confidence_score: number;
      llm_available: boolean;
      overall_confidence: number;
    };
    semantic_type_distribution: Record<string, number>;
    business_context_distribution: Record<string, number>;
    generation_method_distribution: Record<string, number>;
    dataset_insights: {
      description: string;
      business_domain: string;
      suggested_use_cases: string[];
      data_lineage_hints: string[];
    };
  }> => {
    const response = await api.get(`/metadata/${profileId}/insights`);
    return response.data;
  },

  // Delete enhanced metadata
  deleteEnhancedMetadata: async (profileId: string): Promise<void> => {
    await api.delete(`/metadata/${profileId}`);
  },
};

// Health Check API
export const healthApi = {
  checkHealth: async (): Promise<{
    status: string;
    service: string;
    version: string;
  }> => {
    const response = await api.get('/health');
    return response.data;
  },
};

export default api;

// Export session service for direct access if needed
export { sessionService };