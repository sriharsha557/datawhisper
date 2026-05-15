import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { 
  PlusIcon, 
  TrashIcon, 
  EyeIcon,
  CheckCircleIcon,
  ExclamationTriangleIcon,
  InformationCircleIcon
} from '@heroicons/react/24/outline';
import { KPI, FactTable, Measure } from '../../types';

interface CustomKPIFormProps {
  factTables: FactTable[];
  onSaveKPI: (kpi: Omit<KPI, 'id'>) => void;
  onCancel: () => void;
  onPreviewSQL: (calculation: string, factTable: string) => Promise<string>;
  initialKPI?: Partial<KPI>;
  isEditing?: boolean;
}

interface KPIFormData {
  name: string;
  description: string;
  factTable: string;
  calculation: string;
  measures: string[];
  filters: Record<string, any>;
}

const CustomKPIForm: React.FC<CustomKPIFormProps> = ({
  factTables,
  onSaveKPI,
  onCancel,
  onPreviewSQL,
  initialKPI,
  isEditing = false
}) => {
  const [sqlPreview, setSqlPreview] = useState<string>('');
  const [isPreviewLoading, setIsPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string>('');
  const [customFilters, setCustomFilters] = useState<Array<{key: string, value: string}>>([]);

  const { register, handleSubmit, watch, setValue, formState: { errors } } = useForm<KPIFormData>({
    defaultValues: {
      name: initialKPI?.name || '',
      description: initialKPI?.description || '',
      factTable: initialKPI?.factTable || '',
      calculation: initialKPI?.calculation || '',
      measures: initialKPI?.measures || [],
      filters: initialKPI?.filters || {}
    }
  });

  const selectedFactTable = watch('factTable');
  const currentCalculation = watch('calculation');
  
  const availableMeasures = factTables.find(ft => ft.name === selectedFactTable)?.measures || [];

  const handlePreviewSQL = async () => {
    if (!currentCalculation || !selectedFactTable) {
      setPreviewError('Please select a fact table and enter a calculation');
      return;
    }

    setIsPreviewLoading(true);
    setPreviewError('');
    
    try {
      const sql = await onPreviewSQL(currentCalculation, selectedFactTable);
      setSqlPreview(sql);
    } catch (error) {
      setPreviewError('Failed to generate SQL preview. Please check your calculation syntax.');
    } finally {
      setIsPreviewLoading(false);
    }
  };

  const addCustomFilter = () => {
    setCustomFilters([...customFilters, { key: '', value: '' }]);
  };

  const removeCustomFilter = (index: number) => {
    setCustomFilters(customFilters.filter((_, i) => i !== index));
  };

  const updateCustomFilter = (index: number, field: 'key' | 'value', value: string) => {
    const updated = [...customFilters];
    updated[index][field] = value;
    setCustomFilters(updated);
  };

  const onSubmit = (data: KPIFormData) => {
    // Convert custom filters to filters object
    const filters = customFilters.reduce((acc, filter) => {
      if (filter.key && filter.value) {
        acc[filter.key] = filter.value;
      }
      return acc;
    }, {} as Record<string, any>);

    const kpi: Omit<KPI, 'id'> = {
      name: data.name,
      description: data.description,
      calculation: data.calculation,
      factTable: data.factTable,
      measures: data.measures,
      filters: Object.keys(filters).length > 0 ? filters : undefined
    };

    onSaveKPI(kpi);
  };

  const calculationExamples = [
    {
      name: 'Total Revenue',
      calculation: 'SUM(revenue_amount)',
      description: 'Sum of all revenue amounts'
    },
    {
      name: 'Average Order Value',
      calculation: 'SUM(order_total) / COUNT(DISTINCT order_id)',
      description: 'Average value per order'
    },
    {
      name: 'Conversion Rate',
      calculation: 'COUNT(DISTINCT converted_users) / COUNT(DISTINCT total_users) * 100',
      description: 'Percentage of users who converted'
    },
    {
      name: 'Monthly Growth Rate',
      calculation: '(SUM(current_month) - SUM(previous_month)) / SUM(previous_month) * 100',
      description: 'Month-over-month growth percentage'
    }
  ];

  return (
    <div className="bg-white border border-gray-200 rounded-lg">
      <div className="px-6 py-4 border-b border-gray-200">
        <h3 className="text-lg font-medium text-gray-900">
          {isEditing ? 'Edit KPI' : 'Create Custom KPI'}
        </h3>
        <p className="text-sm text-gray-500 mt-1">
          Define a custom KPI with your own calculation logic and business rules.
        </p>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="p-6 space-y-6">
        {/* Basic Information */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label htmlFor="name" className="block text-sm font-medium text-gray-700">
              KPI Name *
            </label>
            <input
              type="text"
              id="name"
              {...register('name', { required: 'KPI name is required' })}
              className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
              placeholder="e.g., Monthly Revenue Growth"
            />
            {errors.name && (
              <p className="mt-1 text-sm text-red-600">{errors.name.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="factTable" className="block text-sm font-medium text-gray-700">
              Fact Table *
            </label>
            <select
              id="factTable"
              {...register('factTable', { required: 'Please select a fact table' })}
              className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
            >
              <option value="">Select a fact table</option>
              {factTables.map((factTable) => (
                <option key={factTable.name} value={factTable.name}>
                  {factTable.name}
                </option>
              ))}
            </select>
            {errors.factTable && (
              <p className="mt-1 text-sm text-red-600">{errors.factTable.message}</p>
            )}
          </div>
        </div>

        <div>
          <label htmlFor="description" className="block text-sm font-medium text-gray-700">
            Description
          </label>
          <textarea
            id="description"
            {...register('description')}
            rows={3}
            className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
            placeholder="Describe what this KPI measures and how it should be interpreted..."
          />
        </div>

        {/* Calculation Logic */}
        <div>
          <label htmlFor="calculation" className="block text-sm font-medium text-gray-700 mb-2">
            Calculation Logic *
          </label>
          <textarea
            id="calculation"
            {...register('calculation', { required: 'Calculation logic is required' })}
            rows={4}
            className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 font-mono text-sm"
            placeholder="e.g., SUM(revenue_amount) / COUNT(DISTINCT customer_id)"
          />
          {errors.calculation && (
            <p className="mt-1 text-sm text-red-600">{errors.calculation.message}</p>
          )}
          
          <div className="mt-2 flex space-x-2">
            <button
              type="button"
              onClick={handlePreviewSQL}
              disabled={isPreviewLoading || !currentCalculation || !selectedFactTable}
              className="inline-flex items-center px-3 py-1 border border-gray-300 rounded text-sm text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
            >
              <EyeIcon className="h-4 w-4 mr-1" />
              {isPreviewLoading ? 'Generating...' : 'Preview SQL'}
            </button>
          </div>
        </div>

        {/* SQL Preview */}
        {sqlPreview && (
          <div className="p-4 bg-gray-50 border border-gray-200 rounded-md">
            <h5 className="text-sm font-medium text-gray-900 mb-2">Generated SQL Preview</h5>
            <pre className="text-sm text-gray-800 font-mono whitespace-pre-wrap overflow-x-auto">
              {sqlPreview}
            </pre>
          </div>
        )}

        {/* Preview Error */}
        {previewError && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-md">
            <div className="flex">
              <ExclamationTriangleIcon className="h-5 w-5 text-red-400" />
              <div className="ml-3">
                <p className="text-sm text-red-700">{previewError}</p>
              </div>
            </div>
          </div>
        )}

        {/* Available Measures */}
        {selectedFactTable && availableMeasures.length > 0 && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Available Measures
            </label>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              {availableMeasures.map((measure) => (
                <label key={measure.name} className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    value={measure.name}
                    {...register('measures')}
                    className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                  />
                  <span className="text-sm text-gray-900">
                    {measure.name} ({measure.aggregationType})
                  </span>
                </label>
              ))}
            </div>
          </div>
        )}

        {/* Custom Filters */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <label className="block text-sm font-medium text-gray-700">
              Custom Filters (Optional)
            </label>
            <button
              type="button"
              onClick={addCustomFilter}
              className="inline-flex items-center px-2 py-1 border border-gray-300 rounded text-sm text-gray-700 bg-white hover:bg-gray-50"
            >
              <PlusIcon className="h-4 w-4 mr-1" />
              Add Filter
            </button>
          </div>
          
          {customFilters.map((filter, index) => (
            <div key={index} className="flex items-center space-x-2 mb-2">
              <input
                type="text"
                value={filter.key}
                onChange={(e) => updateCustomFilter(index, 'key', e.target.value)}
                placeholder="Filter name (e.g., region)"
                className="flex-1 border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 text-sm"
              />
              <input
                type="text"
                value={filter.value}
                onChange={(e) => updateCustomFilter(index, 'value', e.target.value)}
                placeholder="Filter value (e.g., 'North America')"
                className="flex-1 border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 text-sm"
              />
              <button
                type="button"
                onClick={() => removeCustomFilter(index)}
                className="p-2 text-red-600 hover:bg-red-100 rounded-md"
              >
                <TrashIcon className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>

        {/* Calculation Examples */}
        <div className="p-4 bg-blue-50 border border-blue-200 rounded-md">
          <div className="flex items-start space-x-2">
            <InformationCircleIcon className="h-5 w-5 text-blue-500 mt-0.5" />
            <div>
              <h5 className="text-sm font-medium text-blue-800">Calculation Examples</h5>
              <div className="mt-2 space-y-2">
                {calculationExamples.map((example, index) => (
                  <div key={index} className="text-sm">
                    <div className="font-medium text-blue-800">{example.name}:</div>
                    <code className="text-blue-700 bg-blue-100 px-1 rounded text-xs">
                      {example.calculation}
                    </code>
                    <div className="text-blue-600 text-xs mt-1">{example.description}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Form Actions */}
        <div className="flex justify-end space-x-3 pt-6 border-t border-gray-200">
          <button
            type="button"
            onClick={onCancel}
            className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            className="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
          >
            {isEditing ? 'Update KPI' : 'Create KPI'}
          </button>
        </div>
      </form>
    </div>
  );
};

export default CustomKPIForm;