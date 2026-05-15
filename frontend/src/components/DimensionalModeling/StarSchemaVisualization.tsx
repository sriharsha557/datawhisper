import React, { useMemo } from 'react';
import { DimensionalModel, FactTable, Dimension } from '../../types';
import { CubeIcon, TableCellsIcon, ArrowRightIcon } from '@heroicons/react/24/outline';

interface StarSchemaVisualizationProps {
  model: DimensionalModel;
  selectedTable?: string;
  onTableSelect?: (tableName: string) => void;
  showDetails?: boolean;
}

const StarSchemaVisualization: React.FC<StarSchemaVisualizationProps> = ({
  model,
  selectedTable,
  onTableSelect,
  showDetails = true
}) => {
  const schemaLayout = useMemo(() => {
    const centerX = 400;
    const centerY = 300;
    const factRadius = 150;
    const dimensionRadius = 250;
    
    // Position fact tables in the center
    const factPositions = model.factTables.map((factTable, index) => {
      const angle = (index * 2 * Math.PI) / Math.max(model.factTables.length, 1);
      return {
        table: factTable,
        x: centerX + Math.cos(angle) * factRadius,
        y: centerY + Math.sin(angle) * factRadius,
        type: 'fact' as const
      };
    });
    
    // Position dimensions around the fact tables
    const dimensionPositions = model.dimensions.map((dimension, index) => {
      const angle = (index * 2 * Math.PI) / Math.max(model.dimensions.length, 1);
      return {
        table: dimension,
        x: centerX + Math.cos(angle) * dimensionRadius,
        y: centerY + Math.sin(angle) * dimensionRadius,
        type: 'dimension' as const
      };
    });
    
    return {
      facts: factPositions,
      dimensions: dimensionPositions,
      relationships: model.relationships
    };
  }, [model]);

  const getConnectionPath = (fromX: number, fromY: number, toX: number, toY: number) => {
    const midX = (fromX + toX) / 2;
    const midY = (fromY + toY) / 2;
    return `M ${fromX} ${fromY} Q ${midX} ${midY} ${toX} ${toY}`;
  };

  const handleTableClick = (tableName: string) => {
    if (onTableSelect) {
      onTableSelect(tableName);
    }
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg">
      <div className="px-6 py-4 border-b border-gray-200">
        <h3 className="text-lg font-medium text-gray-900">Star Schema Visualization</h3>
        <p className="text-sm text-gray-500 mt-1">
          Interactive view of your dimensional model showing fact tables, dimensions, and relationships
        </p>
      </div>

      <div className="p-6">
        {/* Schema SVG */}
        <div className="relative bg-gray-50 border border-gray-200 rounded-lg overflow-hidden">
          <svg width="800" height="600" className="w-full h-auto">
            {/* Grid Background */}
            <defs>
              <pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">
                <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#e5e7eb" strokeWidth="1" opacity="0.5"/>
              </pattern>
              
              {/* Arrow markers */}
              <marker
                id="arrowhead"
                markerWidth="10"
                markerHeight="7"
                refX="9"
                refY="3.5"
                orient="auto"
              >
                <polygon points="0 0, 10 3.5, 0 7" fill="#6B7280" />
              </marker>
            </defs>
            
            <rect width="100%" height="100%" fill="url(#grid)" />
            
            {/* Relationships */}
            {schemaLayout.relationships.map((relationship, index) => {
              const fromTable = schemaLayout.facts.find(f => f.table.name === relationship.fromTable) ||
                              schemaLayout.dimensions.find(d => d.table.name === relationship.fromTable);
              const toTable = schemaLayout.facts.find(f => f.table.name === relationship.toTable) ||
                            schemaLayout.dimensions.find(d => d.table.name === relationship.toTable);
              
              if (!fromTable || !toTable) return null;
              
              return (
                <g key={index}>
                  <line
                    x1={fromTable.x + 75}
                    y1={fromTable.y + 40}
                    x2={toTable.x + 75}
                    y2={toTable.y + 40}
                    stroke="#6B7280"
                    strokeWidth="2"
                    markerEnd="url(#arrowhead)"
                    className="hover:stroke-blue-500 transition-colors"
                  />
                  <text
                    x={(fromTable.x + toTable.x) / 2 + 75}
                    y={(fromTable.y + toTable.y) / 2 + 35}
                    className="text-xs fill-gray-600 pointer-events-none"
                    textAnchor="middle"
                  >
                    {relationship.fromColumn}
                  </text>
                </g>
              );
            })}
            
            {/* Fact Tables */}
            {schemaLayout.facts.map((factPosition, index) => (
              <FactTableNode
                key={index}
                factTable={factPosition.table}
                x={factPosition.x}
                y={factPosition.y}
                isSelected={selectedTable === factPosition.table.name}
                onClick={() => handleTableClick(factPosition.table.name)}
                showDetails={showDetails}
              />
            ))}
            
            {/* Dimensions */}
            {schemaLayout.dimensions.map((dimensionPosition, index) => (
              <DimensionNode
                key={index}
                dimension={dimensionPosition.table}
                x={dimensionPosition.x}
                y={dimensionPosition.y}
                isSelected={selectedTable === dimensionPosition.table.name}
                onClick={() => handleTableClick(dimensionPosition.table.name)}
                showDetails={showDetails}
              />
            ))}
          </svg>
          
          {/* Empty State */}
          {model.factTables.length === 0 && model.dimensions.length === 0 && (
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="text-center">
                <CubeIcon className="mx-auto h-16 w-16 text-gray-400" />
                <h3 className="mt-4 text-lg font-medium text-gray-900">No Schema Defined</h3>
                <p className="mt-2 text-sm text-gray-500">
                  Add fact tables and dimensions to see your star schema visualization.
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Legend */}
        <div className="mt-6 flex items-center justify-center space-x-8">
          <div className="flex items-center space-x-2">
            <div className="w-4 h-4 bg-blue-500 rounded"></div>
            <span className="text-sm text-gray-700">Fact Tables</span>
          </div>
          <div className="flex items-center space-x-2">
            <div className="w-4 h-4 bg-green-500 rounded"></div>
            <span className="text-sm text-gray-700">Dimensions</span>
          </div>
          <div className="flex items-center space-x-2">
            <ArrowRightIcon className="w-4 h-4 text-gray-600" />
            <span className="text-sm text-gray-700">Relationships</span>
          </div>
        </div>

        {/* Selected Table Details */}
        {selectedTable && showDetails && (
          <div className="mt-6 p-4 bg-gray-50 border border-gray-200 rounded-lg">
            <TableDetails
              model={model}
              tableName={selectedTable}
            />
          </div>
        )}
      </div>
    </div>
  );
};

interface FactTableNodeProps {
  factTable: FactTable;
  x: number;
  y: number;
  isSelected: boolean;
  onClick: () => void;
  showDetails: boolean;
}

const FactTableNode: React.FC<FactTableNodeProps> = ({
  factTable,
  x,
  y,
  isSelected,
  onClick,
  showDetails
}) => (
  <g onClick={onClick} className="cursor-pointer">
    <rect
      x={x}
      y={y}
      width="150"
      height="80"
      rx="8"
      fill={isSelected ? "#dbeafe" : "#ffffff"}
      stroke={isSelected ? "#3b82f6" : "#d1d5db"}
      strokeWidth={isSelected ? "3" : "2"}
      className="hover:stroke-blue-400 transition-colors"
    />
    
    <rect
      x={x}
      y={y}
      width="150"
      height="25"
      rx="8"
      fill="#3b82f6"
    />
    
    <text
      x={x + 75}
      y={y + 17}
      className="text-sm font-medium fill-white pointer-events-none"
      textAnchor="middle"
    >
      {factTable.name.length > 15 ? `${factTable.name.substring(0, 12)}...` : factTable.name}
    </text>
    
    {showDetails && (
      <>
        <text
          x={x + 10}
          y={y + 40}
          className="text-xs fill-gray-700 pointer-events-none"
        >
          Measures: {factTable.measures.length}
        </text>
        <text
          x={x + 10}
          y={y + 55}
          className="text-xs fill-gray-700 pointer-events-none"
        >
          FKs: {factTable.foreignKeys.length}
        </text>
        <text
          x={x + 10}
          y={y + 70}
          className="text-xs fill-gray-700 pointer-events-none"
        >
          Grain: {factTable.grain.length > 0 ? '✓' : '✗'}
        </text>
      </>
    )}
  </g>
);

interface DimensionNodeProps {
  dimension: Dimension;
  x: number;
  y: number;
  isSelected: boolean;
  onClick: () => void;
  showDetails: boolean;
}

const DimensionNode: React.FC<DimensionNodeProps> = ({
  dimension,
  x,
  y,
  isSelected,
  onClick,
  showDetails
}) => (
  <g onClick={onClick} className="cursor-pointer">
    <rect
      x={x}
      y={y}
      width="150"
      height="80"
      rx="8"
      fill={isSelected ? "#dcfce7" : "#ffffff"}
      stroke={isSelected ? "#22c55e" : "#d1d5db"}
      strokeWidth={isSelected ? "3" : "2"}
      className="hover:stroke-green-400 transition-colors"
    />
    
    <rect
      x={x}
      y={y}
      width="150"
      height="25"
      rx="8"
      fill="#22c55e"
    />
    
    <text
      x={x + 75}
      y={y + 17}
      className="text-sm font-medium fill-white pointer-events-none"
      textAnchor="middle"
    >
      {dimension.name.length > 15 ? `${dimension.name.substring(0, 12)}...` : dimension.name}
    </text>
    
    {showDetails && (
      <>
        <text
          x={x + 10}
          y={y + 40}
          className="text-xs fill-gray-700 pointer-events-none"
        >
          Attributes: {dimension.attributes.length}
        </text>
        <text
          x={x + 10}
          y={y + 55}
          className="text-xs fill-gray-700 pointer-events-none"
        >
          Type: {dimension.dimensionType}
        </text>
        <text
          x={x + 10}
          y={y + 70}
          className="text-xs fill-gray-700 pointer-events-none"
        >
          PK: {dimension.primaryKey ? '✓' : '✗'}
        </text>
      </>
    )}
  </g>
);

interface TableDetailsProps {
  model: DimensionalModel;
  tableName: string;
}

const TableDetails: React.FC<TableDetailsProps> = ({ model, tableName }) => {
  const factTable = model.factTables.find(ft => ft.name === tableName);
  const dimension = model.dimensions.find(d => d.name === tableName);
  const table = factTable || dimension;
  const tableType = factTable ? 'fact' : 'dimension';

  if (!table) return null;

  return (
    <div>
      <div className="flex items-center space-x-2 mb-3">
        {tableType === 'fact' ? (
          <CubeIcon className="h-5 w-5 text-blue-500" />
        ) : (
          <TableCellsIcon className="h-5 w-5 text-green-500" />
        )}
        <h4 className="text-md font-medium text-gray-900">{table.name}</h4>
        <span className={`
          px-2 py-1 text-xs font-medium rounded
          ${tableType === 'fact' ? 'bg-blue-100 text-blue-800' : 'bg-green-100 text-green-800'}
        `}>
          {tableType}
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {factTable && (
          <>
            <div>
              <h5 className="text-sm font-medium text-gray-700 mb-2">Measures</h5>
              <div className="space-y-1">
                {factTable.measures.length > 0 ? (
                  factTable.measures.map((measure, index) => (
                    <div key={index} className="text-sm text-gray-600">
                      {measure.name} ({measure.aggregationType})
                    </div>
                  ))
                ) : (
                  <div className="text-sm text-gray-500 italic">No measures defined</div>
                )}
              </div>
            </div>
            
            <div>
              <h5 className="text-sm font-medium text-gray-700 mb-2">Grain</h5>
              <div className="text-sm text-gray-600">
                {factTable.grain.length > 0 ? (
                  factTable.grain.join(', ')
                ) : (
                  <span className="text-red-600">Not defined</span>
                )}
              </div>
            </div>
          </>
        )}

        {dimension && (
          <>
            <div>
              <h5 className="text-sm font-medium text-gray-700 mb-2">Attributes</h5>
              <div className="space-y-1">
                {dimension.attributes.length > 0 ? (
                  dimension.attributes.map((attribute, index) => (
                    <div key={index} className="text-sm text-gray-600">
                      {attribute.name} {attribute.isKey && <span className="text-blue-600">(Key)</span>}
                    </div>
                  ))
                ) : (
                  <div className="text-sm text-gray-500 italic">No attributes defined</div>
                )}
              </div>
            </div>
            
            <div>
              <h5 className="text-sm font-medium text-gray-700 mb-2">Properties</h5>
              <div className="space-y-1 text-sm text-gray-600">
                <div>Type: {dimension.dimensionType}</div>
                <div>Primary Key: {dimension.primaryKey || 'Not set'}</div>
                <div>Source: {dimension.sourceTable || 'Not specified'}</div>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default StarSchemaVisualization;