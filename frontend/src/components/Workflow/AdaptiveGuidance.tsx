import React, { useState, useEffect } from 'react';
import { 
  LightBulbIcon, 
  ExclamationTriangleIcon, 
  CheckCircleIcon,
  ArrowRightIcon,
  XMarkIcon
} from '@heroicons/react/24/outline';
import { useWorkflow, WorkflowStep } from '../../contexts/WorkflowContext';

interface GuidanceMessage {
  type: 'tip' | 'warning' | 'success' | 'next-step';
  title: string;
  message: string;
  action?: {
    label: string;
    onClick: () => void;
  };
  dismissible?: boolean;
}

const AdaptiveGuidance: React.FC = () => {
  const { state, getNextStep, setStep } = useWorkflow();
  const [dismissedMessages, setDismissedMessages] = useState<Set<string>>(new Set());
  const [currentMessages, setCurrentMessages] = useState<GuidanceMessage[]>([]);

  // Generate contextual guidance based on current state
  useEffect(() => {
    const messages: GuidanceMessage[] = [];

    // Step-specific guidance
    switch (state.currentStep) {
      case WorkflowStep.DATA_CONNECTION:
        if (!state.dataSource) {
          messages.push({
            type: 'tip',
            title: 'Getting Started',
            message: 'Upload a CSV/Excel file or connect to a database to begin analyzing your data. Files are processed securely and not permanently stored.',
            dismissible: true
          });
        }
        
        if (state.error) {
          messages.push({
            type: 'warning',
            title: 'Connection Issue',
            message: 'There was a problem with your data connection. Check the error details and try again.',
            dismissible: true
          });
        }
        break;

      case WorkflowStep.DATA_PROFILING:
        if (state.dataSource && !state.dataProfile) {
          messages.push({
            type: 'next-step',
            title: 'Ready to Profile',
            message: 'Your data source is connected. Start profiling to understand your data characteristics.',
            action: {
              label: 'Start Profiling',
              onClick: () => {
                // This would trigger the profiling API call
                console.log('Starting data profiling...');
              }
            }
          });
        }

        if (state.dataProfile) {
          const qualityScore = state.dataProfile.data_quality_score !== undefined ? state.dataProfile.data_quality_score : (state.dataProfile.dataQualityScore || 0);
          if (qualityScore < 70) {
            messages.push({
              type: 'warning',
              title: 'Data Quality Concern',
              message: `Your data quality score is ${qualityScore}%. Consider reviewing null values and data consistency before proceeding.`,
              dismissible: true
            });
          } else if (qualityScore >= 90) {
            messages.push({
              type: 'success',
              title: 'Excellent Data Quality',
              message: `Your data quality score is ${qualityScore}%. This is excellent for dimensional modeling!`,
              dismissible: true
            });
          }
        }
        break;

      case WorkflowStep.METADATA_ENHANCEMENT:
        if (state.dataProfile && !state.enhancedMetadata) {
          messages.push({
            type: 'tip',
            title: 'AI-Powered Metadata Enhancement',
            message: 'Generate intelligent column descriptions, semantic types, and business context to improve modeling suggestions and enable future NLP-to-SQL capabilities.',
            dismissible: true
          });
        }

        if (state.enhancedMetadata) {
          const confidence = state.enhancedMetadata.overall_confidence || 0;
          const llmAvailable = state.enhancedMetadata.llm_available || false;

          // Convert confidence to percentage if it's a decimal (0-1 range)
          const confidencePercent = confidence <= 1 ? confidence * 100 : confidence;

          if (confidencePercent >= 70) {
            messages.push({
              type: 'success',
              title: 'Metadata Enhancement Complete',
              message: `Successfully enhanced metadata with ${confidencePercent.toFixed(1)}% confidence. ${llmAvailable ? 'LLM-powered descriptions generated.' : 'Rule-based enhancement applied.'}`,
              dismissible: true
            });
          } else if (confidencePercent >= 50) {
            messages.push({
              type: 'warning',
              title: 'Partial Enhancement',
              message: `Metadata enhanced with ${confidencePercent.toFixed(1)}% confidence. ${llmAvailable ? 'Some columns may need manual review.' : 'Consider providing more context hints for better results.'}`,
              dismissible: true
            });
          } else {
            messages.push({
              type: 'warning',
              title: 'Low Confidence Enhancement',
              message: `Metadata enhanced with ${confidencePercent.toFixed(1)}% confidence. ${llmAvailable ? 'Manual review recommended.' : 'LLM was not available - basic enhancement applied.'}`,
              dismissible: true
            });
          }
        }
        break;

      case WorkflowStep.DIMENSIONAL_MODELING:
        if (state.dataProfile && !state.dimensionalModel) {
          messages.push({
            type: 'tip',
            title: 'AI-Powered Suggestions',
            message: 'Our AI will analyze your data and suggest fact tables, dimensions, and relationships. You can override any suggestions based on your business knowledge.',
            dismissible: true
          });
        }

        if (state.dimensionalModel) {
          const factCount = state.dimensionalModel.factTables?.length || 0;
          const dimCount = state.dimensionalModel.dimensions?.length || 0;
          
          if (factCount === 0) {
            messages.push({
              type: 'warning',
              title: 'No Fact Tables',
              message: 'Your model needs at least one fact table with numeric measures to create meaningful KPIs.',
              dismissible: true
            });
          }

          if (dimCount === 0) {
            messages.push({
              type: 'tip',
              title: 'Consider Dimensions',
              message: 'Dimensions help you slice and dice your data. Look for categorical columns that describe your facts.',
              dismissible: true
            });
          }
        }
        break;

      case WorkflowStep.KPI_DEFINITION:
        if (state.dimensionalModel && state.kpis.length === 0) {
          messages.push({
            type: 'next-step',
            title: 'Define Your KPIs',
            message: 'Based on your dimensional model, we can suggest relevant KPIs. Start with basic aggregations and add custom calculations as needed.',
            action: {
              label: 'Get KPI Suggestions',
              onClick: () => {
                console.log('Getting KPI suggestions...');
              }
            }
          });
        }

        if (state.kpis.length > 0 && state.kpis.length < 3) {
          messages.push({
            type: 'tip',
            title: 'More KPIs Recommended',
            message: 'Consider defining 3-5 core KPIs to get a comprehensive view of your business performance.',
            dismissible: true
          });
        }
        break;

      case WorkflowStep.VISUALIZATION:
        if (state.kpis.length === 0) {
          messages.push({
            type: 'warning',
            title: 'No KPIs to Visualize',
            message: 'You need to define KPIs before creating visualizations. Go back to the KPI step to create some metrics.',
            action: {
              label: 'Define KPIs',
              onClick: () => setStep(WorkflowStep.KPI_DEFINITION)
            }
          });
        } else {
          messages.push({
            type: 'success',
            title: 'Ready for Visualization',
            message: `You have ${state.kpis.length} KPI(s) ready to visualize. This is a preview - use these insights to build your production dashboard.`,
            dismissible: true
          });
        }
        break;
    }

    // General workflow guidance
    const nextStep = getNextStep();
    if (nextStep && state.completedSteps.has(state.currentStep)) {
      messages.push({
        type: 'next-step',
        title: 'Ready for Next Step',
        message: `You've completed this step successfully. Continue to ${nextStep.replace('-', ' ')} to proceed.`,
        action: {
          label: 'Continue',
          onClick: () => setStep(nextStep)
        }
      });
    }

    // Filter out dismissed messages
    const filteredMessages = messages.filter(msg => 
      !msg.dismissible || !dismissedMessages.has(`${state.currentStep}-${msg.title}`)
    );

    setCurrentMessages(filteredMessages);
  }, [state, getNextStep, setStep, dismissedMessages]);

  const dismissMessage = (message: GuidanceMessage) => {
    const messageId = `${state.currentStep}-${message.title}`;
    setDismissedMessages(prev => {
      const newSet = new Set(prev);
      newSet.add(messageId);
      return newSet;
    });
  };

  const getIcon = (type: GuidanceMessage['type']) => {
    switch (type) {
      case 'tip':
        return <LightBulbIcon className="h-5 w-5 text-blue-500" />;
      case 'warning':
        return <ExclamationTriangleIcon className="h-5 w-5 text-yellow-500" />;
      case 'success':
        return <CheckCircleIcon className="h-5 w-5 text-green-500" />;
      case 'next-step':
        return <ArrowRightIcon className="h-5 w-5 text-purple-500" />;
      default:
        return <LightBulbIcon className="h-5 w-5 text-gray-500" />;
    }
  };

  const getMessageClasses = (type: GuidanceMessage['type']) => {
    const baseClasses = 'border rounded-lg p-4 transition-all duration-200';
    
    switch (type) {
      case 'tip':
        return `${baseClasses} bg-blue-50 border-blue-200`;
      case 'warning':
        return `${baseClasses} bg-yellow-50 border-yellow-200`;
      case 'success':
        return `${baseClasses} bg-green-50 border-green-200`;
      case 'next-step':
        return `${baseClasses} bg-purple-50 border-purple-200`;
      default:
        return `${baseClasses} bg-gray-50 border-gray-200`;
    }
  };

  if (currentMessages.length === 0) {
    return null;
  }

  return (
    <div className="adaptive-guidance space-y-3">
      {currentMessages.map((message, index) => (
        <div key={`${message.title}-${index}`} className={getMessageClasses(message.type)}>
          <div className="flex items-start space-x-3">
            <div className="flex-shrink-0 mt-0.5">
              {getIcon(message.type)}
            </div>
            
            <div className="flex-1 min-w-0">
              <h4 className="text-sm font-medium text-gray-900 mb-1">
                {message.title}
              </h4>
              <p className="text-sm text-gray-700">
                {message.message}
              </p>
              
              {message.action && (
                <button
                  onClick={message.action.onClick}
                  className="mt-3 inline-flex items-center text-sm font-medium text-blue-600 hover:text-blue-800 transition-colors"
                >
                  {message.action.label}
                  <ArrowRightIcon className="ml-1 h-4 w-4" />
                </button>
              )}
            </div>

            {message.dismissible && (
              <button
                onClick={() => dismissMessage(message)}
                className="flex-shrink-0 text-gray-400 hover:text-gray-600 transition-colors"
                title="Dismiss this message"
              >
                <XMarkIcon className="h-4 w-4" />
              </button>
            )}
          </div>
        </div>
      ))}
    </div>
  );
};

export default AdaptiveGuidance;