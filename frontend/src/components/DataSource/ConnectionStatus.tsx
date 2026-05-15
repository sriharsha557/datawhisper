import React, { useState } from 'react';
import { CheckCircleIcon, XCircleIcon, ExclamationTriangleIcon, ClockIcon } from '@heroicons/react/24/outline';
import { useWorkflow, WorkflowStep } from '../../contexts/WorkflowContext';
import ProfilingInitiator from '../DataProfiling/ProfilingInitiator';
import DataPreview from './DataPreview';

interface ConnectionStatusProps {
  dataSource: any; // Using any temporarily to handle API response mismatch
}

const ConnectionStatus: React.FC<ConnectionStatusProps> = ({ dataSource }) => {
  const { setStep, completeStep, setDataSource } = useWorkflow();
  const [showProfilingInitiator, setShowProfilingInitiator] = useState(false);

  // Handle the API response structure mismatch
  const getDataSourceType = () => {
    if (dataSource?.file_type) {
      return dataSource.file_type;
    }
    if (dataSource?.database_type) {
      return dataSource.database_type;
    }
    if (dataSource?.type) {
      return dataSource.type;
    }
    return 'unknown';
  };

  const getDataSourceStatus = () => {
    const status = dataSource?.status;
    if (status === 'ready') return 'connected';
    if (status === 'connected') return 'connected';
    if (status === 'connecting') return 'connecting';
    if (status === 'error') return 'error';
    return 'connected'; // Default to connected for ready files
  };

  const getCreatedAt = () => {
    return dataSource?.created_at || dataSource?.createdAt || new Date().toISOString();
  };

  const type = getDataSourceType();
  const status = getDataSourceStatus();
  const createdAt = getCreatedAt();

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'connected':
        return <CheckCircleIcon className="h-5 w-5 text-green-500" />;
      case 'error':
        return <XCircleIcon className="h-5 w-5 text-red-500" />;
      case 'connecting':
        return <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-blue-600"></div>;
      default:
        return <ClockIcon className="h-5 w-5 text-gray-400" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'connected':
        return 'text-green-700 bg-green-50 border-green-200';
      case 'error':
        return 'text-red-700 bg-red-50 border-red-200';
      case 'connecting':
        return 'text-blue-700 bg-blue-50 border-blue-200';
      default:
        return 'text-gray-700 bg-gray-50 border-gray-200';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'connected':
        return 'Connected Successfully';
      case 'error':
        return 'Connection Failed';
      case 'connecting':
        return 'Connecting...';
      default:
        return 'Ready';
    }
  };

  const getTypeIcon = (type: string) => {
    switch (type?.toLowerCase()) {
      case 'csv':
        return '📄';
      case 'excel':
      case 'xlsx':
      case 'xls':
        return '📊';
      case 'postgres':
      case 'postgresql':
        return '🐘';
      case 'snowflake':
        return '❄️';
      default:
        return '📁';
    }
  };

  const formatDate = (dateString: string) => {
    try {
      return new Date(dateString).toLocaleString();
    } catch {
      return 'Unknown';
    }
  };

  const handleProceedToProfile = () => {
    completeStep(WorkflowStep.DATA_CONNECTION);
    setStep(WorkflowStep.DATA_PROFILING);
  };

  const handleStartProfiling = () => {
    setShowProfilingInitiator(true);
  };

  // Don't render if dataSource is null or undefined
  if (!dataSource) {
    return null;
  }

  const handleSheetChange = (updatedDataSource: any) => {
    // Update the workflow context with the new data source
    console.log('Sheet changed in ConnectionStatus:', updatedDataSource);
    setDataSource(updatedDataSource);
  };

  return (
    <div className="space-y-4">
      {/* Data Preview - show if we have preview data or sheets */}
      {(dataSource.preview_data || dataSource.sheets) && (
        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">📊 Data Preview</h3>
          <DataPreview
            dataSource={dataSource}
            onSheetChange={handleSheetChange}
          />
        </div>
      )}

      <div
        className={`
          border rounded-lg p-6 transition-colors
          ${getStatusColor(status)}
        `}
      >
        <div className="flex items-start justify-between">
          <div className="flex items-center space-x-4">
            <span className="text-3xl">{getTypeIcon(type)}</span>
            <div>
              <h4 className="text-lg font-medium text-gray-900">
                {dataSource.name || 'Unnamed Data Source'}
              </h4>
              <p className="text-sm text-gray-600 mt-1">
                {type?.toUpperCase() || 'UNKNOWN'} • Connected {formatDate(createdAt)}
              </p>
              
              {/* Data source details */}
              <div className="mt-2 space-y-1">
                <p className="text-xs text-gray-500">
                  <span className="font-medium">Source ID:</span> {dataSource.id || 'N/A'}
                </p>
                <p className="text-xs text-gray-500">
                  <span className="font-medium">Type:</span> {type || 'Unknown'}
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            {getStatusIcon(status)}
            <span className="text-sm font-medium">
              {getStatusText(status)}
            </span>
          </div>
        </div>

        {/* Status-specific content */}
        {status === 'connected' && !showProfilingInitiator && (
          <div className="mt-4 pt-4 border-t border-green-200">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-green-700 font-medium">
                  ✅ Data source is ready for analysis
                </p>
                <p className="text-xs text-green-600 mt-1">
                  You can now proceed to profile your data and understand its characteristics.
                </p>
              </div>
              <div className="flex space-x-2">
                <button
                  onClick={handleStartProfiling}
                  className="btn-primary text-sm px-4 py-2"
                >
                  Start Profiling
                </button>
                <button
                  onClick={handleProceedToProfile}
                  className="btn-secondary text-sm px-4 py-2"
                >
                  Skip to Profiling →
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Show Profiling Initiator when Start Profiling is clicked */}
        {status === 'connected' && showProfilingInitiator && (
          <div className="mt-4 pt-4 border-t border-green-200">
            <ProfilingInitiator 
              sourceId={dataSource.id}
              sourceName={dataSource.name || 'Data Source'}
              autoStart={true}
            />
          </div>
        )}

        {status === 'error' && (
          <div className="mt-4 pt-4 border-t border-red-200">
            <p className="text-sm text-red-700 font-medium">
              ❌ Connection failed
            </p>
            <p className="text-xs text-red-600 mt-1">
              Please check your connection settings and try again. Common issues include 
              incorrect credentials, network connectivity, or firewall restrictions.
            </p>
            <div className="mt-3 flex space-x-2">
              <button
                onClick={() => window.location.reload()}
                className="text-xs px-3 py-1 bg-red-100 text-red-700 rounded hover:bg-red-200 transition-colors"
              >
                Try Again
              </button>
            </div>
          </div>
        )}

        {status === 'connecting' && (
          <div className="mt-4 pt-4 border-t border-blue-200">
            <p className="text-sm text-blue-700 font-medium">
              🔄 Establishing connection...
            </p>
            <p className="text-xs text-blue-600 mt-1">
              Please wait while we connect to your data source and verify access.
            </p>
          </div>
        )}
      </div>

      {/* Next Steps */}
      {status === 'connected' && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <h4 className="text-sm font-medium text-blue-900 mb-2">
            🎯 What's Next?
          </h4>
          <ul className="text-xs text-blue-800 space-y-1">
            <li>• Profile your data to understand column types and characteristics</li>
            <li>• Generate dimensional model suggestions based on your data</li>
            <li>• Define KPIs and metrics for your analytics</li>
            <li>• Preview visualizations before building full dashboards</li>
          </ul>
        </div>
      )}

      {/* Technical Details */}
      <details className="bg-gray-50 border border-gray-200 rounded-lg">
        <summary className="p-3 cursor-pointer text-sm font-medium text-gray-700 hover:text-gray-900">
          Technical Details
        </summary>
        <div className="px-3 pb-3 text-xs text-gray-600 space-y-2">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <span className="font-medium">Source ID:</span>
              <br />
              <code className="bg-gray-100 px-1 rounded">{dataSource.id || 'N/A'}</code>
            </div>
            <div>
              <span className="font-medium">Type:</span>
              <br />
              {type || 'Unknown'}
            </div>
            <div>
              <span className="font-medium">Status:</span>
              <br />
              {status}
            </div>
            <div>
              <span className="font-medium">Created:</span>
              <br />
              {formatDate(createdAt)}
            </div>
          </div>
          
          <div className="mt-3 pt-3 border-t border-gray-200">
            <p className="text-xs text-gray-500">
              <strong>Security:</strong> All connections use read-only access and encrypted credentials. 
              No data is permanently stored on our servers.
            </p>
          </div>
        </div>
      </details>
    </div>
  );
};

export default ConnectionStatus;