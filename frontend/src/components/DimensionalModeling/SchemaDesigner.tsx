import React, { useState, useCallback } from 'react';
import { 
  CubeIcon, 
  TableCellsIcon, 
  ArrowRightIcon,
  PlusIcon,
  TrashIcon,
  PencilIcon
} from '@heroicons/react/24/outline';
import { DimensionalModel, FactTable, Dimension, Relationship } from '../../types';

interface SchemaDesignerProps {
  model: DimensionalModel;
  onUpdateModel: (model: DimensionalModel) => void;
  isEditable?: boolean;
}

const SchemaDesigner: React.FC<SchemaDesignerProps> = ({
  model,
  onUpdateModel,
  isEditable = true
}) => {
  const [selectedTable, setSelectedTable] = useState<string | null>(null);
  const [isAddingRelationship, setIsAddingRelationship] = useState(false);
  const [newRelationship, setNewRelationship] = useState<Partial<Relationship>>({});

  const handleAddFactTable = useCallback(() => {
    const newFactTable: FactTable = {
      name: `New_Fact_${model.factTables.length + 1}`,
      measures: [],
      foreignKeys: [],
      grain: [],
      sourceTable: ''
    };
    
    onUpdateModel({
      ...model,
      factTables: [...model.factTables, newFactTable]
    });
  }, [model, onUpdateModel]);

  const handleAddDimension = useCallback(() => {
    const newDimension: Dimension = {
      name: `New_Dimension_${model.dimensions.length + 1}`,
      attributes: [],
      primaryKey: '',
      sourceTable: '',
      dimensionType: 'standard'
    };
    
    onUpdateModel({
      ...model,
      dimensions: [...model.dimensions, newDimension]
    });
  }, [model, onUpdateModel]);

  const handleRemoveFactTable = useCallback((index: number) => {
    const updatedFactTables = model.factTables.filter((_, i) => i !== index);
    const updatedRelationships = model.relationships.filter(
      rel => rel.fromTable !== model.factTables[index].name && rel.toTable !== model.factTables[index].name
    );
    
    onUpdateModel({
      ...model,
      factTables: updatedFactTables,
      relationships: updatedRelationships
    });
  }, [model, onUpdateModel]);

  const handleRemoveDimension = useCallback((index: number) => {
    const updatedDimensions = model.dimensions.filter((_, i) => i !== index);
    const updatedRelationships = model.relationships.filter(
      rel => rel.fromTable !== model.dimensions[index].name && rel.toTable !== model.dimensions[index].name
    );
    
    onUpdateModel({
      ...model,
      dimensions: updatedDimensions,
      relationships: updatedRelationships
    });
  }, [model, onUpdateModel]);

  const handleAddRelationship = useCallback(() => {
    if (newRelationship.fromTable && newRelationship.toTable && 
        newRelationship.fromColumn && newRelationship.toColumn) {
      const relationship: Relationship = {
        fromTable: newRelationship.fromTable!,
        toTable: newRelationship.toTable!,
        fromColumn: newRelationship.fromColumn!,
        toColumn: newRelationship.toColumn!,
        relationshipType: newRelationship.relationshipType || 'one_to_many'
      };
      
      onUpdateModel({
        ...model,
        relationships: [...model.relationships, relationship]
      });
      
      setNewRelationship({});
      setIsAddingRelationship(false);
    }
  }, [model, newRelationship, onUpdateModel]);

  const getTablePosition = (tableName: string, type: 'fact' | 'dimension') => {
    // Simple positioning logic - can be enhanced with drag & drop
    if (type === 'fact') {
      const index = model.factTables.findIndex(ft => ft.name === tableName);
      return { x: 50, y: 50 + (index * 200) };
    } else {
      const index = model.dimensions.findIndex(d => d.name === tableName);
      return { x: 400, y: 50 + (index * 150) };
    }
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg">
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-medium text-gray-900">Schema Designer</h3>
            <p className="text-sm text-gray-500 mt-1">
              Design your dimensional model by adding fact tables, dimensions, and relationships
            </p>
          </div>
          
          {isEditable && (
            <div className="flex space-x-2">
              <button
                onClick={handleAddFactTable}
                className="inline-flex items-center px-3 py-2 border border-blue-300 rounded-md text-sm font-medium text-blue-700 bg-blue-50 hover:bg-blue-100"
              >
                <CubeIcon className="h-4 w-4 mr-1" />
                Add Fact Table
              </button>
              <button
                onClick={handleAddDimension}
                className="inline-flex items-center px-3 py-2 border border-green-300 rounded-md text-sm font-medium text-green-700 bg-green-50 hover:bg-green-100"
              >
                <TableCellsIcon className="h-4 w-4 mr-1" />
                Add Dimension
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="p-6">
        {/* Schema Canvas */}
        <div className="relative bg-gray-50 border-2 border-dashed border-gray-300 rounded-lg min-h-96 overflow-auto">
          {/* Fact Tables */}
          <div className="absolute left-4 top-4">
            <h4 className="text-sm font-medium text-gray-700 mb-3">Fact Tables</h4>
            <div className="space-y-4">
              {model.factTables.map((factTable, index) => (
                <FactTableCard
                  key={index}
                  factTable={factTable}
                  isSelected={selectedTable === factTable.name}
                  onSelect={() => setSelectedTable(factTable.name)}
                  onRemove={isEditable ? () => handleRemoveFactTable(index) : undefined}
                  isEditable={isEditable}
                />
              ))}
            </div>
          </div>

          {/* Dimensions */}
          <div className="absolute right-4 top-4">
            <h4 className="text-sm font-medium text-gray-700 mb-3">Dimensions</h4>
            <div className="space-y-4">
              {model.dimensions.map((dimension, index) => (
                <DimensionCard
                  key={index}
                  dimension={dimension}
                  isSelected={selectedTable === dimension.name}
                  onSelect={() => setSelectedTable(dimension.name)}
                  onRemove={isEditable ? () => handleRemoveDimension(index) : undefined}
                  isEditable={isEditable}
                />
              ))}
            </div>
          </div>

          {/* Relationships */}
          <svg className="absolute inset-0 w-full h-full pointer-events-none">
            {model.relationships.map((relationship, index) => {
              const fromPos = getTablePosition(relationship.fromTable, 'fact');
              const toPos = getTablePosition(relationship.toTable, 'dimension');
              
              return (
                <g key={index}>
                  <line
                    x1={fromPos.x + 150}
                    y1={fromPos.y + 50}
                    x2={toPos.x}
                    y2={toPos.y + 50}
                    stroke="#6B7280"
                    strokeWidth="2"
                    markerEnd="url(#arrowhead)"
                  />
                  <text
                    x={(fromPos.x + toPos.x) / 2}
                    y={(fromPos.y + toPos.y) / 2 - 10}
                    className="text-xs fill-gray-600"
                    textAnchor="middle"
                  >
                    {relationship.fromColumn} → {relationship.toColumn}
                  </text>
                </g>
              );
            })}
            
            {/* Arrow marker definition */}
            <defs>
              <marker
                id="arrowhead"
                markerWidth="10"
                markerHeight="7"
                refX="9"
                refY="3.5"
                orient="auto"
              >
                <polygon
                  points="0 0, 10 3.5, 0 7"
                  fill="#6B7280"
                />
              </marker>
            </defs>
          </svg>

          {/* Empty State */}
          {model.factTables.length === 0 && model.dimensions.length === 0 && (
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="text-center">
                <CubeIcon className="mx-auto h-12 w-12 text-gray-400" />
                <h3 className="mt-2 text-sm font-medium text-gray-900">No tables in schema</h3>
                <p className="mt-1 text-sm text-gray-500">
                  Get started by adding fact tables and dimensions to your model.
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Relationship Builder */}
        {isEditable && (
          <div className="mt-6 p-4 bg-gray-50 rounded-lg">
            <div className="flex items-center justify-between mb-4">
              <h4 className="text-sm font-medium text-gray-900">Relationships</h4>
              <button
                onClick={() => setIsAddingRelationship(!isAddingRelationship)}
                className="text-sm text-blue-600 hover:text-blue-800"
              >
                {isAddingRelationship ? 'Cancel' : 'Add Relationship'}
              </button>
            </div>

            {isAddingRelationship && (
              <div className="grid grid-cols-5 gap-4 items-end">
                <div>
                  <label className="block text-xs font-medium text-gray-700">From Table</label>
                  <select
                    value={newRelationship.fromTable || ''}
                    onChange={(e) => setNewRelationship({...newRelationship, fromTable: e.target.value})}
                    className="mt-1 block w-full border-gray-300 rounded-md shadow-sm text-sm"
                  >
                    <option value="">Select table</option>
                    {model.factTables.map(ft => (
                      <option key={ft.name} value={ft.name}>{ft.name}</option>
                    ))}
                  </select>
                </div>
                
                <div>
                  <label className="block text-xs font-medium text-gray-700">From Column</label>
                  <input
                    type="text"
                    value={newRelationship.fromColumn || ''}
                    onChange={(e) => setNewRelationship({...newRelationship, fromColumn: e.target.value})}
                    className="mt-1 block w-full border-gray-300 rounded-md shadow-sm text-sm"
                    placeholder="column_name"
                  />
                </div>
                
                <div>
                  <label className="block text-xs font-medium text-gray-700">To Table</label>
                  <select
                    value={newRelationship.toTable || ''}
                    onChange={(e) => setNewRelationship({...newRelationship, toTable: e.target.value})}
                    className="mt-1 block w-full border-gray-300 rounded-md shadow-sm text-sm"
                  >
                    <option value="">Select table</option>
                    {model.dimensions.map(d => (
                      <option key={d.name} value={d.name}>{d.name}</option>
                    ))}
                  </select>
                </div>
                
                <div>
                  <label className="block text-xs font-medium text-gray-700">To Column</label>
                  <input
                    type="text"
                    value={newRelationship.toColumn || ''}
                    onChange={(e) => setNewRelationship({...newRelationship, toColumn: e.target.value})}
                    className="mt-1 block w-full border-gray-300 rounded-md shadow-sm text-sm"
                    placeholder="column_name"
                  />
                </div>
                
                <button
                  onClick={handleAddRelationship}
                  className="px-3 py-2 bg-blue-600 text-white rounded-md text-sm hover:bg-blue-700"
                >
                  Add
                </button>
              </div>
            )}

            {/* Existing Relationships */}
            {model.relationships.length > 0 && (
              <div className="mt-4 space-y-2">
                {model.relationships.map((relationship, index) => (
                  <div key={index} className="flex items-center justify-between p-2 bg-white rounded border">
                    <span className="text-sm text-gray-900">
                      {relationship.fromTable}.{relationship.fromColumn} → {relationship.toTable}.{relationship.toColumn}
                    </span>
                    <button
                      onClick={() => {
                        const updatedRelationships = model.relationships.filter((_, i) => i !== index);
                        onUpdateModel({...model, relationships: updatedRelationships});
                      }}
                      className="text-red-600 hover:text-red-800"
                    >
                      <TrashIcon className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

interface FactTableCardProps {
  factTable: FactTable;
  isSelected: boolean;
  onSelect: () => void;
  onRemove?: () => void;
  isEditable: boolean;
}

const FactTableCard: React.FC<FactTableCardProps> = ({
  factTable,
  isSelected,
  onSelect,
  onRemove,
  isEditable
}) => (
  <div
    className={`
      w-48 p-3 border-2 rounded-lg cursor-pointer transition-colors
      ${isSelected ? 'border-blue-500 bg-blue-50' : 'border-gray-300 bg-white hover:border-gray-400'}
    `}
    onClick={onSelect}
  >
    <div className="flex items-center justify-between mb-2">
      <div className="flex items-center space-x-2">
        <CubeIcon className="h-4 w-4 text-blue-500" />
        <span className="text-sm font-medium text-gray-900 truncate">{factTable.name}</span>
      </div>
      {isEditable && onRemove && (
        <button
          onClick={(e) => {
            e.stopPropagation();
            onRemove();
          }}
          className="text-red-500 hover:text-red-700"
        >
          <TrashIcon className="h-4 w-4" />
        </button>
      )}
    </div>
    
    <div className="text-xs text-gray-600 space-y-1">
      <div>Measures: {factTable.measures.length}</div>
      <div>Foreign Keys: {factTable.foreignKeys.length}</div>
      <div>Grain: {factTable.grain.length > 0 ? factTable.grain.join(', ') : 'Not defined'}</div>
    </div>
  </div>
);

interface DimensionCardProps {
  dimension: Dimension;
  isSelected: boolean;
  onSelect: () => void;
  onRemove?: () => void;
  isEditable: boolean;
}

const DimensionCard: React.FC<DimensionCardProps> = ({
  dimension,
  isSelected,
  onSelect,
  onRemove,
  isEditable
}) => (
  <div
    className={`
      w-48 p-3 border-2 rounded-lg cursor-pointer transition-colors
      ${isSelected ? 'border-green-500 bg-green-50' : 'border-gray-300 bg-white hover:border-gray-400'}
    `}
    onClick={onSelect}
  >
    <div className="flex items-center justify-between mb-2">
      <div className="flex items-center space-x-2">
        <TableCellsIcon className="h-4 w-4 text-green-500" />
        <span className="text-sm font-medium text-gray-900 truncate">{dimension.name}</span>
      </div>
      {isEditable && onRemove && (
        <button
          onClick={(e) => {
            e.stopPropagation();
            onRemove();
          }}
          className="text-red-500 hover:text-red-700"
        >
          <TrashIcon className="h-4 w-4" />
        </button>
      )}
    </div>
    
    <div className="text-xs text-gray-600 space-y-1">
      <div>Attributes: {dimension.attributes.length}</div>
      <div>Type: {dimension.dimensionType}</div>
      <div>Primary Key: {dimension.primaryKey || 'Not set'}</div>
    </div>
  </div>
);

export default SchemaDesigner;