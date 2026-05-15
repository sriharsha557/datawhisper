import React, { useState, useEffect } from 'react';
import { DataSource } from '../../types';
import { TableCellsIcon, ChevronDownIcon } from '@heroicons/react/24/outline';
import { dataSourcesApi } from '../../services/api';

interface DataPreviewProps {
  dataSource: DataSource;
  onSheetChange?: (dataSource: DataSource) => void;
}

const DataPreview: React.FC<DataPreviewProps> = ({ dataSource, onSheetChange }) => {
  const [selectedSheet, setSelectedSheet] = useState(dataSource.active_sheet || '');
  const [isChangingSheet, setIsChangingSheet] = useState(false);
  const [error, setError] = useState('');

  // Sync selectedSheet when dataSource.active_sheet changes
  useEffect(() => {
    if (dataSource.active_sheet && dataSource.active_sheet !== selectedSheet) {
      setSelectedSheet(dataSource.active_sheet);
    }
  }, [dataSource.active_sheet]);

  const handleSheetChange = async (sheetName: string) => {
    if (sheetName === selectedSheet) return;

    setIsChangingSheet(true);
    setError('');

    try {
      const response = await dataSourcesApi.changeSheet(dataSource.id, sheetName);
      setSelectedSheet(sheetName);
      if (onSheetChange) {
        onSheetChange(response);
      }
    } catch (err: any) {
      setError(`Failed to change sheet: ${err.message}`);
    } finally {
      setIsChangingSheet(false);
    }
  };

  const previewData = dataSource.preview_data || [];
  const columns = previewData.length > 0 ? Object.keys(previewData[0]) : [];

  return (
    <div className="mt-4 space-y-4">
      {/* Sheet Selector for Excel files */}
      {dataSource.sheets && dataSource.sheets.length > 1 && (
        <div className="flex items-center gap-4 p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <TableCellsIcon className="h-5 w-5 text-blue-600" />
          <div className="flex-1">
            <p className="text-sm font-medium text-blue-900">
              📋 This Excel file has {dataSource.sheets.length} sheets
            </p>
            <p className="text-xs text-blue-700 mt-1">
              Select a sheet to view and analyze its data
            </p>
          </div>
          <div className="relative">
            <select
              value={selectedSheet}
              onChange={(e) => handleSheetChange(e.target.value)}
              disabled={isChangingSheet}
              className="appearance-none bg-white border border-blue-300 rounded-lg px-4 py-2 pr-10 text-sm font-medium text-gray-900 hover:border-blue-400 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed min-w-[150px]"
            >
              {dataSource.sheets.map((sheet) => (
                <option key={sheet} value={sheet}>
                  {sheet}
                </option>
              ))}
            </select>
            <ChevronDownIcon className="absolute right-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-500 pointer-events-none" />
          </div>
        </div>
      )}

      {/* Show sheet info even for single sheet files */}
      {dataSource.sheets && dataSource.sheets.length === 1 && (
        <div className="flex items-center gap-4 p-3 bg-gray-50 border border-gray-200 rounded-lg">
          <TableCellsIcon className="h-5 w-5 text-gray-600" />
          <div className="flex-1">
            <p className="text-sm font-medium text-gray-900">
              📄 Single sheet file: {dataSource.sheets[0]}
            </p>
          </div>
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-md">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* Data Stats */}
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
          <p className="text-sm text-gray-600">Rows</p>
          <p className="text-2xl font-bold text-gray-900">{dataSource.row_count?.toLocaleString() || 0}</p>
        </div>
        <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
          <p className="text-sm text-gray-600">Columns</p>
          <p className="text-2xl font-bold text-gray-900">{dataSource.column_count || 0}</p>
        </div>
        <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
          <p className="text-sm text-gray-600">Active Sheet</p>
          <p className="text-lg font-bold text-gray-900 truncate">{dataSource.active_sheet || 'N/A'}</p>
        </div>
      </div>

      {/* Data Preview Table */}
      {previewData.length > 0 && (
        <div className="border border-gray-200 rounded-lg overflow-hidden">
          <div className="bg-gray-50 px-4 py-3 border-b border-gray-200">
            <h4 className="text-sm font-medium text-gray-900">Data Preview (first 10 rows)</h4>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  {columns.map((column) => (
                    <th
                      key={column}
                      className="px-4 py-3 text-left text-xs font-medium text-gray-700 uppercase tracking-wider whitespace-nowrap"
                    >
                      {column}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {previewData.map((row, rowIndex) => (
                  <tr key={rowIndex} className="hover:bg-gray-50">
                    {columns.map((column) => (
                      <td
                        key={`${rowIndex}-${column}`}
                        className="px-4 py-3 text-sm text-gray-900 whitespace-nowrap max-w-xs truncate"
                        title={String(row[column])}
                      >
                        {row[column] !== null && row[column] !== undefined ? String(row[column]) : '-'}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {previewData.length === 0 && (
        <div className="text-center py-8 bg-gray-50 rounded-lg border border-gray-200">
          <p className="text-gray-500">No preview data available</p>
        </div>
      )}
    </div>
  );
};

export default DataPreview;
