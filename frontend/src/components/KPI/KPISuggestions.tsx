import React, { useState } from 'react';
import { 
  ChartBarIcon, 
  LightBulbIcon, 
  CheckIcon, 
  XMarkIcon,
  PlusIcon,
  InformationCircleIcon
} from '@heroicons/react/24/outline';

interface KPISuggestion {
  id: string;
  name: string;
  description: string;
  calculation: string;
  factTable: string;
  measures: string[];
  category: 'basic' | 'advanced' | 'custom';
  confidence: number;
  businessContext: string;
  isAccepted?: boolean;
  isRejected?: boolean;
}

interface KPISuggestionsProps {
  suggestions: KPISuggestion[];
  onAcceptSuggestion: (suggestionId: string) => void;
  onRejectSuggestion: (suggestionId: string) => void;
  onCustomizeKPI: (suggestionId: string) => void;
  onCreateCustomKPI: () => void;
  isLoading?: boolean;
}

const KPISuggestions: React.FC<KPISuggestionsProps> = ({
  suggestions,
  onAcceptSuggestion,
  onRejectSuggestion,
  onCustomizeKPI,
  onCreateCustomKPI,
  isLoading = false
}) => {
  const [expandedSuggestion, setExpandedSuggestion] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<'all' | 'basic' | 'advanced' | 'custom'>('all');

  const filteredSuggestions = suggestions.filter(suggestion => 
    selectedCategory === 'all' || suggestion.category === selectedCategory
  );

  if (isLoading) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-gray-200 rounded w-1/3"></div>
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

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center space-x-2">
            <LightBulbIcon className="h-6 w-6 text-yellow-500" />
            <h3 className="text-lg font-medium text-gray-900">AI-Powered KPI Suggestions</h3>
          </div>
          
          <button
            onClick={onCreateCustomKPI}
            className="inline-flex items-center px-3 py-2 border border-green-300 rounded-md text-sm font-medium text-green-700 bg-green-50 hover:bg-green-100"
          >
            <PlusIcon className="h-4 w-4 mr-1" />
            Create Custom KPI
          </button>
        </div>
        
        <p className="text-sm text-gray-600 mb-4">
          Our AI has analyzed your dimensional model and suggests relevant KPIs based on your business domain. 
          Review, customize, or create your own metrics.
        </p>

        {/* Category Filter */}
        <div className="flex space-x-2">
          {['all', 'basic', 'advanced', 'custom'].map((category) => (
            <button
              key={category}
              onClick={() => setSelectedCategory(category as any)}
              className={`
                px-3 py-1 rounded-md text-sm font-medium transition-colors
                ${selectedCategory === category
                  ? 'bg-blue-100 text-blue-800 border border-blue-200'
                  : 'bg-gray-100 text-gray-700 border border-gray-200 hover:bg-gray-200'
                }
              `}
            >
              {category.charAt(0).toUpperCase() + category.slice(1)}
              {category !== 'all' && (
                <span className="ml-1 text-xs">
                  ({suggestions.filter(s => s.category === category).length})
                </span>
              )}
            </button>
          ))}
        </div>

        {/* Summary Stats */}
        <div className="mt-4 grid grid-cols-4 gap-4 text-center">
          <div>
            <div className="text-2xl font-bold text-gray-900">{suggestions.length}</div>
            <div className="text-sm text-gray-500">Total Suggestions</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-green-600">
              {suggestions.filter(s => s.isAccepted).length}
            </div>
            <div className="text-sm text-gray-500">Accepted</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-blue-600">
              {suggestions.filter(s => s.category === 'basic').length}
            </div>
            <div className="text-sm text-gray-500">Basic KPIs</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-purple-600">
              {suggestions.filter(s => s.category === 'advanced').length}
            </div>
            <div className="text-sm text-gray-500">Advanced KPIs</div>
          </div>
        </div>
      </div>

      {/* KPI Suggestions */}
      {filteredSuggestions.length > 0 ? (
        <div className="bg-white border border-gray-200 rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center space-x-2">
              <ChartBarIcon className="h-5 w-5 text-blue-500" />
              <h4 className="text-md font-medium text-gray-900">
                Suggested KPIs ({filteredSuggestions.length})
              </h4>
            </div>
          </div>
          
          <div className="divide-y divide-gray-200">
            {filteredSuggestions.map((suggestion) => (
              <KPISuggestionCard
                key={suggestion.id}
                suggestion={suggestion}
                isExpanded={expandedSuggestion === suggestion.id}
                onToggleExpand={() => setExpandedSuggestion(
                  expandedSuggestion === suggestion.id ? null : suggestion.id
                )}
                onAccept={() => onAcceptSuggestion(suggestion.id)}
                onReject={() => onRejectSuggestion(suggestion.id)}
                onCustomize={() => onCustomizeKPI(suggestion.id)}
              />
            ))}
          </div>
        </div>
      ) : (
        <div className="bg-white border border-gray-200 rounded-lg p-8 text-center">
          <ChartBarIcon className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">
            No KPIs in {selectedCategory} category
          </h3>
          <p className="mt-1 text-sm text-gray-500">
            Try selecting a different category or create a custom KPI.
          </p>
        </div>
      )}

      {/* KPI Guidelines */}
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="flex items-start space-x-2">
          <InformationCircleIcon className="h-5 w-5 text-blue-500 mt-0.5" />
          <div>
            <h4 className="text-sm font-medium text-blue-800">KPI Best Practices</h4>
            <ul className="mt-2 text-sm text-blue-700 space-y-1">
              <li>• <strong>Basic KPIs:</strong> Simple aggregations like sums, counts, and averages</li>
              <li>• <strong>Advanced KPIs:</strong> Complex calculations, ratios, and business-specific metrics</li>
              <li>• <strong>Custom KPIs:</strong> Tailored metrics specific to your business requirements</li>
              <li>• Ensure KPIs are tied to specific business objectives and actionable insights</li>
              <li>• Consider the grain of your fact tables when defining KPI calculations</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};

