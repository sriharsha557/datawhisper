import React from 'react';
import CustomKPIForm from './CustomKPIForm';
import KPISuggestions from './KPISuggestions';
import { KPI, FactTable } from '../../types';

interface KPIDefinitionStepProps {
  factTables: FactTable[];
  kpis: KPI[];
  onAddKPI: (kpi: Omit<KPI, 'id'>) => void;
  onUpdateKPI: (id: string, kpi: Partial<KPI>) => void;
  onDeleteKPI: (id: string) => void;
  onPreviewSQL: (calculation: string, factTable: string) => Promise<string>;
}

export const KPIDefinitionStep: React.FC<KPIDefinitionStepProps> = ({
  factTables,
  kpis,
  onAddKPI,
  onUpdateKPI,
  onDeleteKPI,
  onPreviewSQL,
}) => {
  const [showCustomForm, setShowCustomForm] = React.useState(false);
  const [editingKPI, setEditingKPI] = React.useState<KPI | null>(null);
  const [kpiSuggestions, setKpiSuggestions] = React.useState<any[]>([]);

  // Generate KPI suggestions from fact tables
  React.useEffect(() => {
    const suggestions = factTables.flatMap((factTable) => {
      const basicSuggestions = factTable.measures.map((measure, index) => ({
        id: `${factTable.name}-${measure}-${index}`,
        name: `Total ${measure}`,
        description: `Sum of ${measure} across all records in ${factTable.name}`,
        calculation: `SUM(${measure})`,
        factTable: factTable.name,
        measures: [measure],
        category: 'basic' as const,
        confidence: 0.9,
        businessContext: `Aggregate metric for ${measure} analysis`,
        isAccepted: false,
        isRejected: false,
      }));

      return basicSuggestions;
    });

    setKpiSuggestions(suggestions);
  }, [factTables]);

  const handleAcceptSuggestion = (suggestionId: string) => {
    const suggestion = kpiSuggestions.find(s => s.id === suggestionId);
    if (suggestion) {
      onAddKPI({
        name: suggestion.name,
        description: suggestion.description,
        calculation: suggestion.calculation,
        factTable: suggestion.factTable,
        measures: suggestion.measures,
      });
      
      // Mark as accepted
      setKpiSuggestions(prev => 
        prev.map(s => s.id === suggestionId ? { ...s, isAccepted: true } : s)
      );
    }
  };

  const handleRejectSuggestion = (suggestionId: string) => {
    setKpiSuggestions(prev => 
      prev.map(s => s.id === suggestionId ? { ...s, isRejected: true } : s)
    );
  };

  const handleCustomizeSuggestion = (suggestionId: string) => {
    const suggestion = kpiSuggestions.find(s => s.id === suggestionId);
    if (suggestion) {
      // Convert suggestion to KPI format for editing
      const kpiToEdit: KPI = {
        id: suggestion.id,
        name: suggestion.name,
        description: suggestion.description,
        calculation: suggestion.calculation,
        factTable: suggestion.factTable,
        measures: suggestion.measures,
      };
      setEditingKPI(kpiToEdit);
      setShowCustomForm(true);
    }
  };

  const handleCreateCustomKPI = () => {
    setShowCustomForm(true);
    setEditingKPI(null);
  };

  const handleSaveKPI = (kpi: Omit<KPI, 'id'>) => {
    if (editingKPI) {
      onUpdateKPI(editingKPI.id, kpi);
      setEditingKPI(null);
    } else {
      onAddKPI(kpi);
    }
    setShowCustomForm(false);
  };

  const handleEditKPI = (kpi: KPI) => {
    setEditingKPI(kpi);
    setShowCustomForm(true);
  };

  const handleCancel = () => {
    setShowCustomForm(false);
    setEditingKPI(null);
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Define KPIs</h2>
            <p className="mt-1 text-sm text-gray-600">
              Create and manage key performance indicators based on your dimensional model
            </p>
          </div>
          <button
            onClick={() => setShowCustomForm(true)}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            Add Custom KPI
          </button>
        </div>

        {showCustomForm ? (
          <CustomKPIForm
            factTables={factTables}
            onSaveKPI={handleSaveKPI}
            onCancel={handleCancel}
            onPreviewSQL={onPreviewSQL}
            initialKPI={editingKPI || undefined}
            isEditing={!!editingKPI}
          />
        ) : (
          <div className="space-y-6">
            {/* KPI Suggestions */}
            <KPISuggestions
              suggestions={kpiSuggestions}
              onAcceptSuggestion={handleAcceptSuggestion}
              onRejectSuggestion={handleRejectSuggestion}
              onCustomizeKPI={handleCustomizeSuggestion}
              onCreateCustomKPI={handleCreateCustomKPI}
              isLoading={factTables.length === 0}
            />

            {/* Existing KPIs */}
            {kpis.length > 0 && (
              <div className="mt-8">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Your KPIs</h3>
                <div className="space-y-4">
                  {kpis.map((kpi) => (
                    <div
                      key={kpi.id}
                      className="bg-gray-50 rounded-lg p-4 border border-gray-200"
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <h4 className="text-lg font-medium text-gray-900">{kpi.name}</h4>
                          <p className="mt-1 text-sm text-gray-600">{kpi.description}</p>
                          <div className="mt-2 flex items-center gap-4 text-sm">
                            <span className="text-gray-500">
                              Fact Table: <span className="font-medium text-gray-700">{kpi.factTable}</span>
                            </span>
                            <span className="text-gray-500">
                              Calculation: <span className="font-mono text-xs bg-gray-100 px-2 py-1 rounded">{kpi.calculation}</span>
                            </span>
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => handleEditKPI(kpi)}
                            className="px-3 py-1 text-sm text-blue-600 hover:bg-blue-50 rounded transition-colors"
                          >
                            Edit
                          </button>
                          <button
                            onClick={() => onDeleteKPI(kpi.id)}
                            className="px-3 py-1 text-sm text-red-600 hover:bg-red-50 rounded transition-colors"
                          >
                            Delete
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default KPIDefinitionStep;