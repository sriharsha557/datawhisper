import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { EyeIcon, EyeSlashIcon, CheckCircleIcon, XCircleIcon } from '@heroicons/react/24/outline';
import { dataSourcesApi, handleApiError } from '../../services/api';
import { useWorkflow, WorkflowStep } from '../../contexts/WorkflowContext';

export interface DatabaseConnectionData {
  type: 'postgres' | 'snowflake';
  host: string;
  port: number;
  database: string;
  username: string;
  password: string;
  schema?: string;
  warehouse?: string; // Snowflake specific
  role?: string; // Snowflake specific
  name: string; // Friendly name for the connection
}

const DatabaseConnection: React.FC = () => {
  const { setDataSource, setError, clearError, completeStep, setStep } = useWorkflow();
  const [showPassword, setShowPassword] = useState(false);
  const [selectedType, setSelectedType] = useState<'postgres' | 'snowflake'>('postgres');
  const [isConnecting, setIsConnecting] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState<'idle' | 'connecting' | 'connected' | 'error'>('idle');
  const [localError, setLocalError] = useState<string>('');

  const { register, handleSubmit, formState: { errors }, watch, reset } = useForm<DatabaseConnectionData>({
    defaultValues: {
      type: 'postgres',
      port: 5432,
      name: ''
    }
  });

  const watchedType = watch('type');

  const onSubmit = async (data: DatabaseConnectionData) => {
    setIsConnecting(true);
    setConnectionStatus('connecting');
    setLocalError('');
    clearError();

    try {
      // Map form data to API format
      const connectionData = {
        database_type: data.type === 'postgres' ? 'postgresql' : 'snowflake',
        host: data.host,
        port: data.port,
        database: data.database,
        username: data.username,
        password: data.password,
        schema: data.schema,
        warehouse: data.warehouse,
        name: data.name || `${data.type} - ${data.database}`,
        ...(data.type === 'snowflake' && { account: data.host.split('.')[0] })
      };

      const dataSource = await dataSourcesApi.connectDatabase(connectionData);
      
      setConnectionStatus('connected');
      setDataSource(dataSource);
      completeStep(WorkflowStep.DATA_CONNECTION);
      
      // Auto-navigate to next step after a brief delay
      setTimeout(() => {
        setStep(WorkflowStep.DATA_PROFILING);
      }, 2000);

    } catch (error: any) {
      const errorMessage = handleApiError(error);
      setLocalError(`Failed to connect: ${errorMessage}`);
      setError(`Database connection failed: ${errorMessage}`);
      setConnectionStatus('error');
    } finally {
      setIsConnecting(false);
    }
  };

  const handleTypeChange = (type: 'postgres' | 'snowflake') => {
    setSelectedType(type);
    setConnectionStatus('idle');
    setLocalError('');
    reset({
      type,
      port: type === 'postgres' ? 5432 : 443,
      host: '',
      database: '',
      username: '',
      password: '',
      schema: '',
      warehouse: '',
      role: '',
      name: ''
    });
  };

  const getStatusIcon = () => {
    switch (connectionStatus) {
      case 'connected':
        return <CheckCircleIcon className="h-5 w-5 text-green-500" />;
      case 'error':
        return <XCircleIcon className="h-5 w-5 text-red-500" />;
      case 'connecting':
        return <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-blue-600"></div>;
      default:
        return null;
    }
  };

  const getStatusMessage = () => {
    switch (connectionStatus) {
      case 'connected':
        return 'Connected successfully! Proceeding to data profiling...';
      case 'error':
        return localError || 'Connection failed';
      case 'connecting':
        return 'Testing connection...';
      default:
        return '';
    }
  };

  return (
    <div className="w-full max-w-md mx-auto">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Connection Name */}
        <div>
          <label htmlFor="name" className="block text-sm font-medium text-gray-700">
            Connection Name
          </label>
          <input
            type="text"
            id="name"
            {...register('name', { required: 'Connection name is required' })}
            className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
            placeholder="My Database Connection"
          />
          {errors.name && (
            <p className="mt-1 text-sm text-red-600">{errors.name.message}</p>
          )}
        </div>

        {/* Database Type Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-3">
            Database Type
          </label>
          <div className="grid grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => handleTypeChange('postgres')}
              className={`
                p-3 border rounded-lg text-sm font-medium transition-colors
                ${selectedType === 'postgres'
                  ? 'border-blue-500 bg-blue-50 text-blue-700'
                  : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50'
                }
              `}
            >
              PostgreSQL
            </button>
            <button
              type="button"
              onClick={() => handleTypeChange('snowflake')}
              className={`
                p-3 border rounded-lg text-sm font-medium transition-colors
                ${selectedType === 'snowflake'
                  ? 'border-blue-500 bg-blue-50 text-blue-700'
                  : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50'
                }
              `}
            >
              Snowflake
            </button>
          </div>
          <input type="hidden" {...register('type')} value={selectedType} />
        </div>

        {/* Connection Fields */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label htmlFor="host" className="block text-sm font-medium text-gray-700">
              {selectedType === 'snowflake' ? 'Account URL' : 'Host'}
            </label>
            <input
              type="text"
              id="host"
              {...register('host', { required: 'Host is required' })}
              className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
              placeholder={selectedType === 'postgres' ? 'localhost' : 'account.snowflakecomputing.com'}
            />
            {errors.host && (
              <p className="mt-1 text-sm text-red-600">{errors.host.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="port" className="block text-sm font-medium text-gray-700">
              Port
            </label>
            <input
              type="number"
              id="port"
              {...register('port', { 
                required: 'Port is required',
                min: { value: 1, message: 'Port must be greater than 0' },
                max: { value: 65535, message: 'Port must be less than 65536' }
              })}
              className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
            />
            {errors.port && (
              <p className="mt-1 text-sm text-red-600">{errors.port.message}</p>
            )}
          </div>
        </div>

        <div>
          <label htmlFor="database" className="block text-sm font-medium text-gray-700">
            Database
          </label>
          <input
            type="text"
            id="database"
            {...register('database', { required: 'Database is required' })}
            className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
            placeholder="database_name"
          />
          {errors.database && (
            <p className="mt-1 text-sm text-red-600">{errors.database.message}</p>
          )}
        </div>

        {selectedType === 'snowflake' && (
          <>
            <div>
              <label htmlFor="warehouse" className="block text-sm font-medium text-gray-700">
                Warehouse
              </label>
              <input
                type="text"
                id="warehouse"
                {...register('warehouse')}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
                placeholder="warehouse_name"
              />
            </div>

            <div>
              <label htmlFor="role" className="block text-sm font-medium text-gray-700">
                Role (Optional)
              </label>
              <input
                type="text"
                id="role"
                {...register('role')}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
                placeholder="role_name"
              />
            </div>
          </>
        )}

        <div>
          <label htmlFor="schema" className="block text-sm font-medium text-gray-700">
            Schema (Optional)
          </label>
          <input
            type="text"
            id="schema"
            {...register('schema')}
            className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
            placeholder={selectedType === 'postgres' ? 'public' : 'schema_name'}
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label htmlFor="username" className="block text-sm font-medium text-gray-700">
              Username
            </label>
            <input
              type="text"
              id="username"
              {...register('username', { required: 'Username is required' })}
              className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
              placeholder="username"
            />
            {errors.username && (
              <p className="mt-1 text-sm text-red-600">{errors.username.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium text-gray-700">
              Password
            </label>
            <div className="mt-1 relative">
              <input
                type={showPassword ? 'text' : 'password'}
                id="password"
                {...register('password', { required: 'Password is required' })}
                className="block w-full pr-10 border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500"
                placeholder="password"
              />
              <button
                type="button"
                className="absolute inset-y-0 right-0 pr-3 flex items-center"
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? (
                  <EyeSlashIcon className="h-5 w-5 text-gray-400" />
                ) : (
                  <EyeIcon className="h-5 w-5 text-gray-400" />
                )}
              </button>
            </div>
            {errors.password && (
              <p className="mt-1 text-sm text-red-600">{errors.password.message}</p>
            )}
          </div>
        </div>

        {/* Connection Status */}
        {connectionStatus !== 'idle' && (
          <div className={`
            p-3 rounded-md flex items-center space-x-2
            ${connectionStatus === 'connected' ? 'bg-green-50 border border-green-200' : ''}
            ${connectionStatus === 'error' ? 'bg-red-50 border border-red-200' : ''}
            ${connectionStatus === 'connecting' ? 'bg-blue-50 border border-blue-200' : ''}
          `}>
            {getStatusIcon()}
            <span className={`
              text-sm font-medium
              ${connectionStatus === 'connected' ? 'text-green-800' : ''}
              ${connectionStatus === 'error' ? 'text-red-800' : ''}
              ${connectionStatus === 'connecting' ? 'text-blue-800' : ''}
            `}>
              {getStatusMessage()}
            </span>
          </div>
        )}

        {/* Submit Button */}
        <button
          type="submit"
          disabled={isConnecting}
          className={`
            w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white
            ${isConnecting
              ? 'bg-gray-400 cursor-not-allowed'
              : 'bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500'
            }
          `}
        >
          {isConnecting ? 'Connecting...' : 'Test Connection'}
        </button>
      </form>

      {/* Security Notice */}
      <div className="mt-6 p-3 bg-yellow-50 border border-yellow-200 rounded-md">
        <p className="text-xs text-yellow-800">
          <strong>Security Notice:</strong> Credentials are encrypted and stored securely. 
          All database connections are read-only to prevent data modification.
        </p>
      </div>
    </div>
  );
};

export default DatabaseConnection;