interface KPISuggestionCardProps {
  suggestion: KPISuggestion;
  isExpanded: boolean;
  onToggleExpand: () => void;
  onAccept: () => void;
  onReject: () => void;
  onCustomize: () => void;
}

const KPISuggestionCard: React.FC<KPISuggestionCardProps> = ({
  suggestion,
  isExpanded,
  onToggleExpand,
  onAccept,
  onReject,
  onCustomize
}) => {
  const getCategoryColor = (category: KPISuggestion['category']) => {
    switch (category) {
      case 'basic':
        return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'advanced':
        return 'bg-purple-100 text-purple-800 border-purple-200';
      case 'custom':
        return 'bg-green-100 text-green-800 border-green-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'text-green-600 bg-green-100';
    if (confidence >= 0.6) return 'text-yellow-600 bg-yellow-100';
    return 'text-red-600 bg-red-100';
  };

  return (
    <div className={`p-6 ${suggestion.isAccepted ? 'bg-green-50' : suggestion.isRejected ? 'bg-red-50' : ''}`}>
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center space-x-2 mb-2">
            <h5 className="text-sm font-medium text-gray-900">{suggestion.name}</h5>
            <span className={`
              inline-flex items-center px-2 py-1 rounded-md text-xs font-medium border
              ${getCategoryColor(suggestion.category)}
            `}>
              {suggestion.category}
            </span>
            <span className={`
              inline-flex items-center px-2 py-1 rounded-md text-xs font-medium
              ${getConfidenceColor(suggestion.confidence)}
            `}>
              {Math.round(suggestion.confidence * 100)}% confidence
            </span>
          </div>
          
          <p className="text-sm text-gray-600 mb-2">{suggestion.description}</p>
          
          <div className="flex items-center space-x-4 text-xs text-gray-500">
            <span>Fact Table: {suggestion.factTable}</span>
            <span>Measures: {suggestion.measures.join(', ')}</span>
          </div>
        </div>

        <div className="flex items-center space-x-2 ml-4">
          {!suggestion.isAccepted && !suggestion.isRejected && (
            <>
              <button
                onClick={onAccept}
                className="p-2 text-green-600 hover:bg-green-100 rounded-md transition-colors"
                title="Accept KPI"
              >
                <CheckIcon className="h-4 w-4" />
              </button>
              <button
                onClick={onCustomize}
                className="px-2 py-1 text-xs text-blue-600 hover:bg-blue-100 rounded transition-colors"
              >
                Customize
              </button>
              <button
                onClick={onReject}
                className="p-2 text-red-600 hover:bg-red-100 rounded-md transition-colors"
                title="Reject KPI"
              >
                <XMarkIcon className="h-4 w-4" />
              </button>
            </>
          )}
          
          <button
            onClick={onToggleExpand}
            className="text-sm text-blue-600 hover:text-blue-800"
          >
            {isExpanded ? 'Less' : 'More'}
          </button>
        </div>
      </div>

      {/* Expanded Details */}
      {isExpanded && (
        <div className="mt-4 pt-4 border-t border-gray-200">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <h6 className="text-sm font-medium text-gray-900 mb-2">Calculation Logic</h6>
              <div className="p-3 bg-gray-50 rounded-md">
                <code className="text-sm text-gray-800 font-mono">
                  {suggestion.calculation}
                </code>
              </div>
            </div>
            
            <div>
              <h6 className="text-sm font-medium text-gray-900 mb-2">Business Context</h6>
              <p className="text-sm text-gray-600">{suggestion.businessContext}</p>
            </div>
          </div>

          <div className="mt-4">
            <h6 className="text-sm font-medium text-gray-900 mb-2">Used Measures</h6>
            <div className="flex flex-wrap gap-2">
              {suggestion.measures.map((measure, index) => (
                <span
                  key={index}
                  className="inline-flex items-center px-2 py-1 rounded text-xs bg-blue-100 text-blue-700"
                >
                  {measure}
                </span>
              ))}
            </div>
          </div>

          {/* Status */}
          {(suggestion.isAccepted || suggestion.isRejected) && (
            <div className="mt-4 p-3 rounded-md">
              {suggestion.isAccepted && (
                <div className="flex items-center space-x-2 text-green-700">
                  <CheckIcon className="h-4 w-4" />
                  <span className="text-sm font-medium">Accepted - This KPI will be available for analysis</span>
                </div>
              )}
              {suggestion.isRejected && (
                <div className="flex items-center space-x-2 text-red-700">
                  <XMarkIcon className="h-4 w-4" />
                  <span className="text-sm font-medium">Rejected - This KPI will not be included</span>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default KPISuggestions;