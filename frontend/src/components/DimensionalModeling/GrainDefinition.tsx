import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { 
  ExclamationTriangleIcon, 
  CheckCircleIcon, 
  InformationCircleIcon,
  CubeIcon
} from '@heroicons/react/24/outline';
import { FactTable } from '../../types';

interface GrainDefinitionProps {
  factTables: FactTable[];
  onUpdateGrain: (factTableName: string, grain: string[]) => void;
  onValidateGrain: (factTableName: string, grain: string[]) => Promise<ValidationResult>;
  availableColumns: Record<string, string[]>; // factTableName -> column names
}

interface ValidationResult {
  isValid: boolean;
  message: string;
  suggestions?: string[];
}

interface GrainFormData {
  grainColumns: string[];
  description: string;
}

const GrainDefinition: React.FC<GrainDefinitionProps> = ({
  factTables,
  onUpdateGrain,
  onValidateGrain,
  availableColumns
}) => {
  const [selectedFactTable, setSelectedFactTable] = useState<string>(
    factTables.length > 0 ? factTables[0].name : ''
  );
  const [validationResult, setValidationResult] = useState<ValidationResult | null>(null);
  const [isValidating, setIsValidating] = useState(false);

  const { register, handleSubmit, watch, setValue, formState: { errors } } = useForm<GrainFormData>();

  const selectedTable = factTables.find(ft => ft.name === selectedFactTable);
  const columns = availableColumns[selectedFactTable] || [];

  const handleValidateGrain = async (grain: string[]) => {
    if (grain.length === 0) {
      setValidationResult({
        isValid: false,
        message: 'Please select at least one column for the grain definition.'
      });
      return;
    }

    setIsValidating(true);
    try {
      const result = await onValidateGrain(selectedFactTable, grain);
      setValidationResult(result);
    } catch (error) {
      setValidationResult({
        isValid: false,
        message: 'Failed to validate grain. Please try again.'
      });
    } finally {
      setIsValidating(false);
    }
  };

  const onSubmit = (data: GrainFormData) => {
    if (validationResult?.isValid) {
      onUpdateGrain(selectedFactTable, data.grainColumns);
    }
  };

  const getGrainStatus = (factTable: FactTable) => {
    if (!factTable.grain || factTable.grain.length === 0) {
      return { status: 'missing', color: 'text-red-600', icon: ExclamationTriangleIcon };
    }
    return { status: 'defined', color: 'text-green-600', icon: CheckCircleIcon };
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="flex items-center space-x-2 mb-4">
          <CubeIcon className="h-6 w-6 text-blue-500" />
          <h3 className="text-lg font-medium text-gray-900">Grain Definition</h3>
        </div>
        <p className="text-sm text-gray-600">
          Define the grain (level of detail) for each fact table. The grain determines what each row 
          in the fact table represents and is crucial for accurate analysis.
        </p>
        
        {/* Grain Status Overview */}
        <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-4">
          {factTables.map((factTable) => {
            const status = getGrainStatus(factTable);
            const StatusIcon = status.icon;
            
            return (
              <div
                key={factTable.name}
                className={`
                  p-3 border rounded-lg cursor-pointer transition-colors
                  ${selectedFactTable === factTable.name ? 'border-blue-500 bg-blue-50' : 'border-gray-200 hover:border-gray-300'}
                `}
                onClick={() => setSelectedFactTable(factTable.name)}
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-gray-900 truncate">
                    {factTable.name}
                  </span>
                  <StatusIcon className={`h-4 w-4 ${status.color}`} />
                </div>
                <p className="text-xs text-gray-500 mt-1">
                  {factTable.grain && factTable.grain.length > 0 
                    ? `Grain: ${factTable.grain.join(', ')}`
                    : 'Grain not defined'
                  }
                </p>
              </div>
            );
          })}
        </div>
      </div>

      {/* Grain Definition Form */}
      {selectedFactTable && (
        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <div className="flex items-center justify-between mb-4">
            <h4 className="text-md font-medium text-gray-900">
              Define Grain for {selectedFactTable}
            </h4>
            {selectedTable?.grain && selectedTable.grain.length > 0 && (
              <span className="text-sm text-green-600 font-medium">
                ✓ Grain Defined
              </span>
            )}
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
            {/* Column Selection */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-3">
                Select Grain Columns
              </label>
              <p className="text-sm text-gray-500 mb-4">
                Choose the columns that uniquely identify each row in the fact table. 
                This typically includes dimension foreign keys and any degenerate dimensions.
              </p>
              
              <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                {columns.map((column) => (
                  <label key={column} className="flex items-center space-x-2">
                    <input
                      type="checkbox"
                      value={column}
                      {...register('grainColumns', {
                        required: 'Please select at least one column'
                      })}
                      className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                    />
                    <span className="text-sm text-gray-900">{column}</span>
                  </label>
                ))}
              </div>
              
              {errors.grainColumns && (
                <p className="mt-2 text-sm text-red-600">{errors.grainColumns.message}</p>
              )}
            </div>

            {/* Description */}
            <div>
              <label htmlFor="description" className="block text-sm font-medium text-gray-700">
                Grain Description
              </label>
              <textarea
                id="description"
                {...register('description')}
                rows={3}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
                placeholder="Describe what each row in this fact table represents (e.g., 'One row per customer per day per product')"
              />
            </div>

            {/* Validation */}
            <div className="flex space-x-3">
              <button
                type="button"
                onClick={() => {
                  const grainColumns = watch('grainColumns') || [];
                  handleValidateGrain(grainColumns);
                }}
                disabled={isValidating}
                className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
              >
                {isValidating ? 'Validating...' : 'Validate Grain'}
              </button>
              
              <button
                type="submit"
                disabled={!validationResult?.isValid}
                className="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Save Grain Definition
              </button>
            </div>
          </form>

          {/* Validation Results */}
          {validationResult && (
            <div className={`
              mt-6 p-4 rounded-md border
              ${validationResult.isValid 
                ? 'bg-green-50 border-green-200' 
                : 'bg-red-50 border-red-200'
              }
            `}>
              <div className="flex items-start space-x-2">
                {validationResult.isValid ? (
                  <CheckCircleIcon className="h-5 w-5 text-green-500 mt-0.5" />
                ) : (
                  <ExclamationTriangleIcon className="h-5 w-5 text-red-500 mt-0.5" />
                )}
                <div>
                  <h5 className={`
                    text-sm font-medium
                    ${validationResult.isValid ? 'text-green-800' : 'text-red-800'}
                  `}>
                    {validationResult.isValid ? 'Valid Grain Definition' : 'Invalid Grain Definition'}
                  </h5>
                  <p className={`
                    text-sm mt-1
                    ${validationResult.isValid ? 'text-green-700' : 'text-red-700'}
                  `}>
                    {validationResult.message}
                  </p>
                  
                  {validationResult.suggestions && validationResult.suggestions.length > 0 && (
                    <div className="mt-3">
                      <p className="text-sm font-medium text-gray-800">Suggestions:</p>
                      <ul className="mt-1 text-sm text-gray-700 list-disc list-inside">
                        {validationResult.suggestions.map((suggestion, index) => (
                          <li key={index}>{suggestion}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Grain Guidelines */}
          <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-md">
            <div className="flex items-start space-x-2">
              <InformationCircleIcon className="h-5 w-5 text-blue-500 mt-0.5" />
              <div>
                <h5 className="text-sm font-medium text-blue-800">Grain Definition Guidelines</h5>
                <ul className="mt-2 text-sm text-blue-700 space-y-1">
                  <li>• Include all dimension foreign keys that determine uniqueness</li>
                  <li>• Consider time dimensions (date, hour, etc.) if applicable</li>
                  <li>• Include degenerate dimensions (transaction IDs, order numbers)</li>
                  <li>• Ensure the grain is atomic (lowest level of detail needed)</li>
                  <li>• Avoid including measures in the grain definition</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* No Fact Tables */}
      {factTables.length === 0 && (
        <div className="bg-white border border-gray-200 rounded-lg p-8 text-center">
          <ExclamationTriangleIcon className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">No Fact Tables</h3>
          <p className="mt-1 text-sm text-gray-500">
            Please define fact tables in your dimensional model before setting grain definitions.
          </p>
        </div>
      )}
    </div>
  );
};

export default GrainDefinition;