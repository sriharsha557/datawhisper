import React, { useState } from 'react';
import { 
  CubeIcon, 
  TableCellsIcon, 
  CheckIcon, 
  XMarkIcon,
  LightBulbIcon,
  ExclamationTriangleIcon
} from '@heroicons/react/24/outline';
import { FactTable, Dimension } from '../../types';

interface ModelingSuggestion {
  id: string;
  type: 'fact' | 'dimension';
  tableName: string;
  confidence: number;
  reasoning: string;
  suggestedColumns: string[];
  isAccepted?: boolean;
  isRejected?: boolean;
}

interface FactDimensionSuggestionsProps {
  suggestions: ModelingSuggestion[];
  onAcceptSuggestion: (suggestionId: string) => void;
  onRejectSuggestion: (suggestionId: string) => void;
  onModifySuggestion: (suggestionId: string, modifications: Partial<ModelingSuggestion>) => void;
  isLoading?: boolean;
  llmAvailable?: boolean;
}

const FactDimensionSuggestions: React.FC<FactDimensionSuggestionsProps> = ({
  suggestions,
  onAcceptSuggestion,
  onRejectSuggestion,
  onModifySuggestion,
  isLoading = false,
  llmAvailable = false
}) => {
  const [expandedSuggestion, setExpandedSuggestion] = useState<string | null>(null);

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'text-green-600 bg-green-100';
    if (confidence >= 0.6) return 'text-yellow-600 bg-yellow-100';
    return 'text-red-600 bg-red-100';
  };

  const getTypeIcon = (type: 'fact' | 'dimension') => {
    return type === 'fact' 
      ? <CubeIcon className="h-5 w-5 text-blue-500" />
      : <TableCellsIcon className="h-5 w-5 text-green-500" />;
  };

  const getTypeColor = (type: 'fact' | 'dimension') => {
    return type === 'fact'
      ? 'bg-blue-100 text-blue-800 border-blue-200'
      : 'bg-green-100 text-green-800 border-green-200';
  };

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

  const factSuggestions = suggestions.filter(s => s.type === 'fact');
  const dimensionSuggestions = suggestions.filter(s => s.type === 'dimension');

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="flex items-center space-x-2 mb-4">
          <LightBulbIcon className="h-6 w-6 text-yellow-500" />
          <h3 className="text-lg font-medium text-gray-900">AI-Powered Modeling Suggestions</h3>
        </div>
        <p className="text-sm text-gray-600">
          Our AI has analyzed your data and suggests the following dimensional model structure. 
          Review each suggestion and accept, reject, or modify as needed.
        </p>
        
        {/* LLM Status Indicator */}
        <div className="mt-3 flex items-center space-x-2">
          <div className={`inline-flex items-center px-2 py-1 rounded-md text-xs font-medium ${
            llmAvailable 
              ? 'bg-green-100 text-green-800 border border-green-200' 
              : 'bg-yellow-100 text-yellow-800 border border-yellow-200'
          }`}>
            <div className={`w-2 h-2 rounded-full mr-2 ${
              llmAvailable ? 'bg-green-500' : 'bg-yellow-500'
            }`} />
            LLM {llmAvailable ? 'Available' : 'Unavailable'}
          </div>
          <span className="text-xs text-gray-500">
            {llmAvailable 
              ? 'AI-powered suggestions with enhanced reasoning' 
              : 'Rule-based suggestions - AI service unavailable'
            }
          </span>
        </div>
        
        <div className="mt-4 grid grid-cols-3 gap-4 text-center">
          <div>
            <div className="text-2xl font-bold text-blue-600">{factSuggestions.length}</div>
            <div className="text-sm text-gray-500">Fact Tables</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-green-600">{dimensionSuggestions.length}</div>
            <div className="text-sm text-gray-500">Dimensions</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-gray-600">
              {suggestions.filter(s => s.isAccepted).length}
            </div>
            <div className="text-sm text-gray-500">Accepted</div>
          </div>
        </div>
      </div>

      {/* Fact Table Suggestions */}
      {factSuggestions.length > 0 && (
        <div className="bg-white border border-gray-200 rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center space-x-2">
              <CubeIcon className="h-5 w-5 text-blue-500" />
              <h4 className="text-md font-medium text-gray-900">Suggested Fact Tables</h4>
            </div>
            <p className="text-sm text-gray-500 mt-1">
              Tables containing measurable business events and metrics
            </p>
          </div>
          
          <div className="divide-y divide-gray-200">
            {factSuggestions.map((suggestion) => (
              <SuggestionCard
                key={suggestion.id}
                suggestion={suggestion}
                isExpanded={expandedSuggestion === suggestion.id}
                onToggleExpand={() => setExpandedSuggestion(
                  expandedSuggestion === suggestion.id ? null : suggestion.id
                )}
                onAccept={() => onAcceptSuggestion(suggestion.id)}
                onReject={() => onRejectSuggestion(suggestion.id)}
                onModify={(modifications) => onModifySuggestion(suggestion.id, modifications)}
              />
            ))}
          </div>
        </div>
      )}

      {/* Dimension Suggestions */}
      {dimensionSuggestions.length > 0 && (
        <div className="bg-white border border-gray-200 rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center space-x-2">
              <TableCellsIcon className="h-5 w-5 text-green-500" />
              <h4 className="text-md font-medium text-gray-900">Suggested Dimensions</h4>
            </div>
            <p className="text-sm text-gray-500 mt-1">
              Tables containing descriptive attributes for analysis and filtering
            </p>
          </div>
          
          <div className="divide-y divide-gray-200">
            {dimensionSuggestions.map((suggestion) => (
              <SuggestionCard
                key={suggestion.id}
                suggestion={suggestion}
                isExpanded={expandedSuggestion === suggestion.id}
                onToggleExpand={() => setExpandedSuggestion(
                  expandedSuggestion === suggestion.id ? null : suggestion.id
                )}
                onAccept={() => onAcceptSuggestion(suggestion.id)}
                onReject={() => onRejectSuggestion(suggestion.id)}
                onModify={(modifications) => onModifySuggestion(suggestion.id, modifications)}
              />
            ))}
          </div>
        </div>
      )}

      {/* No Suggestions */}
      {suggestions.length === 0 && (
        <div className="bg-white border border-gray-200 rounded-lg p-8 text-center">
          <ExclamationTriangleIcon className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">No Suggestions Available</h3>
          <p className="mt-1 text-sm text-gray-500">
            Unable to generate modeling suggestions. Please ensure your data is properly profiled.
          </p>
        </div>
      )}
    </div>
  );
};

