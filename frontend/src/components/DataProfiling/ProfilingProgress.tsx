import React from 'react';
import { CheckCircleIcon, ClockIcon, ExclamationCircleIcon } from '@heroicons/react/24/outline';

interface ProfilingStep {
  id: string;
  name: string;
  description: string;
  status: 'pending' | 'in_progress' | 'completed' | 'error';
  progress?: number;
  error?: string;
}

interface ProfilingProgressProps {
  steps: ProfilingStep[];
  currentStep?: string;
  overallProgress?: number;
  isComplete?: boolean;
  onRetry?: (stepId: string) => void;
}

const ProfilingProgress: React.FC<ProfilingProgressProps> = ({
  steps,
  currentStep,
  overallProgress = 0,
  isComplete = false,
  onRetry
}) => {
  const getStepIcon = (step: ProfilingStep) => {
    switch (step.status) {
      case 'completed':
        return <CheckCircleIcon className="h-5 w-5 text-green-500" />;
      case 'error':
        return <ExclamationCircleIcon className="h-5 w-5 text-red-500" />;
      case 'in_progress':
        return (
          <div className="h-5 w-5 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
        );
      default:
        return <ClockIcon className="h-5 w-5 text-gray-400" />;
    }
  };

  const getStepColor = (step: ProfilingStep) => {
    switch (step.status) {
      case 'completed':
        return 'border-green-200 bg-green-50';
      case 'error':
        return 'border-red-200 bg-red-50';
      case 'in_progress':
        return 'border-blue-200 bg-blue-50';
      default:
        return 'border-gray-200 bg-gray-50';
    }
  };

  const getProgressBarColor = (step: ProfilingStep) => {
    switch (step.status) {
      case 'completed':
        return 'bg-green-500';
      case 'error':
        return 'bg-red-500';
      case 'in_progress':
        return 'bg-blue-500';
      default:
        return 'bg-gray-300';
    }
  };

  const completedSteps = steps.filter(step => step.status === 'completed').length;
  const totalSteps = steps.length;

  return (
    <div className="bg-white border border-gray-200 rounded-lg p-6">
      <div className="mb-6">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-lg font-medium text-gray-900">Data Profiling Progress</h3>
          <span className="text-sm text-gray-500">
            {completedSteps} of {totalSteps} steps completed
          </span>
        </div>
        
        {/* Overall Progress Bar */}
        <div className="w-full bg-gray-200 rounded-full h-2">
          <div
            className={`h-2 rounded-full transition-all duration-300 ${
              isComplete ? 'bg-green-500' : 'bg-blue-500'
            }`}
            style={{ width: `${overallProgress}%` }}
          />
        </div>
        
        <div className="flex justify-between text-xs text-gray-500 mt-1">
          <span>0%</span>
          <span className="font-medium">{Math.round(overallProgress)}%</span>
          <span>100%</span>
        </div>
      </div>

      {/* Steps */}
      <div className="space-y-4">
        {steps.map((step, index) => (
          <div
            key={step.id}
            className={`border rounded-lg p-4 transition-colors ${getStepColor(step)}`}
          >
            <div className="flex items-start space-x-3">
              <div className="flex-shrink-0 mt-0.5">
                {getStepIcon(step)}
              </div>
              
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-medium text-gray-900">
                    {index + 1}. {step.name}
                  </h4>
                  
                  {step.status === 'in_progress' && step.progress !== undefined && (
                    <span className="text-xs text-blue-600 font-medium">
                      {Math.round(step.progress)}%
                    </span>
                  )}
                </div>
                
                <p className="text-sm text-gray-600 mt-1">{step.description}</p>
                
                {/* Step Progress Bar */}
                {step.status === 'in_progress' && step.progress !== undefined && (
                  <div className="mt-2">
                    <div className="w-full bg-gray-200 rounded-full h-1">
                      <div
                        className={`h-1 rounded-full transition-all duration-300 ${getProgressBarColor(step)}`}
                        style={{ width: `${step.progress}%` }}
                      />
                    </div>
                  </div>
                )}
                
                {/* Error Message */}
                {step.status === 'error' && step.error && (
                  <div className="mt-2 p-2 bg-red-100 border border-red-200 rounded">
                    <p className="text-xs text-red-700">{step.error}</p>
                    {onRetry && (
                      <button
                        onClick={() => onRetry(step.id)}
                        className="mt-1 text-xs text-red-600 hover:text-red-800 underline"
                      >
                        Retry this step
                      </button>
                    )}
                  </div>
                )}
                
                {/* Current Step Indicator */}
                {step.id === currentStep && step.status === 'in_progress' && (
                  <div className="mt-2 flex items-center space-x-2">
                    <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse" />
                    <span className="text-xs text-blue-600 font-medium">Currently processing...</span>
                  </div>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Completion Message */}
      {isComplete && (
        <div className="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg">
          <div className="flex items-center space-x-2">
            <CheckCircleIcon className="h-5 w-5 text-green-500" />
            <div>
              <h4 className="text-sm font-medium text-green-800">Profiling Complete!</h4>
              <p className="text-sm text-green-700 mt-1">
                Your data has been successfully analyzed and is ready for dimensional modeling.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Error Summary */}
      {steps.some(step => step.status === 'error') && (
        <div className="mt-6 p-4 bg-red-50 border border-red-200 rounded-lg">
          <div className="flex items-center space-x-2">
            <ExclamationCircleIcon className="h-5 w-5 text-red-500" />
            <div>
              <h4 className="text-sm font-medium text-red-800">Some Steps Failed</h4>
              <p className="text-sm text-red-700 mt-1">
                {steps.filter(step => step.status === 'error').length} step(s) encountered errors. 
                You can retry failed steps or continue with available data.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProfilingProgress;