import React, { useState, useCallback } from 'react';
import { useWorkflow, WorkflowStep } from '../../contexts/WorkflowContext';
import { metadataApi, handleApiError } from '../../services/api';

interface MetadataEnhancementInitiatorProps {
  sourceId: string;
  profileId: string;
  sourceName: string;
  autoStart?: boolean;
}

const MetadataEnhancementInitiator: React.FC<MetadataEnhancementInitiatorProps> = ({
  sourceId,
  profileId,
  sourceName,
  autoStart = true
}) => {
  const { setEnhancedMetadata, setLoading, setError, completeStep } = useWorkflow();
  const [isEnhancing, setIsEnhancing] = useState(false);
  const [enhancementError, setEnhancementError] = useState<string>('');
  const [contextHints, setContextHints] = useState<string>('');
  const [progress, setProgress] = useState<string>('');

  const startEnhancement = useCallback(async () => {
    try {
      setIsEnhancing(true);
      setEnhancementError('');
      setProgress('Starting AI analysis...');
      setLoading(true);

      const hints = contextHints.trim() ? { user_context: contextHints } : undefined;
      
      // Set progress updates
      setProgress('Analyzing column patterns...');
      
      // Add timeout handling with better user feedback
      const timeoutPromise = new Promise((_, reject) => {
        setTimeout(() => {
          reject(new Error('Enhancement is taking longer than expected. This may be due to high AI service demand. Please try again in a few moments.'));
        }, 90000); // 90 seconds timeout on frontend
      });
      
      const enhancementPromise = metadataApi.enhanceMetadata(sourceId, profileId, hints);
      
      // Race between the API call and timeout
      const enhancedMetadata = await Promise.race([enhancementPromise, timeoutPromise]);
      
      setProgress('Enhancement completed!');
      setEnhancedMetadata(enhancedMetadata);
      completeStep(WorkflowStep.METADATA_ENHANCEMENT);
      setLoading(false);
      
    } catch (error: any) {
      console.error('Failed to enhance metadata:', error);
      let errorMessage = handleApiError(error);
      
      // Provide more helpful error messages for common issues
      if (error.message?.includes('timeout') || error.message?.includes('exceeded')) {
        errorMessage = 'Enhancement timed out due to high AI service demand. The system will fall back to rule-based analysis. You can try again later for AI-enhanced results.';
      } else if (error.message?.includes('rate limit')) {
        errorMessage = 'AI service rate limit reached. Please wait a moment and try again.';
      } else if (error.message?.includes('unavailable')) {
        errorMessage = 'AI service is temporarily unavailable. Using rule-based analysis instead.';
      }
      
      setEnhancementError(errorMessage);
      setError(`Metadata enhancement: ${errorMessage}`);
      setLoading(false);
      setProgress('');
    } finally {
      setIsEnhancing(false);
    }
  }, [sourceId, profileId, contextHints, setEnhancedMetadata, setLoading, setError, completeStep]);

  // Auto-start enhancement if requested
  React.useEffect(() => {
    if (autoStart && !isEnhancing) {
      startEnhancement();
    }
  }, [autoStart, isEnhancing, startEnhancement]);

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-6">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">
            Enhance Metadata with AI
          </h3>
          <p className="text-sm text-gray-600 mt-1">
            Generate intelligent column descriptions and business context for {sourceName}
          </p>
        </div>
        
        {!isEnhancing && (
          <button
            onClick={startEnhancement}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            Start Enhancement
          </button>
        )}
      </div>

      {/* Context Hints Input */}
      <div className="mb-4">
        <label htmlFor="contextHints" className="block text-sm font-medium text-gray-700 mb-2">
          Context Hints (Optional)
        </label>
        <textarea
          id="contextHints"
          value={contextHints}
          onChange={(e) => setContextHints(e.target.value)}
          placeholder="Provide any business context or domain knowledge to help generate better descriptions..."
          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          rows={3}
          disabled={isEnhancing}
        />
        <p className="text-xs text-gray-500 mt-1">
          Example: "This is e-commerce sales data from our online store. Customer_id links to our user database."
        </p>
      </div>

      {/* Enhancement Status */}
      {isEnhancing && (
        <div className="flex items-center space-x-3 p-4 bg-blue-50 rounded-lg">
          <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-blue-600"></div>
          <div className="flex-1">
            <p className="text-sm font-medium text-blue-900">
              Enhancing metadata with AI...
            </p>
            <p className="text-xs text-blue-700">
              {progress || 'This may take up to 60 seconds for complex datasets'}
            </p>
            <div className="mt-2 text-xs text-blue-600">
              💡 Tip: If this takes too long, the system will automatically fall back to rule-based analysis
            </div>
          </div>
        </div>
      )}

      {/* Error Display */}
      {enhancementError && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
          <div className="flex items-start">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3">
              <h3 className="text-sm font-medium text-red-800">
                Enhancement Issue
              </h3>
              <p className="text-sm text-red-700 mt-1">
                {enhancementError}
              </p>
              <div className="mt-3 flex space-x-3">
                <button
                  onClick={startEnhancement}
                  className="text-sm text-red-800 hover:text-red-900 font-medium"
                >
                  Try Again
                </button>
                <button
                  onClick={() => {
                    setEnhancementError('');
                    // Continue with rule-based analysis
                    completeStep(WorkflowStep.METADATA_ENHANCEMENT);
                  }}
                  className="text-sm text-gray-600 hover:text-gray-800 font-medium"
                >
                  Continue Without AI
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Benefits */}
      <div className="mt-6 bg-gray-50 rounded-lg p-4">
        <h4 className="text-sm font-medium text-gray-900 mb-2">
          What you'll get:
        </h4>
        <ul className="text-sm text-gray-600 space-y-1">
          <li className="flex items-center">
            <svg className="h-4 w-4 text-green-500 mr-2" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
            </svg>
            Human-readable column descriptions
          </li>
          <li className="flex items-center">
            <svg className="h-4 w-4 text-green-500 mr-2" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
            </svg>
            Semantic type classification
          </li>
          <li className="flex items-center">
            <svg className="h-4 w-4 text-green-500 mr-2" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
            </svg>
            Business context and relationships
          </li>
          <li className="flex items-center">
            <svg className="h-4 w-4 text-green-500 mr-2" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
            </svg>
            Data quality insights and recommendations
          </li>
        </ul>
        
        <div className="mt-3 p-3 bg-blue-50 rounded border border-blue-200">
          <p className="text-xs text-blue-700">
            <strong>Note:</strong> If AI enhancement times out, the system automatically provides rule-based analysis. 
            You can always try AI enhancement again later when service demand is lower.
          </p>
        </div>
      </div>
    </div>
  );
};

export default MetadataEnhancementInitiator;