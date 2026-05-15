import React, { useState, useCallback } from 'react';
import { 
  FunnelIcon, 
  XMarkIcon, 
  PlusIcon
} from '@heroicons/react/24/outline';
import { Dimension, Attribute } from '../../types';

interface FilterValue {
  id: string;
  dimension: string;
  attribute: string;
  operator: 'equals' | 'not_equals' | 'in' | 'not_in' | 'greater_than' | 'less_than' | 'between' | 'contains';
  value: any;
  secondValue?: any; // For 'between' operator
}

interface DimensionalFiltersProps {
  dimensions: Dimension[];
  activeFilters: FilterValue[];
  onFiltersChange: (filters: FilterValue[]) => void;
  availableValues?: Record<string, any[]>; // dimension.attribute -> possible values
  isLoading?: boolean;
}

const DimensionalFilters: React.FC<DimensionalFiltersProps> = ({
  dimensions,
  activeFilters,
  onFiltersChange,
  availableValues = {},
  isLoading = false
}) => {
  const [isAddingFilter, setIsAddingFilter] = useState(false);
  const [newFilter, setNewFilter] = useState<Partial<FilterValue>>({
    operator: 'equals'
  });

  const getAttributeType = (attribute: Attribute) => {
    if (attribute.dataType.includes('date') || attribute.dataType.includes('time')) {
      return 'date';
    }
    if (attribute.dataType.includes('int') || attribute.dataType.includes('float') || attribute.dataType.includes('number')) {
      return 'numeric';
    }
    return 'text';
  };

  const getOperatorsForType = (type: string) => {
    switch (type) {
      case 'numeric':
        return [
          { value: 'equals', label: 'Equals' },
          { value: 'not_equals', label: 'Not Equals' },
          { value: 'greater_than', label: 'Greater Than' },
          { value: 'less_than', label: 'Less Than' },
          { value: 'between', label: 'Between' }
        ];
      case 'date':
        return [
          { value: 'equals', label: 'On Date' },
          { value: 'greater_than', label: 'After' },
          { value: 'less_than', label: 'Before' },
          { value: 'between', label: 'Between Dates' }
        ];
      default:
        return [
          { value: 'equals', label: 'Equals' },
          { value: 'not_equals', label: 'Not Equals' },
          { value: 'contains', label: 'Contains' },
          { value: 'in', label: 'In List' },
          { value: 'not_in', label: 'Not In List' }
        ];
    }
  };

  const addFilter = useCallback(() => {
    if (newFilter.dimension && newFilter.attribute && newFilter.operator && newFilter.value !== undefined) {
      const filter: FilterValue = {
        id: `filter_${Date.now()}`,
        dimension: newFilter.dimension!,
        attribute: newFilter.attribute!,
        operator: newFilter.operator!,
        value: newFilter.value,
        secondValue: newFilter.secondValue
      };
      
      onFiltersChange([...activeFilters, filter]);
      setNewFilter({ operator: 'equals' });
      setIsAddingFilter(false);
    }
  }, [newFilter, activeFilters, onFiltersChange]);

  const removeFilter = useCallback((filterId: string) => {
    onFiltersChange(activeFilters.filter(f => f.id !== filterId));
  }, [activeFilters, onFiltersChange]);

  const updateFilter = useCallback((filterId: string, updates: Partial<FilterValue>) => {
    onFiltersChange(activeFilters.map(f => 
      f.id === filterId ? { ...f, ...updates } : f
    ));
  }, [activeFilters, onFiltersChange]);

  const clearAllFilters = useCallback(() => {
    onFiltersChange([]);
  }, [onFiltersChange]);

  const selectedDimension = dimensions.find(d => d.name === newFilter.dimension);
  const selectedAttribute = selectedDimension?.attributes.find(a => a.name === newFilter.attribute);
  const attributeType = selectedAttribute ? getAttributeType(selectedAttribute) : 'text';
  const availableOperators = getOperatorsForType(attributeType);

  const getAvailableValues = (dimension: string, attribute: string) => {
    const key = `${dimension}.${attribute}`;
    return availableValues[key] || [];
  };

  const formatFilterDisplay = (filter: FilterValue) => {
    const dimension = dimensions.find(d => d.name === filter.dimension);
    const attribute = dimension?.attributes.find(a => a.name === filter.attribute);
    const type = attribute ? getAttributeType(attribute) : 'text';
    
    let valueDisplay = String(filter.value);
    if (filter.operator === 'between' && filter.secondValue) {
      valueDisplay = `${filter.value} - ${filter.secondValue}`;
    } else if (filter.operator === 'in' || filter.operator === 'not_in') {
      valueDisplay = Array.isArray(filter.value) ? filter.value.join(', ') : String(filter.value);
    }

    return {
      dimension: filter.dimension,
      attribute: filter.attribute,
      operator: availableOperators.find(op => op.value === filter.operator)?.label || filter.operator,
      value: valueDisplay,
      type
    };
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg">
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <FunnelIcon className="h-5 w-5 text-gray-500" />
            <h3 className="text-lg font-medium text-gray-900">Dimensional Filters</h3>
            {activeFilters.length > 0 && (
              <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                {activeFilters.length} active
              </span>
            )}
          </div>
          
          <div className="flex space-x-2">
            {activeFilters.length > 0 && (
              <button
                onClick={clearAllFilters}
                className="text-sm text-red-600 hover:text-red-800"
              >
                Clear All
              </button>
            )}
            <button
              onClick={() => setIsAddingFilter(!isAddingFilter)}
              className="inline-flex items-center px-3 py-1 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
            >
              <PlusIcon className="h-4 w-4 mr-1" />
              Add Filter
            </button>
          </div>
        </div>
      </div>

      <div className="p-6">
        {/* Active Filters */}
        {activeFilters.length > 0 && (
          <div className="mb-6">
            <h4 className="text-sm font-medium text-gray-900 mb-3">Active Filters</h4>
            <div className="space-y-2">
              {activeFilters.map((filter) => {
                const display = formatFilterDisplay(filter);
                return (
                  <FilterChip
                    key={filter.id}
                    filter={filter}
                    display={display}
                    onRemove={() => removeFilter(filter.id)}
                    onUpdate={(updates) => updateFilter(filter.id, updates)}
                    dimensions={dimensions}
                    availableValues={availableValues}
                  />
                );
              })}
            </div>
          </div>
        )}

        {/* Add New Filter */}
        {isAddingFilter && (
          <div className="border border-gray-200 rounded-lg p-4 bg-gray-50">
            <h4 className="text-sm font-medium text-gray-900 mb-3">Add New Filter</h4>
            
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              {/* Dimension Selection */}
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  Dimension
                </label>
                <select
                  value={newFilter.dimension || ''}
                  onChange={(e) => setNewFilter({ ...newFilter, dimension: e.target.value, attribute: '' })}
                  className="block w-full border-gray-300 rounded-md shadow-sm text-sm focus:ring-blue-500 focus:border-blue-500"
                >
                  <option value="">Select dimension</option>
                  {dimensions.map((dimension) => (
                    <option key={dimension.name} value={dimension.name}>
                      {dimension.name}
                    </option>
                  ))}
                </select>
              </div>

              {/* Attribute Selection */}
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  Attribute
                </label>
                <select
                  value={newFilter.attribute || ''}
                  onChange={(e) => setNewFilter({ ...newFilter, attribute: e.target.value })}
                  disabled={!newFilter.dimension}
                  className="block w-full border-gray-300 rounded-md shadow-sm text-sm focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-100"
                >
                  <option value="">Select attribute</option>
                  {selectedDimension?.attributes.map((attribute) => (
                    <option key={attribute.name} value={attribute.name}>
                      {attribute.name}
                    </option>
                  ))}
                </select>
              </div>

              {/* Operator Selection */}
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  Operator
                </label>
                <select
                  value={newFilter.operator || 'equals'}
                  onChange={(e) => setNewFilter({ ...newFilter, operator: e.target.value as any })}
                  className="block w-full border-gray-300 rounded-md shadow-sm text-sm focus:ring-blue-500 focus:border-blue-500"
                >
                  {availableOperators.map((operator) => (
                    <option key={operator.value} value={operator.value}>
                      {operator.label}
                    </option>
                  ))}
                </select>
              </div>

              {/* Value Input */}
              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  Value
                </label>
                <FilterValueInput
                  type={attributeType}
                  operator={newFilter.operator || 'equals'}
                  value={newFilter.value}
                  secondValue={newFilter.secondValue}
                  availableValues={newFilter.dimension && newFilter.attribute ? 
                    getAvailableValues(newFilter.dimension, newFilter.attribute) : []}
                  onChange={(value, secondValue) => setNewFilter({ ...newFilter, value, secondValue })}
                />
              </div>
            </div>

            <div className="flex justify-end space-x-2 mt-4">
              <button
                onClick={() => setIsAddingFilter(false)}
                className="px-3 py-1 text-sm text-gray-600 hover:text-gray-800"
              >
                Cancel
              </button>
              <button
                onClick={addFilter}
                disabled={!newFilter.dimension || !newFilter.attribute || newFilter.value === undefined}
                className="px-3 py-1 bg-blue-600 text-white rounded text-sm hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Add Filter
              </button>
            </div>
          </div>
        )}

        {/* Empty State */}
        {activeFilters.length === 0 && !isAddingFilter && (
          <div className="text-center py-8">
            <FunnelIcon className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-2 text-sm font-medium text-gray-900">No filters applied</h3>
            <p className="mt-1 text-sm text-gray-500">
              Add filters to narrow down your data analysis.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

// Filter Chip Component
interface FilterChipProps {
  filter: FilterValue;
  display: any;
  onRemove: () => void;
  onUpdate: (updates: Partial<FilterValue>) => void;
  dimensions: Dimension[];
  availableValues: Record<string, any[]>;
}

const FilterChip: React.FC<FilterChipProps> = ({ filter, display, onRemove }) => {
  return (
    <div className="inline-flex items-center space-x-2 px-3 py-2 bg-blue-100 text-blue-800 rounded-full text-sm">
      <span className="font-medium">{display.dimension}.{display.attribute}</span>
      <span className="text-blue-600">{display.operator}</span>
      <span className="font-medium">{display.value}</span>
      <button
        onClick={onRemove}
        className="ml-2 text-blue-600 hover:text-blue-800"
      >
        <XMarkIcon className="h-4 w-4" />
      </button>
    </div>
  );
};

// Filter Value Input Component
interface FilterValueInputProps {
  type: string;
  operator: string;
  value: any;
  secondValue?: any;
  availableValues: any[];
  onChange: (value: any, secondValue?: any) => void;
}

const FilterValueInput: React.FC<FilterValueInputProps> = ({
  type,
  operator,
  value,
  secondValue,
  availableValues,
  onChange
}) => {
  if (operator === 'in' || operator === 'not_in') {
    return (
      <select
        multiple
        value={Array.isArray(value) ? value : []}
        onChange={(e) => {
          const selected = Array.from(e.target.selectedOptions, option => option.value);
          onChange(selected);
        }}
        className="block w-full border-gray-300 rounded-md shadow-sm text-sm focus:ring-blue-500 focus:border-blue-500"
        size={Math.min(availableValues.length, 4)}
      >
        {availableValues.map((val, index) => (
          <option key={index} value={val}>
            {String(val)}
          </option>
        ))}
      </select>
    );
  }

  if (operator === 'between') {
    return (
      <div className="flex space-x-2">
        <input
          type={type === 'date' ? 'date' : type === 'numeric' ? 'number' : 'text'}
          value={value || ''}
          onChange={(e) => onChange(e.target.value, secondValue)}
          className="flex-1 border-gray-300 rounded-md shadow-sm text-sm focus:ring-blue-500 focus:border-blue-500"
          placeholder="From"
        />
        <input
          type={type === 'date' ? 'date' : type === 'numeric' ? 'number' : 'text'}
          value={secondValue || ''}
          onChange={(e) => onChange(value, e.target.value)}
          className="flex-1 border-gray-300 rounded-md shadow-sm text-sm focus:ring-blue-500 focus:border-blue-500"
          placeholder="To"
        />
      </div>
    );
  }

  if (availableValues.length > 0) {
    return (
      <select
        value={value || ''}
        onChange={(e) => onChange(e.target.value)}
        className="block w-full border-gray-300 rounded-md shadow-sm text-sm focus:ring-blue-500 focus:border-blue-500"
      >
        <option value="">Select value</option>
        {availableValues.map((val, index) => (
          <option key={index} value={val}>
            {String(val)}
          </option>
        ))}
      </select>
    );
  }

  return (
    <input
      type={type === 'date' ? 'date' : type === 'numeric' ? 'number' : 'text'}
      value={value || ''}
      onChange={(e) => onChange(e.target.value)}
      className="block w-full border-gray-300 rounded-md shadow-sm text-sm focus:ring-blue-500 focus:border-blue-500"
      placeholder="Enter value"
    />
  );
};

export default DimensionalFilters;