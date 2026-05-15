import React, { useState, useRef, useEffect } from 'react';
import { 
  ArrowsPointingOutIcon, 
  ArrowsPointingInIcon,
  PhotoIcon,
  DocumentArrowDownIcon
} from '@heroicons/react/24/outline';
import SmartChartRenderer from './SmartChartRenderer';
import ChartTypeSelector from './ChartTypeSelector';
import DimensionalFilters from './DimensionalFilters';
import { ChartConfig, Dimension } from '../../types';

interface ResponsiveChartLayoutProps {
  data: Record<string, any>[];
  config: ChartConfig;
  onConfigChange: (config: ChartConfig) => void;
  dimensions?: Dimension[];
  filters?: any[];
  onFiltersChange?: (filters: any[]) => void;
  isLoading?: boolean;
  error?: string;
  availableColumns: string[];
  suggestedChartTypes?: Array<{
    type: ChartConfig['type'];
    confidence: number;
    reasoning: string;
  }>;
}

const ResponsiveChartLayout: React.FC<ResponsiveChartLayoutProps> = ({
  data,
  config,
  onConfigChange,
  dimensions = [],
  filters = [],
  onFiltersChange,
  isLoading = false,
  error,
  availableColumns,
  suggestedChartTypes
}) => {
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [showFilters, setShowFilters] = useState(false);
  const [showConfig, setShowConfig] = useState(true);
  const chartRef = useRef<HTMLDivElement>(null);

  // Handle fullscreen mode
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isFullscreen) {
        setIsFullscreen(false);
      }
    };

    if (isFullscreen) {
      document.addEventListener('keydown', handleEscape);
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = 'unset';
    }

    return () => {
      document.removeEventListener('keydown', handleEscape);
      document.body.style.overflow = 'unset';
    };
  }, [isFullscreen]);

  const exportChart = async (format: 'png' | 'pdf') => {
    if (!chartRef.current) return;

    try {
      // This would typically use a library like html2canvas or jsPDF
      // For now, we'll just show a placeholder implementation
      console.log(`Exporting chart as ${format.toUpperCase()}`);
      
      // Placeholder implementation
      if (format === 'png') {
        // Use html2canvas to capture the chart
        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d');
        if (ctx) {
          ctx.fillStyle = '#ffffff';
          ctx.fillRect(0, 0, 800, 600);
          ctx.fillStyle = '#000000';
          ctx.font = '16px Arial';
          ctx.fillText('Chart Export (PNG)', 10, 30);
        }
        
        // Download the canvas as PNG
        const link = document.createElement('a');
        link.download = `${config.title || 'chart'}.png`;
        link.href = canvas.toDataURL();
        link.click();
      } else if (format === 'pdf') {
        // Use jsPDF to create PDF
        console.log('PDF export would be implemented here');
      }
    } catch (error) {
      console.error('Export failed:', error);
    }
  };

  const layoutClasses = isFullscreen
    ? 'fixed inset-0 z-50 bg-white overflow-auto'
    : 'space-y-6';

  return (
    <div className={layoutClasses}>
      {/* Header Controls */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200 bg-white">
        <div className="flex items-center space-x-4">
          <h2 className="text-lg font-medium text-gray-900">
            {config.title || 'Data Visualization'}
          </h2>
          
          {data.length > 0 && (
            <span className="text-sm text-gray-500">
              {data.length} rows
            </span>
          )}
        </div>

        <div className="flex items-center space-x-2">
          {/* Toggle Controls */}
          <button
            onClick={() => setShowConfig(!showConfig)}
            className={`px-3 py-1 text-sm rounded transition-colors ${
              showConfig 
                ? 'bg-blue-100 text-blue-700' 
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            Config
          </button>
          
          {dimensions.length > 0 && (
            <button
              onClick={() => setShowFilters(!showFilters)}
              className={`px-3 py-1 text-sm rounded transition-colors ${
                showFilters 
                  ? 'bg-blue-100 text-blue-700' 
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              Filters {filters.length > 0 && `(${filters.length})`}
            </button>
          )}

          {/* Export Options */}
          <div className="flex space-x-1">
            <button
              onClick={() => exportChart('png')}
              className="p-2 text-gray-600 hover:bg-gray-100 rounded transition-colors"
              title="Export as PNG"
            >
              <PhotoIcon className="h-4 w-4" />
            </button>
            <button
              onClick={() => exportChart('pdf')}
              className="p-2 text-gray-600 hover:bg-gray-100 rounded transition-colors"
              title="Export as PDF"
            >
              <DocumentArrowDownIcon className="h-4 w-4" />
            </button>
          </div>

          {/* Fullscreen Toggle */}
          <button
            onClick={() => setIsFullscreen(!isFullscreen)}
            className="p-2 text-gray-600 hover:bg-gray-100 rounded transition-colors"
            title={isFullscreen ? 'Exit fullscreen' : 'Enter fullscreen'}
          >
            {isFullscreen ? (
              <ArrowsPointingInIcon className="h-4 w-4" />
            ) : (
              <ArrowsPointingOutIcon className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className={`${isFullscreen ? 'p-4' : ''}`}>
        <div className={`grid gap-6 ${isFullscreen ? 'grid-cols-1' : 'grid-cols-1 lg:grid-cols-4'}`}>
          {/* Sidebar Controls */}
          {(showConfig || showFilters) && (
            <div className={`space-y-6 ${isFullscreen ? 'hidden' : 'lg:col-span-1'}`}>
              {/* Chart Configuration */}
              {showConfig && (
                <ChartTypeSelector
                  config={config}
                  onConfigChange={onConfigChange}
                  availableColumns={availableColumns}
                  suggestedChartTypes={suggestedChartTypes}
                />
              )}

              {/* Dimensional Filters */}
              {showFilters && dimensions.length > 0 && onFiltersChange && (
                <DimensionalFilters
                  dimensions={dimensions}
                  activeFilters={filters}
                  onFiltersChange={onFiltersChange}
                />
              )}
            </div>
          )}

          {/* Chart Area */}
          <div className={`${
            isFullscreen 
              ? 'col-span-1' 
              : (showConfig || showFilters) 
                ? 'lg:col-span-3' 
                : 'lg:col-span-4'
          }`}>
            <div ref={chartRef} className={isFullscreen ? 'h-[calc(100vh-120px)]' : 'min-h-96'}>
              <SmartChartRenderer
                data={data}
                config={config}
                isLoading={isLoading}
                error={error}
                onConfigChange={onConfigChange}
              />
            </div>
          </div>
        </div>

        {/* Mobile Controls */}
        {!isFullscreen && (showConfig || showFilters) && (
          <div className="lg:hidden mt-6 space-y-6">
            {showConfig && (
              <ChartTypeSelector
                config={config}
                onConfigChange={onConfigChange}
                availableColumns={availableColumns}
                suggestedChartTypes={suggestedChartTypes}
              />
            )}

            {showFilters && dimensions.length > 0 && onFiltersChange && (
              <DimensionalFilters
                dimensions={dimensions}
                activeFilters={filters}
                onFiltersChange={onFiltersChange}
              />
            )}
          </div>
        )}
      </div>

      {/* Fullscreen Instructions */}
      {isFullscreen && (
        <div className="fixed bottom-4 right-4 bg-black bg-opacity-75 text-white px-3 py-2 rounded text-sm">
          Press ESC to exit fullscreen
        </div>
      )}

      {/* Data Quality Indicator */}
      {data.length > 0 && (
        <div className="fixed bottom-4 left-4 bg-white border border-gray-200 rounded-lg shadow-lg p-3">
          <div className="flex items-center space-x-2 text-sm">
            <div className="w-2 h-2 bg-green-500 rounded-full"></div>
            <span className="text-gray-700">
              Live data • {data.length} records
            </span>
          </div>
        </div>
      )}

      {/* Performance Indicator */}
      {isLoading && (
        <div className="fixed top-4 right-4 bg-blue-100 border border-blue-200 rounded-lg p-3">
          <div className="flex items-center space-x-2 text-sm text-blue-800">
            <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
            <span>Updating visualization...</span>
          </div>
        </div>
      )}

      {/* Error Indicator */}
      {error && (
        <div className="fixed top-4 right-4 bg-red-100 border border-red-200 rounded-lg p-3">
          <div className="flex items-center space-x-2 text-sm text-red-800">
            <span>⚠️ {error}</span>
          </div>
        </div>
      )}
    </div>
  );
};

export default ResponsiveChartLayout;