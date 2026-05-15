import React from 'react';
import { 
  TableCellsIcon, 
  ChartBarIcon, 
  ChartPieIcon,
  PresentationChartLineIcon
} from '@heroicons/react/24/outline';
import { ChartConfig } from '../../types';

interface ChartTypeSelectorProps {
  config: ChartConfig;
  onConfigChange: (config: ChartConfig) => void;
  availableColumns: string[];
  suggestedChartTypes?: Array<{
    type: ChartConfig['type'];
    confidence: number;
    reasoning: string;
  }>;
}

const ChartTypeSelector: React.FC<ChartTypeSelectorProps> = ({
  config,
  onConfigChange,
  availableColumns,
  suggestedChartTypes = []
}) => {
  const chartTypes = [
    {
      type: 'table' as const,
      name: 'Table',
      icon: TableCellsIcon,
      description: 'Display data in rows and columns',
      bestFor: 'Detailed data inspection, exact values'
    },
    {
      type: 'bar' as const,
      name: 'Bar Chart',
      icon: ChartBarIcon,
      description: 'Compare values across categories',
      bestFor: 'Categorical comparisons, rankings'
    },
    {
      type: 'line' as const,
      name: 'Line Chart',
      icon: PresentationChartLineIcon,
      description: 'Show trends over time or continuous data',
      bestFor: 'Time series, trends, continuous data'
    },
    {
      type: 'pie' as const,
      name: 'Pie Chart',
      icon: ChartPieIcon,
      description: 'Show proportions of a whole',
      bestFor: 'Parts of a whole, percentages'
    }
  ];

  const handleTypeChange = (type: ChartConfig['type']) => {
    const newConfig = { ...config, type };
    
    // Reset axis configurations when changing chart type
    if (type === 'table') {
      newConfig.xAxis = undefined;
      newConfig.yAxis = undefined;
    } else if (type === 'pie') {
      // For pie charts, we need category and value
      if (!newConfig.xAxis) newConfig.xAxis = availableColumns[0];
      if (!newConfig.yAxis) newConfig.yAxis = availableColumns[1];
    } else {
      // For bar and line charts
      if (!newConfig.xAxis) newConfig.xAxis = availableColumns[0];
      if (!newConfig.yAxis) newConfig.yAxis = availableColumns[1];
    }
    
    onConfigChange(newConfig);
  };

  const handleAxisChange = (axis: 'xAxis' | 'yAxis', value: string) => {
    onConfigChange({
      ...config,
      [axis]: value
    });
  };

  const handleTitleChange = (title: string) => {
    onConfigChange({
      ...config,
      title
    });
  };

  const getSuggestionForType = (type: ChartConfig['type']) => {
    return suggestedChartTypes.find(s => s.type === type);
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'text-green-600 bg-green-100';
    if (confidence >= 0.6) return 'text-yellow-600 bg-yellow-100';
    return 'text-red-600 bg-red-100';
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg">
      <div className="px-6 py-4 border-b border-gray-200">
        <h3 className="text-lg font-medium text-gray-900">Chart Configuration</h3>
        <p className="text-sm text-gray-500 mt-1">
          Choose the best visualization type for your data and configure display options.
        </p>
      </div>

      <div className="p-6 space-y-6">
        {/* Chart Title */}
        <div>
          <label htmlFor="chartTitle" className="block text-sm font-medium text-gray-700 mb-2">
            Chart Title
          </label>
          <input
            type="text"
            id="chartTitle"
            value={config.title || ''}
            onChange={(e) => handleTitleChange(e.target.value)}
            className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
            placeholder="Enter chart title"
          />
        </div>

        {/* Chart Type Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-3">
            Chart Type
          </label>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {chartTypes.map((chartType) => {
              const Icon = chartType.icon;
              const suggestion = getSuggestionForType(chartType.type);
              const isSelected = config.type === chartType.type;
              
              return (
                <div
                  key={chartType.type}
                  onClick={() => handleTypeChange(chartType.type)}
                  className={`
                    relative p-4 border-2 rounded-lg cursor-pointer transition-colors
                    ${isSelected 
                      ? 'border-blue-500 bg-blue-50' 
                      : 'border-gray-200 hover:border-gray-300 bg-white'
                    }
                  `}
                >
                  <div className="flex items-start space-x-3">
                    <Icon className={`h-6 w-6 mt-1 ${isSelected ? 'text-blue-600' : 'text-gray-400'}`} />
                    <div className="flex-1">
                      <div className="flex items-center space-x-2">
                        <h4 className={`text-sm font-medium ${isSelected ? 'text-blue-900' : 'text-gray-900'}`}>
                          {chartType.name}
                        </h4>
                        {suggestion && (
                          <span className={`
                            inline-flex items-center px-2 py-0.5 rounded text-xs font-medium
                            ${getConfidenceColor(suggestion.confidence)}
                          `}>
                            AI: {Math.round(suggestion.confidence * 100)}%
                          </span>
                        )}
                      </div>
                      <p className={`text-xs mt-1 ${isSelected ? 'text-blue-700' : 'text-gray-500'}`}>
                        {chartType.description}
                      </p>
                      <p className={`text-xs mt-1 font-medium ${isSelected ? 'text-blue-600' : 'text-gray-600'}`}>
                        Best for: {chartType.bestFor}
                      </p>
                      {suggestion && (
                        <p className="text-xs mt-2 text-gray-600 italic">
                          AI suggests: {suggestion.reasoning}
                        </p>
                      )}
                    </div>
                  </div>
                  
                  {isSelected && (
                    <div className="absolute top-2 right-2">
                      <div className="w-3 h-3 bg-blue-600 rounded-full"></div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* Axis Configuration */}
        {config.type !== 'table' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label htmlFor="xAxis" className="block text-sm font-medium text-gray-700 mb-2">
                {config.type === 'pie' ? 'Category Column' : 'X-Axis (Categories)'}
              </label>
              <select
                id="xAxis"
                value={config.xAxis || ''}
                onChange={(e) => handleAxisChange('xAxis', e.target.value)}
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="">Select column</option>
                {availableColumns.map((column) => (
                  <option key={column} value={column}>
                    {column}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="yAxis" className="block text-sm font-medium text-gray-700 mb-2">
                {config.type === 'pie' ? 'Value Column' : 'Y-Axis (Values)'}
              </label>
              <select
                id="yAxis"
                value={config.yAxis || ''}
                onChange={(e) => handleAxisChange('yAxis', e.target.value)}
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="">Select column</option>
                {availableColumns.map((column) => (
                  <option key={column} value={column}>
                    {column}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}

        {/* Grouping Options */}
        {(config.type === 'bar' || config.type === 'line') && (
          <div>
            <label htmlFor="groupBy" className="block text-sm font-medium text-gray-700 mb-2">
              Group By (Optional)
            </label>
            <select
              id="groupBy"
              value={config.groupBy?.[0] || ''}
              onChange={(e) => onConfigChange({
                ...config,
                groupBy: e.target.value ? [e.target.value] : undefined
              })}
              className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
            >
              <option value="">No grouping</option>
              {availableColumns.filter(col => col !== config.xAxis && col !== config.yAxis).map((column) => (
                <option key={column} value={column}>
                  {column}
                </option>
              ))}
            </select>
            <p className="text-xs text-gray-500 mt-1">
              Group data by an additional dimension to create series
            </p>
          </div>
        )}

        {/* Configuration Summary */}
        <div className="p-4 bg-gray-50 border border-gray-200 rounded-md">
          <h5 className="text-sm font-medium text-gray-900 mb-2">Configuration Summary</h5>
          <div className="space-y-1 text-sm text-gray-600">
            <div>Chart Type: <span className="font-medium">{config.type}</span></div>
            {config.title && <div>Title: <span className="font-medium">{config.title}</span></div>}
            {config.xAxis && (
              <div>
                {config.type === 'pie' ? 'Category' : 'X-Axis'}: <span className="font-medium">{config.xAxis}</span>
              </div>
            )}
            {config.yAxis && (
              <div>
                {config.type === 'pie' ? 'Value' : 'Y-Axis'}: <span className="font-medium">{config.yAxis}</span>
              </div>
            )}
            {config.groupBy && config.groupBy.length > 0 && (
              <div>Group By: <span className="font-medium">{config.groupBy.join(', ')}</span></div>
            )}
          </div>
        </div>

        {/* Validation Messages */}
        {config.type !== 'table' && (!config.xAxis || !config.yAxis) && (
          <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-md">
            <p className="text-sm text-yellow-800">
              Please select both {config.type === 'pie' ? 'category and value columns' : 'X-axis and Y-axis columns'} to display the chart.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default ChartTypeSelector;