import React, { useState } from 'react';
import { 
  ChartBarIcon, 
  CodeBracketIcon, 
  InformationCircleIcon,
  EyeIcon,
  EyeSlashIcon,
  DocumentDuplicateIcon,
  PencilIcon,
  TrashIcon
} from '@heroicons/react/24/outline';
import { KPI } from '../../types';

interface KPIMetadataDisplayProps {
  kpis: KPI[];
  onEditKPI?: (kpiId: string) => void;
  onDeleteKPI?: (kpiId: string) => void;
  onCalculateKPI?: (kpiId: string) => void;
  onViewSQL?: (kpiId: string) => Promise<string>;
  isLoading?: boolean;
}

const KPIMetadataDisplay: React.FC<KPIMetadataDisplayProps> = ({
  kpis,
  onEditKPI,
  onDeleteKPI,
  onCalculateKPI,
  onViewSQL,
  isLoading = false
}) => {
  const [expandedKPI, setExpandedKPI] = useState<string | null>(null);
  const [sqlQueries, setSqlQueries] = useState<Record<string, string>>({});
  const [loadingSql, setLoadingSql] = useState<Record<string, boolean>>({});

  const handleViewSQL = async (kpiId: string) => {
    if (sqlQueries[kpiId]) {
      // Toggle off if already showing
      const updated = { ...sqlQueries };
      delete updated[kpiId];
      setSqlQueries(updated);
      return;
    }

    if (!onViewSQL) return;

    setLoadingSql({ ...loadingSql, [kpiId]: true });
    
    try {
      const sql = await onViewSQL(kpiId);
      setSqlQueries({ ...sqlQueries, [kpiId]: sql });
    } catch (error) {
      console.error('Failed to fetch SQL:', error);
    } finally {
      setLoadingSql({ ...loadingSql, [kpiId]: false });
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
  };

  const formatFilters = (filters?: Record<string, any>) => {
    if (!filters || Object.keys(filters).length === 0) {
      return 'None';
    }
    
    return Object.entries(filters)
      .map(([key, value]) => `${key}: ${value}`)
      .join(', ');
  };

  if (isLoading) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-gray-200 rounded w-1/4"></div>
          {[...Array(3)].map((_, i) => (
            <div key={i} className="border border-gray-200 rounded-lg p-4">
              <div className="h-4 bg-gray-200 rounded w-1/2 mb-2"></div>
              <div className="h-3 bg-gray-200 rounded w-3/4"></div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (kpis.length === 0) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-8 text-center">
        <ChartBarIcon className="mx-auto h-12 w-12 text-gray-400" />
        <h3 className="mt-2 text-sm font-medium text-gray-900">No KPIs Defined</h3>
        <p className="mt-1 text-sm text-gray-500">
          Create your first KPI to start analyzing your data.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-medium text-gray-900">KPI Definitions</h3>
            <p className="text-sm text-gray-500 mt-1">
              Manage and view details for all defined KPIs including calculation logic and metadata.
            </p>
          </div>
          
          <div className="text-right">
            <div className="text-2xl font-bold text-gray-900">{kpis.length}</div>
            <div className="text-sm text-gray-500">Total KPIs</div>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="space-y-4">
        {kpis.map((kpi) => (
          <div key={kpi.id} className="bg-white border border-gray-200 rounded-lg">
            <div className="p-6">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center space-x-2 mb-2">
                    <ChartBarIcon className="h-5 w-5 text-blue-500" />
                    <h4 className="text-lg font-medium text-gray-900">{kpi.name}</h4>
                  </div>
                  
                  {kpi.description && (
                    <p className="text-sm text-gray-600 mb-3">{kpi.description}</p>
                  )}
                  
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                      <span className="font-medium text-gray-700">Fact Table:</span>
                      <div className="text-gray-900">{kpi.factTable}</div>
                    </div>
                    
                    <div>
                      <span className="font-medium text-gray-700">Measures:</span>
                      <div className="text-gray-900">
                        {kpi.measures.length > 0 ? kpi.measures.join(', ') : 'None specified'}
                      </div>
                    </div>
                    
                    <div>
                      <span className="font-medium text-gray-700">Filters:</span>
                      <div className="text-gray-900">{formatFilters(kpi.filters)}</div>
                    </div>
                    
                    <div>
                      <span className="font-medium text-gray-700">Status:</span>
                      <div className="text-green-600 font-medium">Active</div>
                    </div>
                  </div>
                </div>

                <div className="flex items-center space-x-2 ml-4">
                  {onCalculateKPI && (
                    <button
                      onClick={() => onCalculateKPI(kpi.id)}
                      className="px-3 py-1 text-sm text-blue-600 hover:bg-blue-100 rounded transition-colors"
                    >
                      Calculate
                    </button>
                  )}
                  
                  {onViewSQL && (
                    <button
                      onClick={() => handleViewSQL(kpi.id)}
                      disabled={loadingSql[kpi.id]}
                      className="p-2 text-gray-600 hover:bg-gray-100 rounded transition-colors"
                      title={sqlQueries[kpi.id] ? 'Hide SQL' : 'View SQL'}
                    >
                      {loadingSql[kpi.id] ? (
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-gray-600"></div>
                      ) : sqlQueries[kpi.id] ? (
                        <EyeSlashIcon className="h-4 w-4" />
                      ) : (
                        <EyeIcon className="h-4 w-4" />
                      )}
                    </button>
                  )}
                  
                  {onEditKPI && (
                    <button
                      onClick={() => onEditKPI(kpi.id)}
                      className="p-2 text-gray-600 hover:bg-gray-100 rounded transition-colors"
                      title="Edit KPI"
                    >
                      <PencilIcon className="h-4 w-4" />
                    </button>
                  )}
                  
                  {onDeleteKPI && (
                    <button
                      onClick={() => onDeleteKPI(kpi.id)}
                      className="p-2 text-red-600 hover:bg-red-100 rounded transition-colors"
                      title="Delete KPI"
                    >
                      <TrashIcon className="h-4 w-4" />
                    </button>
                  )}
                  
                  <button
                    onClick={() => setExpandedKPI(expandedKPI === kpi.id ? null : kpi.id)}
                    className="text-sm text-blue-600 hover:text-blue-800"
                  >
                    {expandedKPI === kpi.id ? 'Less' : 'More'}
                  </button>
                </div>
              </div>

              {/* Expanded Details */}
              {expandedKPI === kpi.id && (
                <div className="mt-6 pt-6 border-t border-gray-200">
                  <div className="space-y-4">
                    {/* Calculation Logic */}
                    <div>
                      <div className="flex items-center space-x-2 mb-2">
                        <CodeBracketIcon className="h-4 w-4 text-gray-500" />
                        <h5 className="text-sm font-medium text-gray-900">Calculation Logic</h5>
                        <button
                          onClick={() => copyToClipboard(kpi.calculation)}
                          className="p-1 text-gray-400 hover:text-gray-600"
                          title="Copy calculation"
                        >
                          <DocumentDuplicateIcon className="h-3 w-3" />
                        </button>
                      </div>
                      <div className="p-3 bg-gray-50 border border-gray-200 rounded-md">
                        <code className="text-sm text-gray-800 font-mono whitespace-pre-wrap">
                          {kpi.calculation}
                        </code>
                      </div>
                    </div>

                    {/* SQL Query */}
                    {sqlQueries[kpi.id] && (
                      <div>
                        <div className="flex items-center space-x-2 mb-2">
                          <CodeBracketIcon className="h-4 w-4 text-gray-500" />
                          <h5 className="text-sm font-medium text-gray-900">Generated SQL</h5>
                          <button
                            onClick={() => copyToClipboard(sqlQueries[kpi.id])}
                            className="p-1 text-gray-400 hover:text-gray-600"
                            title="Copy SQL"
                          >
                            <DocumentDuplicateIcon className="h-3 w-3" />
                          </button>
                        </div>
                        <div className="p-3 bg-gray-50 border border-gray-200 rounded-md">
                          <pre className="text-sm text-gray-800 font-mono whitespace-pre-wrap overflow-x-auto">
                            {sqlQueries[kpi.id]}
                          </pre>
                        </div>
                      </div>
                    )}

                    {/* Detailed Metadata */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <h5 className="text-sm font-medium text-gray-900 mb-2">Used Measures</h5>
                        {kpi.measures.length > 0 ? (
                          <div className="flex flex-wrap gap-1">
                            {kpi.measures.map((measure, index) => (
                              <span
                                key={index}
                                className="inline-flex items-center px-2 py-1 rounded text-xs bg-blue-100 text-blue-700"
                              >
                                {measure}
                              </span>
                            ))}
                          </div>
                        ) : (
                          <p className="text-sm text-gray-500 italic">No specific measures defined</p>
                        )}
                      </div>

                      <div>
                        <h5 className="text-sm font-medium text-gray-900 mb-2">Applied Filters</h5>
                        {kpi.filters && Object.keys(kpi.filters).length > 0 ? (
                          <div className="space-y-1">
                            {Object.entries(kpi.filters).map(([key, value]) => (
                              <div key={key} className="text-sm text-gray-600">
                                <span className="font-medium">{key}:</span> {String(value)}
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="text-sm text-gray-500 italic">No filters applied</p>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Usage Guidelines */}
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="flex items-start space-x-2">
          <InformationCircleIcon className="h-5 w-5 text-blue-500 mt-0.5" />
          <div>
            <h4 className="text-sm font-medium text-blue-800">KPI Management Tips</h4>
            <ul className="mt-2 text-sm text-blue-700 space-y-1">
              <li>• Click "Calculate" to run the KPI against your current data</li>
              <li>• Use "View SQL" to see the generated query and verify calculation logic</li>
              <li>• Edit KPIs to refine calculations or add new filters</li>
              <li>• Copy calculation logic or SQL queries for use in other tools</li>
              <li>• Ensure KPI calculations align with your business definitions</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};

export default KPIMetadataDisplay;