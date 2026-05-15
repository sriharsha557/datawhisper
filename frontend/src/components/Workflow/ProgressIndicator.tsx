import React from 'react';
import { useWorkflow, WorkflowStep } from '../../contexts/WorkflowContext';

interface ProgressIndicatorProps {
  className?: string;
  showLabels?: boolean;
}

const ProgressIndicator: React.FC<ProgressIndicatorProps> = ({ 
  className = '', 
  showLabels = true 
}) => {
  const { state, isStepCompleted, canNavigateToStep, setStep } = useWorkflow();

  const steps = [
    {
      key: WorkflowStep.DATA_CONNECTION,
      title: 'Connect',
      shortTitle: 'Data',
      icon: '🔗',
    },
    {
      key: WorkflowStep.DATA_PROFILING,
      title: 'Profile',
      shortTitle: 'Profile',
      icon: '📊',
    },
    {
      key: WorkflowStep.DIMENSIONAL_MODELING,
      title: 'Model',
      shortTitle: 'Model',
      icon: '🏗️',
    },
    {
      key: WorkflowStep.KPI_DEFINITION,
      title: 'KPIs',
      shortTitle: 'KPIs',
      icon: '📈',
    },
    {
      key: WorkflowStep.VISUALIZATION,
      title: 'Visualize',
      shortTitle: 'Charts',
      icon: '📋',
    },
  ];

  const getStepStatus = (step: WorkflowStep) => {
    if (isStepCompleted(step)) {
      return 'completed';
    }
    if (step === state.currentStep) {
      return 'current';
    }
    if (canNavigateToStep(step)) {
      return 'available';
    }
    return 'disabled';
  };

  const getStepClasses = (step: WorkflowStep, index: number) => {
    const status = getStepStatus(step);
    const baseClasses = 'flex items-center justify-center w-10 h-10 rounded-full border-2 transition-all duration-200';
    
    switch (status) {
      case 'completed':
        return `${baseClasses} bg-green-500 border-green-500 text-white`;
      case 'current':
        return `${baseClasses} bg-blue-500 border-blue-500 text-white shadow-lg`;
      case 'available':
        return `${baseClasses} bg-white border-gray-300 text-gray-700 hover:border-gray-400 cursor-pointer`;
      case 'disabled':
        return `${baseClasses} bg-gray-100 border-gray-200 text-gray-400`;
      default:
        return baseClasses;
    }
  };

  const getConnectorClasses = (fromStep: WorkflowStep, toStep: WorkflowStep) => {
    const fromCompleted = isStepCompleted(fromStep);
    const toCompleted = isStepCompleted(toStep);
    const toCurrent = toStep === state.currentStep;
    
    if (fromCompleted && (toCompleted || toCurrent)) {
      return 'bg-green-500';
    }
    if (fromCompleted) {
      return 'bg-gray-300';
    }
    return 'bg-gray-200';
  };

  const handleStepClick = (step: WorkflowStep) => {
    if (canNavigateToStep(step)) {
      setStep(step);
    }
  };

  const currentStepIndex = steps.findIndex(step => step.key === state.currentStep);
  const progressPercentage = ((currentStepIndex + 1) / steps.length) * 100;

  return (
    <div className={`progress-indicator ${className}`}>
      {/* Overall Progress Bar */}
      <div className="mb-6">
        <div className="flex justify-between text-sm text-gray-600 mb-2">
          <span>Progress</span>
          <span>{Math.round(progressPercentage)}% Complete</span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-2">
          <div
            className="bg-blue-600 h-2 rounded-full transition-all duration-500 ease-out"
            style={{ width: `${progressPercentage}%` }}
          />
        </div>
      </div>

      {/* Step Indicators */}
      <div className="flex items-center justify-between relative">
        {/* Background connector line */}
        <div className="absolute top-5 left-5 right-5 h-0.5 bg-gray-200 -z-10" />
        
        {steps.map((step, index) => {
          const status = getStepStatus(step.key);
          
          return (
            <div key={step.key} className="flex flex-col items-center relative">
              {/* Step Circle */}
              <div
                className={getStepClasses(step.key, index)}
                onClick={() => handleStepClick(step.key)}
                title={`${step.title} - ${status}`}
              >
                {status === 'completed' ? (
                  <span className="text-sm font-bold">✓</span>
                ) : status === 'current' ? (
                  <span className="text-sm">{index + 1}</span>
                ) : (
                  <span className="text-xs">{step.icon}</span>
                )}
              </div>

              {/* Step Label */}
              {showLabels && (
                <div className="mt-2 text-center">
                  <p className={`text-xs font-medium ${
                    status === 'current' ? 'text-blue-600' :
                    status === 'completed' ? 'text-green-600' :
                    status === 'available' ? 'text-gray-700' :
                    'text-gray-400'
                  }`}>
                    {step.shortTitle}
                  </p>
                </div>
              )}

              {/* Progress connector to next step */}
              {index < steps.length - 1 && (
                <div
                  className={`absolute top-5 left-10 w-full h-0.5 transition-all duration-300 ${
                    getConnectorClasses(step.key, steps[index + 1].key)
                  }`}
                  style={{ width: 'calc(100% + 20px)' }}
                />
              )}
            </div>
          );
        })}
      </div>

      {/* Current Step Info */}
      <div className="mt-4 text-center">
        <p className="text-sm text-gray-600">
          Current Step: <span className="font-medium text-gray-900">
            {steps.find(s => s.key === state.currentStep)?.title || 'Unknown'}
          </span>
        </p>
        
        {state.completedSteps.size > 0 && (
          <p className="text-xs text-gray-500 mt-1">
            {state.completedSteps.size} of {steps.length} steps completed
          </p>
        )}
      </div>
    </div>
  );
};

export default ProgressIndicator;