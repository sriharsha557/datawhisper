// Common type definitions for the Analytics Wireframe Studio

export interface DataSource {
  id: string;
  name: string;
  type?: 'csv' | 'excel' | 'postgres' | 'snowflake'; // Optional for backward compatibility
  source_type?: string; // API response field
  file_type?: string; // API response field
  database_type?: string; // API response field
  createdAt?: string; // Frontend format
  created_at?: string; // API response format
  status: 'connected' | 'connecting' | 'error' | 'ready'; // Added 'ready' for file uploads
  sheets?: string[]; // Available sheets for Excel files
  active_sheet?: string; // Currently active sheet
  preview_data?: any[]; // Preview data (first 10 rows)
  row_count?: number; // Total number of rows
  column_count?: number; // Total number of columns
}

export interface ColumnProfile {
  name: string;
  dataType: 'numeric' | 'categorical' | 'date' | 'text';
  cardinality: number;
  nullPercentage: number;
  uniqueValues?: any[];
}

export interface DataProfile {
  id?: string;
  source_id?: string;
  sourceId?: string; // Keep for backward compatibility
  source_name?: string;
  row_count?: number;
  rowCount?: number; // Keep for backward compatibility
  column_count?: number;
  columns?: any[]; // Backend returns columns array
  columnProfiles?: Record<string, ColumnProfile>; // Keep for backward compatibility
  data_quality_score?: number;
  dataQualityScore?: number; // Keep for backward compatibility
  profiling_timestamp?: string;
  profilingTimestamp?: string; // Keep for backward compatibility
  status?: string;
}

export interface DimensionalModel {
  id: string;
  name: string;
  sourceId: string;
  factTables: FactTable[];
  dimensions: Dimension[];
  relationships: Relationship[];
}

export interface FactTable {
  name: string;
  measures: Measure[];
  foreignKeys: string[];
  grain: string[];
  sourceTable: string;
}

export interface Dimension {
  name: string;
  attributes: Attribute[];
  primaryKey: string;
  sourceTable: string;
  dimensionType: 'standard' | 'time' | 'slowly_changing';
}

export interface Measure {
  name: string;
  dataType: string;
  aggregationType: 'sum' | 'count' | 'avg' | 'min' | 'max';
}

export interface Attribute {
  name: string;
  dataType: string;
  isKey: boolean;
}

export interface Relationship {
  fromTable: string;
  toTable: string;
  fromColumn: string;
  toColumn: string;
  relationshipType: 'one_to_many' | 'many_to_one';
}

export interface KPI {
  id: string;
  name: string;
  description: string;
  calculation: string;
  factTable: string;
  measures: string[];
  filters?: Record<string, any>;
}

export interface ChartConfig {
  type: 'table' | 'bar' | 'line' | 'pie';
  title: string;
  xAxis?: string;
  yAxis?: string;
  groupBy?: string[];
}