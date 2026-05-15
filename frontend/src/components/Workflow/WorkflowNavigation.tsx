import React from 'react';
import { useWorkflow, WorkflowStep } from '../../contexts/WorkflowContext';
import ProgressIndicator from './ProgressIndicator';
import ContextualHelp from '../Help/ContextualHelp';

interface WorkflowNavigationProps {
  className?: string;
}

const WorkflowNavigation: React.FC<WorkflowNavigationProps> = ({ className = '' }) => {
  const { state, setStep, canNavigateToStep, isStepCompleted } = useWorkflow();

  const steps = [
    {
      key: WorkflowStep.DATA_CONNECTION,
      title: 'Connect Data',
      description: 'Upload files or connect to databases',
      icon: '🔗',
    },
    {
      key: WorkflowStep.DATA_PROFILING,
      title: 'Profile Data',
      description: 'Analyze data characteristics',
      icon: '📊',
    },
    {
      key: WorkflowStep.METADATA_ENHANCEMENT,
      title: 'Enhance Metadata',
      description: 'AI-generated column descriptions',
      icon: '🧠',
    },
    {
      key: WorkflowStep.DIMENSIONAL_MODELING,
      title: 'Model Data',
      description: 'Create dimensional models',
      icon: '🏗️',
    },
    {
      key: WorkflowStep.KPI_DEFINITION,
      title: 'Define KPIs',
      description: 'Create key performance indicators',
      icon: '📈',
    },
    {
      key: WorkflowStep.VISUALIZATION,
      title: 'Visualize',
      description: 'Preview charts and reports',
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

  const getStepClasses = (step: WorkflowStep) => {
    const status = getStepStatus(step);
    const baseClasses = 'flex items-center p-4 rounded-lg border-2 transition-all duration-200 cursor-pointer';
    
    switch (status) {
      case 'completed':
        return `${baseClasses} bg-green-50 border-green-200 text-green-800 hover:bg-green-100`;
      case 'current':
        return `${baseClasses} bg-blue-50 border-blue-300 text-blue-800 shadow-md`;
      case 'available':
        return `${baseClasses} bg-gray-50 border-gray-200 text-gray-700 hover:bg-gray-100`;
      case 'disabled':
        return `${baseClasses} bg-gray-100 border-gray-200 text-gray-400 cursor-not-allowed`;
      default:
        return baseClasses;
    }
  };

  const handleStepClick = (step: WorkflowStep) => {
    if (canNavigateToStep(step)) {
      setStep(step);
    }
  };

  return (
    <div className={`workflow-navigation ${className}`}>
      {/* Header */}
      <div className="mb-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Analytics Wireframe Studio
        </h2>
        
        {/* Progress Indicator */}
        <ProgressIndicator showLabels={false} />
      </div>

      {/* Step Navigation */}
      <nav className="space-y-3 mb-6">
        {steps.map((step, index) => {
          const status = getStepStatus(step.key);
          
          return (
            <div
              key={step.key}
              className={getStepClasses(step.key)}
              onClick={() => handleStepClick(step.key)}
            >
              <div className="flex items-center space-x-3 flex-1">
                <div className="flex-shrink-0">
                  <span className="text-2xl">{step.icon}</span>
                </div>
                
                <div className="flex-1 min-w-0">
                  <div className="flex items-center space-x-2">
                    <h3 className="text-sm font-medium truncate">
                      {index + 1}. {step.title}
                    </h3>
                    {status === 'completed' && (
                      <span className="text-green-600">✓</span>
                    )}
                    {status === 'current' && (
                      <span className="text-blue-600">→</span>
                    )}
                  </div>
                  <p className="text-xs text-gray-500 truncate">
                    {step.description}
                  </p>
                </div>
              </div>
            </div>
          );
        })}
      </nav>

      {/* Contextual Help */}
      <div className="mb-6">
        <ContextualHelp />
      </div>

      {/* Error Display */}
      {state.error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
          <div className="flex items-start space-x-2">
            <span className="text-red-600 text-sm">⚠️</span>
            <div className="flex-1">
              <h4 className="text-sm font-medium text-red-800">Error</h4>
              <p className="text-sm text-red-700 mt-1">{state.error}</p>
            </div>
          </div>
        </div>
      )}

      {/* Workflow Status */}
      <div className="mt-6 p-3 bg-gray-50 rounded-lg text-xs text-gray-600">
        <div className="space-y-1">
          <div className="flex justify-between">
            <span>Current Step:</span>
            <span className="font-medium">
              {steps.find(s => s.key === state.currentStep)?.title || 'Unknown'}
            </span>
          </div>
          <div className="flex justify-between">
            <span>Completed:</span>
            <span className="font-medium">
              {state.completedSteps.size} / {steps.length}
            </span>
          </div>
          {state.dataSource && (
            <div className="flex justify-between">
              <span>Data Source:</span>
              <span className="font-medium truncate ml-2">
                {state.dataSource.name}
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default WorkflowNavigation;