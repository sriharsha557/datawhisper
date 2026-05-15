import React, { useState, useEffect } from 'react';
import { PlayIcon, CheckCircleIcon, ExclamationTriangleIcon } from '@heroicons/react/24/outline';
import { profilingApi, handleApiError } from '../../services/api';
import { useWorkflow, WorkflowStep } from '../../contexts/WorkflowContext';
import ProfilingProgress from './ProfilingProgress';

interface ProfilingStep {
  id: string;
  name: string;
  description: string;
  status: 'pending' | 'in_progress' | 'completed' | 'error';
  completed: boolean;
  current: boolean;
}

interface ProfilingInitiatorProps {
  sourceId: string;
  sourceName: string;
  autoStart?: boolean;
}

const ProfilingInitiator: React.FC<ProfilingInitiatorProps> = ({ 
  sourceId, 
  sourceName, 
  autoStart = true 
}) => {
  const { state, setDataProfile, setLoading, setError, clearError, completeStep, setStep } = useWorkflow();
  const [isProfiled, setIsProfiled] = useState(false);
  const [localError, setLocalError] = useState<string>('');
  const [profilingSteps, setProfilingSteps] = useState<ProfilingStep[]>([
    { 
      id: 'analyze', 
      name: 'Analyzing data structure', 
      description: 'Examining data structure and format',
      status: 'pending',
      completed: false, 
      current: false 
    },
    { 
      id: 'types', 
      name: 'Detecting column types', 
      description: 'Identifying data types for each column',
      status: 'pending',
      completed: false, 
      current: false 
    },
    { 
      id: 'stats', 
      name: 'Calculating statistics', 
      description: 'Computing statistical summaries',
      status: 'pending',
      completed: false, 
      current: false 
    },
    { 
      id: 'quality', 
      name: 'Generating quality score', 
      description: 'Assessing data quality metrics',
      status: 'pending',
      completed: false, 
      current: false 
    },
    { 
      id: 'preview', 
      name: 'Creating data preview', 
      description: 'Generating sample data preview',
      status: 'pending',
      completed: false, 
      current: false 
    },
  ]);

  const startProfiling = async () => {
    try {
      setLoading(true);
      setLocalError('');
      clearError();
      setIsProfiled(false);

      // Update progress steps
      const updateStep = (index: number) => {
        setProfilingSteps(prev => prev.map((step, i) => ({
          ...step,
          completed: i < index,
          current: i === index,
          status: i < index ? 'completed' : i === index ? 'in_progress' : 'pending'
        })));
      };

      // Step 1: Analyzing data structure
      updateStep(0);
      await new Promise(resolve => setTimeout(resolve, 800));

      // Step 2: Start profiling analysis
      updateStep(1);
      const profileResponse = await profilingApi.analyzeProfile(sourceId, `${sourceName} Profile`);
      
      // Step 3: Calculating statistics
      updateStep(2);
      await new Promise(resolve => setTimeout(resolve, 600));

      // Step 4: Generating quality score
      updateStep(3);
      await new Promise(resolve => setTimeout(resolve, 400));

      // Step 5: Creating data preview
      updateStep(4);
      await profilingApi.getPreview(sourceId, 100);
      
      // Mark all steps as completed
      setProfilingSteps(prev => prev.map(step => ({
        ...step,
        completed: true,
        current: false,
        status: 'completed'
      })));

      // Update workflow state
      setDataProfile(profileResponse);
      setIsProfiled(true);
      
      // Complete the profiling step and navigate to DATA_PROFILING
      completeStep(WorkflowStep.DATA_PROFILING);
      setStep(WorkflowStep.DATA_PROFILING);
      
      console.log('Profiling completed successfully:', profileResponse);
      
    } catch (error: any) {
      const errorMessage = handleApiError(error);
      setLocalError(`Failed to profile data: ${errorMessage}`);
      setError(`Data profiling failed: ${errorMessage}`);
      
      // Reset progress steps on error
      setProfilingSteps(prev => prev.map(step => ({
        ...step,
        completed: false,
        current: false,
        status: 'pending'
      })));
    } finally {
      setLoading(false);
    }
  };

  // Auto-start profiling if requested
  useEffect(() => {
    if (autoStart && !isProfiled && !localError) {
      startProfiling();
    }
  }, [autoStart, sourceId]);

  if (isProfiled) {
    return (
      <div className="bg-green-50 border border-green-200 rounded-lg p-6">
        <div className="flex items-center space-x-3">
          <CheckCircleIcon className="h-8 w-8 text-green-500" />
          <div>
            <h3 className="text-lg font-medium text-green-900">
              Data Profiling Complete
            </h3>
            <p className="text-sm text-green-700 mt-1">
              Your data has been analyzed and is ready for dimensional modeling.
            </p>
          </div>
        </div>
        
        <div className="mt-4 flex space-x-3">
          <button
            onClick={() => setStep(WorkflowStep.DIMENSIONAL_MODELING)}
            className="btn-primary text-sm px-4 py-2"
          >
            Continue to Modeling →
          </button>
          <button
            onClick={() => {
              setIsProfiled(false);
              setLocalError('');
              clearError();
            }}
            className="btn-secondary text-sm px-4 py-2"
          >
            Re-analyze Data
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Profiling Introduction */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
        <h3 className="text-lg font-medium text-blue-900 mb-2">
          Ready to Profile Your Data
        </h3>
        <p className="text-sm text-blue-800 mb-4">
          Data profiling will analyze your dataset to understand column types, data quality, 
          and characteristics. This information helps generate better dimensional model suggestions.
        </p>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm text-blue-700">
          <div>
            <h4 className="font-medium mb-2">What we'll analyze:</h4>
            <ul className="space-y-1">
              <li>• Column data types and formats</li>
              <li>• Null values and data completeness</li>
              <li>• Unique values and cardinality</li>
              <li>• Date/time patterns</li>
            </ul>
          </div>
          <div>
            <h4 className="font-medium mb-2">This helps with:</h4>
            <ul className="space-y-1">
              <li>• Identifying fact vs dimension tables</li>
              <li>• Detecting time dimensions</li>
              <li>• Suggesting appropriate measures</li>
              <li>• Optimizing data models</li>
            </ul>
          </div>
        </div>
      </div>

      {/* Profiling Progress */}
      {(state.isLoading || profilingSteps.some(step => step.current || step.completed)) && (
        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">
            Profiling Progress
          </h3>
          <ProfilingProgress steps={profilingSteps} />
        </div>
      )}

      {/* Error Display */}
      {localError && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <div className="flex">
            <ExclamationTriangleIcon className="h-5 w-5 text-red-400" />
            <div className="ml-3">
              <h3 className="text-sm font-medium text-red-800">Profiling Failed</h3>
              <p className="mt-1 text-sm text-red-700">{localError}</p>
              <button
                onClick={() => {
                  setLocalError('');
                  clearError();
                }}
                className="mt-2 text-sm text-red-600 hover:text-red-800 underline"
              >
                Try Again
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Start Profiling Button */}
      {!state.isLoading && !profilingSteps.some(step => step.current || step.completed) && (
        <div className="text-center">
          <button
            onClick={startProfiling}
            disabled={state.isLoading}
            className="btn-primary inline-flex items-center space-x-2 px-6 py-3 text-base"
          >
            <PlayIcon className="h-5 w-5" />
            <span>Start Data Profiling</span>
          </button>
          <p className="text-sm text-gray-500 mt-2">
            This process typically takes 10-30 seconds depending on your data size.
          </p>
        </div>
      )}
    </div>
  );
};

export default ProfilingInitiator;