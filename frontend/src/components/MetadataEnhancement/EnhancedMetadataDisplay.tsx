import React, { useState } from 'react';
import { metadataApi } from '../../services/api';

interface EnhancedMetadataDisplayProps {
  enhancedMetadata: any;
  onMetadataUpdate?: (updatedMetadata: any) => void;
}

const EnhancedMetadataDisplay: React.FC<EnhancedMetadataDisplayProps> = ({
  enhancedMetadata,
  onMetadataUpdate
}) => {
  const [editingColumn, setEditingColumn] = useState<string | null>(null);
  const [editForm, setEditForm] = useState<any>({});
  const [isUpdating, setIsUpdating] = useState(false);

  const handleEditColumn = (columnName: string) => {
    const columnMetadata = enhancedMetadata.column_metadata.find((col: any) => col.name === columnName);
    if (columnMetadata) {
      setEditForm({
        display_name: columnMetadata.display_name,
        description: columnMetadata.description,
        semantic_type: columnMetadata.semantic_type,
        business_context: columnMetadata.business_context,
        business_rules: columnMetadata.business_rules.join('\n')
      });
      setEditingColumn(columnName);
    }
  };

  const handleSaveEdit = async () => {
    if (!editingColumn) return;

    try {
      setIsUpdating(true);
      
      const updates = {
        display_name: editForm.display_name,
        description: editForm.description,
        semantic_type: editForm.semantic_type,
        business_context: editForm.business_context,
        business_rules: editForm.business_rules.split('\n').filter((rule: string) => rule.trim())
      };

      await metadataApi.updateColumnMetadata(enhancedMetadata.profile_id, editingColumn, updates);
      
      // Update local state
      const updatedMetadata = {
        ...enhancedMetadata,
        column_metadata: enhancedMetadata.column_metadata.map((col: any) => 
          col.name === editingColumn ? { ...col, ...updates } : col
        )
      };
      
      if (onMetadataUpdate) {
        onMetadataUpdate(updatedMetadata);
      }
      
      setEditingColumn(null);
      setEditForm({});
      
    } catch (error) {
      console.error('Failed to update column metadata:', error);
    } finally {
      setIsUpdating(false);
    }
  };

  const handleCancelEdit = () => {
    setEditingColumn(null);
    setEditForm({});
  };

  const getSemanticTypeColor = (type: string) => {
    const colors: Record<string, string> = {
      identifier: 'bg-blue-100 text-blue-800',
      measure: 'bg-green-100 text-green-800',
      dimension: 'bg-purple-100 text-purple-800',
      date_time: 'bg-orange-100 text-orange-800',
      category: 'bg-pink-100 text-pink-800',
      text_content: 'bg-gray-100 text-gray-800',
      flag: 'bg-yellow-100 text-yellow-800',
      foreign_key: 'bg-indigo-100 text-indigo-800',
      unknown: 'bg-red-100 text-red-800'
    };
    return colors[type] || colors.unknown;
  };

  const getBusinessContextColor = (context: string) => {
    const colors: Record<string, string> = {
      customer: 'bg-blue-50 text-blue-700',
      product: 'bg-green-50 text-green-700',
      transaction: 'bg-purple-50 text-purple-700',
      financial: 'bg-emerald-50 text-emerald-700',
      operational: 'bg-orange-50 text-orange-700',
      temporal: 'bg-cyan-50 text-cyan-700',
      geographic: 'bg-teal-50 text-teal-700',
      system: 'bg-gray-50 text-gray-700',
      unknown: 'bg-red-50 text-red-700'
    };
    return colors[context] || colors.unknown;
  };

  const getQualityScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-600';
    if (score >= 60) return 'text-yellow-600';
    return 'text-red-600';
  };

  return (
    <div className="space-y-6">
      {/* Dataset Overview */}
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Dataset Insights</h3>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-2">Description</h4>
            <p className="text-sm text-gray-600">{enhancedMetadata.dataset_description}</p>
          </div>
          
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-2">Business Domain</h4>
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
              {enhancedMetadata.business_domain}
            </span>
          </div>
        </div>

        <div className="mt-4">
          <h4 className="text-sm font-medium text-gray-700 mb-2">Suggested Use Cases</h4>
          <div className="flex flex-wrap gap-2">
            {enhancedMetadata.suggested_use_cases.map((useCase: string, index: number) => (
              <span
                key={index}
                className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800"
              >
                {useCase}
              </span>
            ))}
          </div>
        </div>

        <div className="mt-4 flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className="text-sm text-gray-600">
              Overall Confidence: <span className="font-medium">{(enhancedMetadata.overall_confidence * 100).toFixed(1)}%</span>
            </div>
            <div className="text-sm text-gray-600">
              LLM Available: <span className={`font-medium ${enhancedMetadata.llm_available ? 'text-green-600' : 'text-red-600'}`}>
                {enhancedMetadata.llm_available ? 'Yes' : 'No'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Column Metadata */}
      <div className="bg-white rounded-lg border border-gray-200">
        <div className="px-6 py-4 border-b border-gray-200">
          <h3 className="text-lg font-semibold text-gray-900">Column Metadata</h3>
          <p className="text-sm text-gray-600 mt-1">
            AI-generated descriptions and classifications for each column
          </p>
        </div>

        <div className="divide-y divide-gray-200">
          {enhancedMetadata.column_metadata.map((column: any) => (
            <div key={column.name} className="p-6">
              {editingColumn === column.name ? (
                /* Edit Form */
                <div className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Display Name
                      </label>
                      <input
                        type="text"
                        value={editForm.display_name}
                        onChange={(e) => setEditForm({ ...editForm, display_name: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Semantic Type
                      </label>
                      <select
                        value={editForm.semantic_type}
                        onChange={(e) => setEditForm({ ...editForm, semantic_type: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                      >
                        <option value="identifier">Identifier</option>
                        <option value="measure">Measure</option>
                        <option value="dimension">Dimension</option>
                        <option value="date_time">Date/Time</option>
                        <option value="category">Category</option>
                        <option value="text_content">Text Content</option>
                        <option value="flag">Flag</option>
                        <option value="foreign_key">Foreign Key</option>
                        <option value="unknown">Unknown</option>
                      </select>
                    </div>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Description
                    </label>
                    <textarea
                      value={editForm.description}
                      onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
                      rows={3}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Business Context
                    </label>
                    <select
                      value={editForm.business_context}
                      onChange={(e) => setEditForm({ ...editForm, business_context: e.target.value })}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    >
                      <option value="customer">Customer</option>
                      <option value="product">Product</option>
                      <option value="transaction">Transaction</option>
                      <option value="financial">Financial</option>
                      <option value="operational">Operational</option>
                      <option value="temporal">Temporal</option>
                      <option value="geographic">Geographic</option>
                      <option value="system">System</option>
                      <option value="unknown">Unknown</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Business Rules (one per line)
                    </label>
                    <textarea
                      value={editForm.business_rules}
                      onChange={(e) => setEditForm({ ...editForm, business_rules: e.target.value })}
                      rows={3}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                      placeholder="Enter business rules, one per line..."
                    />
                  </div>

                  <div className="flex space-x-3">
                    <button
                      onClick={handleSaveEdit}
                      disabled={isUpdating}
                      className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
                    >
                      {isUpdating ? 'Saving...' : 'Save Changes'}
                    </button>
                    <button
                      onClick={handleCancelEdit}
                      className="px-4 py-2 bg-gray-300 text-gray-700 rounded-lg hover:bg-gray-400"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                /* Display Mode */
                <div>
                  <div className="flex items-start justify-between mb-3">
                    <div>
                      <h4 className="text-lg font-medium text-gray-900">{column.display_name}</h4>
                      <p className="text-sm text-gray-500">Column: {column.name}</p>
                    </div>
                    <button
                      onClick={() => handleEditColumn(column.name)}
                      className="text-sm text-blue-600 hover:text-blue-800"
                    >
                      Edit
                    </button>
                  </div>

                  <p className="text-sm text-gray-700 mb-4">{column.description}</p>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                    <div>
                      <span className="text-xs font-medium text-gray-500 uppercase tracking-wide">Semantic Type</span>
                      <div className="mt-1">
                        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getSemanticTypeColor(column.semantic_type)}`}>
                          {column.semantic_type.replace('_', ' ')}
                        </span>
                      </div>
                    </div>

                    <div>
                      <span className="text-xs font-medium text-gray-500 uppercase tracking-wide">Business Context</span>
                      <div className="mt-1">
                        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getBusinessContextColor(column.business_context)}`}>
                          {column.business_context}
                        </span>
                      </div>
                    </div>

                    <div>
                      <span className="text-xs font-medium text-gray-500 uppercase tracking-wide">Quality Score</span>
                      <div className="mt-1">
                        <span className={`text-sm font-medium ${getQualityScoreColor(column.quality_score)}`}>
                          {column.quality_score.toFixed(1)}%
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Technical Details */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                    <div>
                      <span className="font-medium text-gray-700">Data Type:</span> {column.data_type}
                    </div>
                    <div>
                      <span className="font-medium text-gray-700">Nullable:</span> {column.is_nullable ? 'Yes' : 'No'}
                    </div>
                    <div>
                      <span className="font-medium text-gray-700">Unique:</span> {column.is_unique ? 'Yes' : 'No'}
                    </div>
                    <div>
                      <span className="font-medium text-gray-700">Completeness:</span> {column.completeness.toFixed(1)}%
                    </div>
                  </div>

                  {/* Business Rules */}
                  {column.business_rules.length > 0 && (
                    <div className="mt-4">
                      <span className="text-sm font-medium text-gray-700">Business Rules:</span>
                      <ul className="mt-1 text-sm text-gray-600 list-disc list-inside">
                        {column.business_rules.map((rule: string, index: number) => (
                          <li key={index}>{rule}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Relationships */}
                  {column.relationships.length > 0 && (
                    <div className="mt-4">
                      <span className="text-sm font-medium text-gray-700">Relationships:</span>
                      <ul className="mt-1 text-sm text-gray-600 list-disc list-inside">
                        {column.relationships.map((relationship: string, index: number) => (
                          <li key={index}>{relationship}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Quality Issues */}
                  {column.quality_issues.length > 0 && (
                    <div className="mt-4">
                      <span className="text-sm font-medium text-red-700">Quality Issues:</span>
                      <ul className="mt-1 text-sm text-red-600 list-disc list-inside">
                        {column.quality_issues.map((issue: string, index: number) => (
                          <li key={index}>{issue}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Examples */}
                  {column.examples.length > 0 && (
                    <div className="mt-4">
                      <span className="text-sm font-medium text-gray-700">Example Values:</span>
                      <div className="mt-1 flex flex-wrap gap-1">
                        {column.examples.slice(0, 5).map((example: any, index: number) => (
                          <span
                            key={index}
                            className="inline-flex items-center px-2 py-1 rounded text-xs bg-gray-100 text-gray-800"
                          >
                            {String(example)}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Generation Info */}
                  <div className="mt-4 pt-4 border-t border-gray-100 text-xs text-gray-500">
                    Generated by: {column.generated_by} | 
                    Confidence: {(column.confidence_score * 100).toFixed(1)}% | 
                    {new Date(column.generation_timestamp).toLocaleString()}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default EnhancedMetadataDisplay;