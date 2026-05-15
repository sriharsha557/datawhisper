import React, { useMemo } from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  LineElement,
  PointElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  ChartOptions
} from 'chart.js';
import { Bar, Line, Pie } from 'react-chartjs-2';
import { ChartConfig } from '../../types';

// Register Chart.js components
ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  LineElement,
  PointElement,
  ArcElement,
  Title,
  Tooltip,
  Legend
);

interface SmartChartRendererProps {
  data: Record<string, any>[];
  config: ChartConfig;
  isLoading?: boolean;
  error?: string;
  onConfigChange?: (config: ChartConfig) => void;
}

const SmartChartRenderer: React.FC<SmartChartRendererProps> = ({
  data,
  config,
  isLoading = false,
  error,
  onConfigChange
}) => {
  const chartData = useMemo(() => {
    if (!data || data.length === 0) return null;

    switch (config.type) {
      case 'bar':
      case 'line':
        return prepareBarLineData(data, config);
      case 'pie':
        return preparePieData(data, config);
      default:
        return null;
    }
  }, [data, config]);

  const chartOptions = useMemo(() => {
    const baseOptions: ChartOptions<any> = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'top' as const,
        },
        title: {
          display: !!config.title,
          text: config.title,
        },
        tooltip: {
          mode: 'index',
          intersect: false,
        }
      },
    };

    if (config.type === 'bar' || config.type === 'line') {
      return {
        ...baseOptions,
        scales: {
          x: {
            display: true,
            title: {
              display: !!config.xAxis,
              text: config.xAxis
            }
          },
          y: {
            display: true,
            title: {
              display: !!config.yAxis,
              text: config.yAxis
            },
            beginAtZero: true
          }
        },
        interaction: {
          mode: 'nearest' as const,
          axis: 'x' as const,
          intersect: false
        }
      };
    }

    return baseOptions;
  }, [config]);

  if (isLoading) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="animate-pulse">
          <div className="h-6 bg-gray-200 rounded w-1/3 mb-4"></div>
          <div className="h-64 bg-gray-200 rounded"></div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="text-center py-8">
          <div className="text-red-500 text-sm">{error}</div>
        </div>
      </div>
    );
  }

  if (!data || data.length === 0) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="text-center py-8">
          <div className="text-gray-500 text-sm">No data available for visualization</div>
        </div>
      </div>
    );
  }

  if (config.type === 'table') {
    return <DataTable data={data} config={config} />;
  }

  if (!chartData) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="text-center py-8">
          <div className="text-gray-500 text-sm">Unable to render chart with current configuration</div>
        </div>
      </div>
    );
  }

  const renderChart = () => {
    switch (config.type) {
      case 'bar':
        return <Bar data={chartData} options={chartOptions} />;
      case 'line':
        return <Line data={chartData} options={chartOptions} />;
      case 'pie':
        return <Pie data={chartData} options={chartOptions} />;
      default:
        return <div>Unsupported chart type</div>;
    }
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg">
      <div className="px-6 py-4 border-b border-gray-200">
        <h3 className="text-lg font-medium text-gray-900">
          {config.title || 'Chart Visualization'}
        </h3>
      </div>
      <div className="p-6">
        <div className="h-96">
          {renderChart()}
        </div>
      </div>
    </div>
  );
};

// Helper function to prepare data for bar and line charts
const prepareBarLineData = (data: Record<string, any>[], config: ChartConfig) => {
  if (!config.xAxis || !config.yAxis) return null;

  const labels = data.map(item => String(item[config.xAxis!]));
  const values = data.map(item => Number(item[config.yAxis!]) || 0);

  // Generate colors
  const backgroundColor = config.type === 'bar' 
    ? generateColors(values.length, 0.8)
    : 'rgba(59, 130, 246, 0.8)';
  
  const borderColor = config.type === 'bar'
    ? generateColors(values.length, 1)
    : 'rgba(59, 130, 246, 1)';

  return {
    labels,
    datasets: [
      {
        label: config.yAxis,
        data: values,
        backgroundColor,
        borderColor,
        borderWidth: 2,
        fill: config.type === 'line' ? false : true,
        tension: config.type === 'line' ? 0.4 : undefined
      }
    ]
  };
};

// Helper function to prepare data for pie charts
const preparePieData = (data: Record<string, any>[], config: ChartConfig) => {
  if (!config.xAxis || !config.yAxis) return null;

  const labels = data.map(item => String(item[config.xAxis!]));
  const values = data.map(item => Number(item[config.yAxis!]) || 0);

  return {
    labels,
    datasets: [
      {
        data: values,
        backgroundColor: generateColors(values.length, 0.8),
        borderColor: generateColors(values.length, 1),
        borderWidth: 2
      }
    ]
  };
};

// Helper function to generate colors
const generateColors = (count: number, alpha: number = 1) => {
  const colors = [
    `rgba(59, 130, 246, ${alpha})`,   // Blue
    `rgba(16, 185, 129, ${alpha})`,   // Green
    `rgba(245, 158, 11, ${alpha})`,   // Yellow
    `rgba(239, 68, 68, ${alpha})`,    // Red
    `rgba(139, 92, 246, ${alpha})`,   // Purple
    `rgba(236, 72, 153, ${alpha})`,   // Pink
    `rgba(14, 165, 233, ${alpha})`,   // Light Blue
    `rgba(34, 197, 94, ${alpha})`,    // Light Green
  ];

  if (count <= colors.length) {
    return colors.slice(0, count);
  }

  // Generate additional colors if needed
  const result = [...colors];
  for (let i = colors.length; i < count; i++) {
    const hue = (i * 137.508) % 360; // Golden angle approximation
    result.push(`hsla(${hue}, 70%, 50%, ${alpha})`);
  }

  return result;
};

// Data Table Component
interface DataTableProps {
  data: Record<string, any>[];
  config: ChartConfig;
}

const DataTable: React.FC<DataTableProps> = ({ data, config }) => {
  const columns = useMemo(() => {
    if (data.length === 0) return [];
    return Object.keys(data[0]);
  }, [data]);

  const formatValue = (value: any) => {
    if (value === null || value === undefined) {
      return <span className="text-gray-400 italic">null</span>;
    }
    
    if (typeof value === 'number') {
      return <span className="text-blue-600 font-mono">{value.toLocaleString()}</span>;
    }
    
    if (typeof value === 'boolean') {
      return <span className={value ? 'text-green-600' : 'text-red-600'}>{String(value)}</span>;
    }
    
    return <span className="text-gray-900">{String(value)}</span>;
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg">
      <div className="px-6 py-4 border-b border-gray-200">
        <h3 className="text-lg font-medium text-gray-900">
          {config.title || 'Data Table'}
        </h3>
        <p className="text-sm text-gray-500 mt-1">
          Showing {data.length} rows
        </p>
      </div>
      
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              {columns.map((column) => (
                <th
                  key={column}
                  className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider"
                >
                  {column}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {data.map((row, rowIndex) => (
              <tr key={rowIndex} className="hover:bg-gray-50">
                {columns.map((column) => (
                  <td
                    key={column}
                    className="px-6 py-4 whitespace-nowrap text-sm"
                  >
                    {formatValue(row[column])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default SmartChartRenderer;