interface SuggestionCardProps {
  suggestion: ModelingSuggestion;
  isExpanded: boolean;
  onToggleExpand: () => void;
  onAccept: () => void;
  onReject: () => void;
  onModify: (modifications: Partial<ModelingSuggestion>) => void;
}

const SuggestionCard: React.FC<SuggestionCardProps> = ({
  suggestion,
  isExpanded,
  onToggleExpand,
  onAccept,
  onReject,
  onModify
}) => {
  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'text-green-600 bg-green-100';
    if (confidence >= 0.6) return 'text-yellow-600 bg-yellow-100';
    return 'text-red-600 bg-red-100';
  };

  const getTypeIcon = (type: 'fact' | 'dimension') => {
    return type === 'fact' 
      ? <CubeIcon className="h-5 w-5 text-blue-500" />
      : <TableCellsIcon className="h-5 w-5 text-green-500" />;
  };

  const getTypeColor = (type: 'fact' | 'dimension') => {
    return type === 'fact'
      ? 'bg-blue-100 text-blue-800 border-blue-200'
      : 'bg-green-100 text-green-800 border-green-200';
  };

  return (
    <div className={`p-6 ${suggestion.isAccepted ? 'bg-green-50' : suggestion.isRejected ? 'bg-red-50' : ''}`}>
      <div className="flex items-start justify-between">
        <div className="flex items-start space-x-3">
          {getTypeIcon(suggestion.type)}
          <div>
            <div className="flex items-center space-x-2">
              <h5 className="text-sm font-medium text-gray-900">{suggestion.tableName}</h5>
              <span className={`
                inline-flex items-center px-2 py-1 rounded-md text-xs font-medium border
                ${getTypeColor(suggestion.type)}
              `}>
                {suggestion.type}
              </span>
              <span className={`
                inline-flex items-center px-2 py-1 rounded-md text-xs font-medium
                ${getConfidenceColor(suggestion.confidence)}
              `}>
                {Math.round(suggestion.confidence * 100)}% confidence
              </span>
            </div>
            <p className="text-sm text-gray-600 mt-1">{suggestion.reasoning}</p>
          </div>
        </div>

        <div className="flex items-center space-x-2">
          {!suggestion.isAccepted && !suggestion.isRejected && (
            <>
              <button
                onClick={onAccept}
                className="p-2 text-green-600 hover:bg-green-100 rounded-md transition-colors"
                title="Accept suggestion"
              >
                <CheckIcon className="h-4 w-4" />
              </button>
              <button
                onClick={onReject}
                className="p-2 text-red-600 hover:bg-red-100 rounded-md transition-colors"
                title="Reject suggestion"
              >
                <XMarkIcon className="h-4 w-4" />
              </button>
            </>
          )}
          
          <button
            onClick={onToggleExpand}
            className="text-sm text-blue-600 hover:text-blue-800"
          >
            {isExpanded ? 'Less' : 'More'} details
          </button>
        </div>
      </div>

      {/* Expanded Details */}
      {isExpanded && (
        <div className="mt-4 pt-4 border-t border-gray-200">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <h6 className="text-sm font-medium text-gray-900 mb-2">Suggested Columns</h6>
              <div className="space-y-1">
                {suggestion.suggestedColumns.map((column, index) => (
                  <span
                    key={index}
                    className="inline-flex items-center px-2 py-1 rounded text-xs bg-gray-100 text-gray-700 mr-1 mb-1"
                  >
                    {column}
                  </span>
                ))}
              </div>
            </div>
            
            <div>
              <h6 className="text-sm font-medium text-gray-900 mb-2">AI Reasoning</h6>
              <p className="text-xs text-gray-600">{suggestion.reasoning}</p>
            </div>
          </div>

          {/* Status */}
          {(suggestion.isAccepted || suggestion.isRejected) && (
            <div className="mt-4 p-3 rounded-md">
              {suggestion.isAccepted && (
                <div className="flex items-center space-x-2 text-green-700">
                  <CheckIcon className="h-4 w-4" />
                  <span className="text-sm font-medium">Accepted - This table will be included in your model</span>
                </div>
              )}
              {suggestion.isRejected && (
                <div className="flex items-center space-x-2 text-red-700">
                  <XMarkIcon className="h-4 w-4" />
                  <span className="text-sm font-medium">Rejected - This table will not be included in your model</span>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default FactDimensionSuggestions;