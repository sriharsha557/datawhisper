import React, { useState } from 'react';
import {
  ChartBarIcon,
  CalendarIcon,
  HashtagIcon,
  DocumentTextIcon,
  ExclamationTriangleIcon,
  TableCellsIcon,
  ChevronDownIcon
} from '@heroicons/react/24/outline';
import { dataSourcesApi } from '../../services/api';

// Define interfaces that match the actual API response
interface ColumnProfileResponse {
  name: string;
  data_type: string;
  null_percentage: number;
  null_count: number;
  cardinality: number;
  cardinality_level: string;
  sample_values: any[];
  statistics?: Record<string, any>;
}

interface DataProfileResponse {
  id: string;
  source_id: string;
  source_name: string;
  row_count: number;
  column_count: number;
  columns: ColumnProfileResponse[];
  data_quality_score: number;
  profiling_timestamp: string;
  status: string;
}

interface DataProfileDisplayProps {
  profile: DataProfileResponse | any; // Allow any for flexibility
  isLoading?: boolean;
  dataSource?: any; // Optional data source to show sheet information
  onSheetChange?: (newDataSource: any) => void; // Callback when sheet is changed
}

const DataProfileDisplay: React.FC<DataProfileDisplayProps> = ({
  profile,
  isLoading = false,
  dataSource,
  onSheetChange
}) => {
  const [selectedSheet, setSelectedSheet] = useState(dataSource?.active_sheet || '');
  const [isChangingSheet, setIsChangingSheet] = useState(false);
  const [sheetChangeError, setSheetChangeError] = useState('');
  const getTypeIcon = (dataType: string) => {
    switch (dataType) {
      case 'numeric':
        return <HashtagIcon className="h-5 w-5 text-blue-500" />;
      case 'categorical':
        return <ChartBarIcon className="h-5 w-5 text-green-500" />;
      case 'date':
        return <CalendarIcon className="h-5 w-5 text-purple-500" />;
      case 'text':
        return <DocumentTextIcon className="h-5 w-5 text-gray-500" />;
      default:
        return <DocumentTextIcon className="h-5 w-5 text-gray-500" />;
    }
  };

  const getTypeColor = (dataType: string) => {
    switch (dataType) {
      case 'numeric':
        return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'categorical':
        return 'bg-green-100 text-green-800 border-green-200';
      case 'date':
        return 'bg-purple-100 text-purple-800 border-purple-200';
      case 'text':
        return 'bg-gray-100 text-gray-800 border-gray-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getCardinalityLevel = (cardinality: number, rowCount: number) => {
    const ratio = cardinality / rowCount;
    if (ratio > 0.8) return { level: 'High', color: 'text-red-600' };
    if (ratio > 0.3) return { level: 'Medium', color: 'text-yellow-600' };
    return { level: 'Low', color: 'text-green-600' };
  };

  const getQualityColor = (score: number) => {
    if (score >= 0.8) return 'text-green-600';
    if (score >= 0.6) return 'text-yellow-600';
    return 'text-red-600';
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
  };

  const handleSheetChange = async (sheetName: string) => {
    if (sheetName === selectedSheet || !dataSource) return;

    setIsChangingSheet(true);
    setSheetChangeError('');

    try {
      const response = await dataSourcesApi.changeSheet(dataSource.id, sheetName);
      setSelectedSheet(sheetName);

      if (onSheetChange) {
        onSheetChange(response);
      }
    } catch (err: any) {
      setSheetChangeError(`Failed to change sheet: ${err.message}`);
    } finally {
      setIsChangingSheet(false);
    }
  };

  // Add null check for profile
  if (!profile) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="text-center text-gray-500">
          No profile data available
        </div>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="animate-pulse space-y-4">
        <div className="h-6 bg-gray-200 rounded w-1/4"></div>
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-20 bg-gray-200 rounded"></div>
          ))}
        </div>
      </div>
    );
  }

  // Use the columns array directly from the API response, with fallback for different formats
  const columns = profile.columns || [];
  const rowCount = profile.row_count || profile.rowCount || 0;
  const dataQualityScore = profile.data_quality_score !== undefined ? profile.data_quality_score : (profile.dataQualityScore || 0);
  const profilingTimestamp = profile.profiling_timestamp || profile.profilingTimestamp || new Date().toISOString();

  return (
    <div className="space-y-6">
      {/* Sheet Information (for Excel files with multiple sheets) */}
      {dataSource && dataSource.sheets && dataSource.sheets.length > 1 && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <TableCellsIcon className="h-6 w-6 text-blue-600 mt-1" />
            <div className="flex-1">
              <div className="flex items-center justify-between mb-2">
                <div>
                  <h4 className="text-sm font-semibold text-blue-900">
                    Multi-Sheet Excel File
                  </h4>
                  <p className="text-xs text-blue-700 mt-1">
                    This file contains {dataSource.sheets.length} sheets. Switch sheets to profile different data.
                  </p>
                </div>
                <div className="relative">
                  <select
                    value={selectedSheet}
                    onChange={(e) => handleSheetChange(e.target.value)}
                    disabled={isChangingSheet}
                    className="appearance-none bg-white border border-blue-300 rounded-lg px-4 py-2 pr-10 text-sm font-medium text-gray-900 hover:border-blue-400 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed min-w-[150px]"
                  >
                    {dataSource.sheets.map((sheet: string) => (
                      <option key={sheet} value={sheet}>
                        {sheet}
                      </option>
                    ))}
                  </select>
                  <ChevronDownIcon className="absolute right-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-500 pointer-events-none" />
                </div>
              </div>

              {sheetChangeError && (
                <div className="mt-2 p-2 bg-red-50 border border-red-200 rounded text-xs text-red-800">
                  {sheetChangeError}
                </div>
              )}

              {isChangingSheet && (
                <div className="mt-2 p-2 bg-white border border-blue-200 rounded text-xs text-blue-800 flex items-center gap-2">
                  <div className="animate-spin rounded-full h-3 w-3 border-b-2 border-blue-600"></div>
                  <span>Switching to sheet and re-profiling...</span>
                </div>
              )}

              <div className="mt-2">
                <p className="text-xs text-blue-600 font-medium mb-1">Available sheets:</p>
                <div className="flex flex-wrap gap-1">
                  {dataSource.sheets.map((sheet: string) => (
                    <span
                      key={sheet}
                      className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
                        sheet === dataSource.active_sheet
                          ? 'bg-blue-600 text-white'
                          : 'bg-white text-blue-800 border border-blue-300'
                      }`}
                    >
                      {sheet}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Profile Summary */}
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Data Profile Summary</h3>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900">{rowCount.toLocaleString()}</div>
            <div className="text-sm text-gray-500">Total Rows</div>
          </div>

          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900">{columns.length}</div>
            <div className="text-sm text-gray-500">Columns</div>
          </div>

          <div className="text-center">
            <div className={`text-2xl font-bold ${getQualityColor(dataQualityScore / 100)}`}>
              {Math.round(dataQualityScore)}%
            </div>
            <div className="text-sm text-gray-500">Data Quality</div>
          </div>

          <div className="text-center">
            <div className="text-sm text-gray-900 font-medium">
              {formatDate(profilingTimestamp)}
            </div>
            <div className="text-sm text-gray-500">Analyzed</div>
          </div>
        </div>
      </div>

      {/* Column Profiles */}
      <div className="bg-white border border-gray-200 rounded-lg">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-medium text-gray-900">Column Analysis</h3>
          <p className="text-sm text-gray-500 mt-1">
            Detailed analysis of each column including data types, cardinality, and quality metrics
          </p>
        </div>

        <div className="divide-y divide-gray-200">
          {columns.map((columnProfile: any) => {
            const cardinalityInfo = getCardinalityLevel(columnProfile.cardinality, rowCount);
            
            return (
              <div key={columnProfile.name} className="p-6">
                <div className="flex items-start justify-between">
                  <div className="flex items-start space-x-3">
                    {getTypeIcon(columnProfile.data_type)}
                    <div>
                      <h4 className="text-sm font-medium text-gray-900">{columnProfile.name}</h4>
                      <div className="flex items-center space-x-2 mt-1">
                        <span className={`
                          inline-flex items-center px-2 py-1 rounded-md text-xs font-medium border
                          ${getTypeColor(columnProfile.data_type)}
                        `}>
                          {columnProfile.data_type}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="text-right space-y-1">
                    <div className="text-sm text-gray-900">
                      <span className="font-medium">Cardinality:</span>{' '}
                      <span className={cardinalityInfo.color}>
                        {columnProfile.cardinality.toLocaleString()} ({cardinalityInfo.level})
                      </span>
                    </div>
                    <div className="text-sm text-gray-900">
                      <span className="font-medium">Null:</span>{' '}
                      <span className={columnProfile.null_percentage > 20 ? 'text-red-600' : 'text-green-600'}>
                        {Math.round(columnProfile.null_percentage)}%
                      </span>
                    </div>
                  </div>
                </div>

                {/* Null percentage warning */}
                {columnProfile.null_percentage > 50 && (
                  <div className="mt-3 p-2 bg-yellow-50 border border-yellow-200 rounded-md">
                    <div className="flex">
                      <ExclamationTriangleIcon className="h-4 w-4 text-yellow-400 mt-0.5" />
                      <div className="ml-2">
                        <p className="text-xs text-yellow-800">
                          High null percentage ({Math.round(columnProfile.null_percentage)}%) 
                          may affect data quality and modeling accuracy.
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Sample values for categorical columns */}
                {columnProfile.data_type === 'categorical' && columnProfile.sample_values && columnProfile.sample_values.length > 0 && (
                  <div className="mt-3">
                    <p className="text-xs text-gray-500 mb-2">Sample values:</p>
                    <div className="flex flex-wrap gap-1">
                      {columnProfile.sample_values.slice(0, 5).map((value: any, index: number) => (
                        <span
                          key={index}
                          className="inline-flex items-center px-2 py-1 rounded text-xs bg-gray-100 text-gray-700"
                        >
                          {String(value)}
                        </span>
                      ))}
                      {columnProfile.sample_values.length > 5 && (
                        <span className="inline-flex items-center px-2 py-1 rounded text-xs bg-gray-100 text-gray-500">
                          +{columnProfile.sample_values.length - 5} more
                        </span>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Data Type Distribution */}
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Data Type Distribution</h3>
        
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {['numeric', 'categorical', 'date', 'text'].map(type => {
            const count = columns.filter((profile: any) => profile.data_type === type).length;
            const percentage = columns.length > 0 ? Math.round((count / columns.length) * 100) : 0;
            
            return (
              <div key={type} className="text-center">
                <div className="flex items-center justify-center mb-2">
                  {getTypeIcon(type)}
                </div>
                <div className="text-lg font-bold text-gray-900">{count}</div>
                <div className="text-sm text-gray-500 capitalize">{type}</div>
                <div className="text-xs text-gray-400">({percentage}%)</div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

export default DataProfileDisplay;