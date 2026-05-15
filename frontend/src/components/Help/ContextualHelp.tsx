import React, { useState } from 'react';
import { QuestionMarkCircleIcon, XMarkIcon } from '@heroicons/react/24/outline';
import { useWorkflow, WorkflowStep } from '../../contexts/WorkflowContext';

interface HelpContent {
  title: string;
  description: string;
  tips: string[];
  terminology?: Array<{
    term: string;
    definition: string;
  }>;
  nextSteps?: string[];
}

const helpContent: Record<WorkflowStep, HelpContent> = {
  [WorkflowStep.DATA_CONNECTION]: {
    title: 'Connect Your Data Sources',
    description: 'Start by connecting to your data. You can upload files or connect to databases to begin your analytics journey.',
    tips: [
      'CSV files should have headers in the first row',
      'Excel files can contain multiple sheets - we\'ll analyze all of them',
      'Database connections are read-only for security',
      'Large files are automatically sampled for faster processing'
    ],
    terminology: [
      {
        term: 'Data Source',
        definition: 'Any location where your data is stored - files, databases, or data warehouses'
      },
      {
        term: 'Read-Only Connection',
        definition: 'A secure connection that can only view data, never modify or delete it'
      }
    ],
    nextSteps: [
      'Upload a CSV or Excel file with your data',
      'Or connect to a PostgreSQL or Snowflake database',
      'Verify the connection is successful',
      'Proceed to data profiling to understand your data'
    ]
  },
  [WorkflowStep.DATA_PROFILING]: {
    title: 'Understand Your Data',
    description: 'Data profiling analyzes your data to understand its structure, quality, and characteristics. This helps make informed decisions about modeling.',
    tips: [
      'Review column types to ensure they\'re detected correctly',
      'Check null percentages to understand data completeness',
      'Look at cardinality to identify potential dimensions and facts',
      'Sample data helps verify the profiling results'
    ],
    terminology: [
      {
        term: 'Data Profiling',
        definition: 'The process of examining data to understand its structure, content, and quality'
      },
      {
        term: 'Cardinality',
        definition: 'The number of unique values in a column. Low cardinality suggests dimensions, high cardinality suggests measures or keys'
      },
      {
        term: 'Null Percentage',
        definition: 'The percentage of missing or empty values in a column'
      },
      {
        term: 'Data Quality Score',
        definition: 'An overall assessment of data completeness and consistency (0-100)'
      }
    ],
    nextSteps: [
      'Review the data profile results',
      'Check the data preview to verify accuracy',
      'Proceed to metadata enhancement for better context',
      'Or skip to dimensional modeling if metadata is sufficient'
    ]
  },
  [WorkflowStep.METADATA_ENHANCEMENT]: {
    title: 'Enhance Your Metadata with AI',
    description: 'Use artificial intelligence to generate comprehensive column descriptions, semantic types, and business context. This enriched metadata improves modeling suggestions and enables future NLP-to-SQL capabilities.',
    tips: [
      'Provide business context hints for better AI-generated descriptions',
      'Review and edit AI suggestions to match your domain knowledge',
      'Semantic types help classify columns for better modeling',
      'Business rules document important data constraints and relationships'
    ],
    terminology: [
      {
        term: 'Metadata Enhancement',
        definition: 'The process of enriching basic data profiles with AI-generated semantic information and business context'
      },
      {
        term: 'Semantic Type',
        definition: 'A classification that describes what a column represents (identifier, measure, dimension, date, etc.)'
      },
      {
        term: 'Business Context',
        definition: 'Domain-specific information about how data relates to business processes and entities'
      },
      {
        term: 'Business Rules',
        definition: 'Constraints, relationships, and logic that govern how data should be interpreted and used'
      },
      {
        term: 'Display Name',
        definition: 'A human-readable name for a column that\'s more descriptive than the technical column name'
      }
    ],
    nextSteps: [
      'Provide context hints about your business domain',
      'Start the AI enhancement process',
      'Review and edit the generated descriptions',
      'Proceed to dimensional modeling with enriched metadata'
    ]
  },
  [WorkflowStep.DIMENSIONAL_MODELING]: {
    title: 'Model Your Data for Analytics',
    description: 'Dimensional modeling organizes your data into facts (measures) and dimensions (attributes) to make analytics intuitive and performant.',
    tips: [
      'Facts contain numeric measures you want to analyze',
      'Dimensions contain descriptive attributes for grouping and filtering',
      'Grain defines the level of detail in your fact table',
      'Star schema is the most common dimensional model pattern'
    ],
    terminology: [
      {
        term: 'Fact Table',
        definition: 'Contains measurable, quantitative data (like sales amounts, quantities, counts)'
      },
      {
        term: 'Dimension Table',
        definition: 'Contains descriptive attributes used for grouping and filtering (like product names, dates, locations)'
      },
      {
        term: 'Grain',
        definition: 'The level of detail in a fact table - what each row represents (e.g., "one row per order per product")'
      },
      {
        term: 'Star Schema',
        definition: 'A dimensional model with fact tables at the center connected to dimension tables'
      },
      {
        term: 'Measures',
        definition: 'Numeric values in fact tables that can be aggregated (summed, averaged, counted)'
      }
    ],
    nextSteps: [
      'Review AI suggestions for facts and dimensions',
      'Override suggestions if needed based on business knowledge',
      'Define the grain for each fact table',
      'Validate the star schema structure'
    ]
  },
  [WorkflowStep.KPI_DEFINITION]: {
    title: 'Define Key Performance Indicators',
    description: 'KPIs are specific metrics that measure business performance. Define meaningful KPIs based on your dimensional model.',
    tips: [
      'Start with basic aggregations (sum, count, average) of your measures',
      'Create ratios and percentages for more advanced insights',
      'Consider time-based calculations (growth rates, moving averages)',
      'Document KPI definitions clearly for business users'
    ],
    terminology: [
      {
        term: 'KPI (Key Performance Indicator)',
        definition: 'A measurable value that demonstrates how effectively a company is achieving key business objectives'
      },
      {
        term: 'Measure',
        definition: 'A numeric value that can be aggregated (like revenue, quantity, count)'
      },
      {
        term: 'Aggregation',
        definition: 'Mathematical operations performed on measures (sum, average, count, min, max)'
      },
      {
        term: 'Calculated Field',
        definition: 'A custom metric created by combining existing measures with mathematical operations'
      }
    ],
    nextSteps: [
      'Review suggested KPIs based on your fact tables',
      'Create custom KPIs for specific business needs',
      'Test KPI calculations with sample data',
      'Proceed to visualization to see your KPIs in action'
    ]
  },
  [WorkflowStep.VISUALIZATION]: {
    title: 'Preview Your Analytics',
    description: 'Visualizations help you see how your KPIs and data will look in charts and reports before building full dashboards.',
    tips: [
      'Choose chart types that best represent your data',
      'Use filters to explore different data slices',
      'This is a preview - not a full dashboard builder',
      'Focus on validating that your data model supports your analytics needs'
    ],
    terminology: [
      {
        term: 'Visualization',
        definition: 'A graphical representation of data designed to make information easy to understand'
      },
      {
        term: 'Chart Type',
        definition: 'The format used to display data (bar chart, line chart, table, etc.)'
      },
      {
        term: 'Filter',
        definition: 'A way to show only specific subsets of data based on dimension values'
      },
      {
        term: 'Dashboard',
        definition: 'A collection of visualizations that provide an overview of key metrics and data'
      }
    ],
    nextSteps: [
      'Select appropriate chart types for your KPIs',
      'Apply filters to explore different data perspectives',
      'Validate that your model supports the analytics you need',
      'Export or document your findings for dashboard development'
    ]
  }
};

interface ContextualHelpProps {
  className?: string;
}

const ContextualHelp: React.FC<ContextualHelpProps> = ({ className = '' }) => {
  const { state } = useWorkflow();
  const [isOpen, setIsOpen] = useState(false);
  
  const currentHelp = helpContent[state.currentStep];

  if (!currentHelp) {
    return null;
  }

  return (
    <div className={`contextual-help ${className}`}>
      {/* Help Toggle Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center space-x-2 text-blue-600 hover:text-blue-800 transition-colors"
        title="Get help with this step"
      >
        <QuestionMarkCircleIcon className="h-5 w-5" />
        <span className="text-sm font-medium">Need Help?</span>
      </button>

      {/* Help Panel */}
      {isOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            {/* Header */}
            <div className="flex items-center justify-between p-6 border-b border-gray-200">
              <h2 className="text-xl font-semibold text-gray-900">
                {currentHelp.title}
              </h2>
              <button
                onClick={() => setIsOpen(false)}
                className="text-gray-400 hover:text-gray-600 transition-colors"
              >
                <XMarkIcon className="h-6 w-6" />
              </button>
            </div>

            {/* Content */}
            <div className="p-6 space-y-6">
              {/* Description */}
              <div>
                <p className="text-gray-700 leading-relaxed">
                  {currentHelp.description}
                </p>
              </div>

              {/* Tips */}
              <div>
                <h3 className="text-lg font-medium text-gray-900 mb-3">
                  💡 Tips & Best Practices
                </h3>
                <ul className="space-y-2">
                  {currentHelp.tips.map((tip, index) => (
                    <li key={index} className="flex items-start space-x-2">
                      <span className="text-blue-600 mt-1">•</span>
                      <span className="text-gray-700 text-sm">{tip}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Terminology */}
              {currentHelp.terminology && (
                <div>
                  <h3 className="text-lg font-medium text-gray-900 mb-3">
                    📚 Key Terms
                  </h3>
                  <div className="space-y-3">
                    {currentHelp.terminology.map((term, index) => (
                      <div key={index} className="bg-gray-50 rounded-lg p-3">
                        <dt className="font-medium text-gray-900 text-sm">
                          {term.term}
                        </dt>
                        <dd className="text-gray-700 text-sm mt-1">
                          {term.definition}
                        </dd>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Next Steps */}
              {currentHelp.nextSteps && (
                <div>
                  <h3 className="text-lg font-medium text-gray-900 mb-3">
                    🎯 What to Do Next
                  </h3>
                  <ol className="space-y-2">
                    {currentHelp.nextSteps.map((step, index) => (
                      <li key={index} className="flex items-start space-x-2">
                        <span className="bg-blue-100 text-blue-800 text-xs font-medium px-2 py-1 rounded-full min-w-[24px] text-center">
                          {index + 1}
                        </span>
                        <span className="text-gray-700 text-sm">{step}</span>
                      </li>
                    ))}
                  </ol>
                </div>
              )}
            </div>

            {/* Footer */}
            <div className="px-6 py-4 bg-gray-50 border-t border-gray-200 rounded-b-lg">
              <div className="flex items-center justify-between">
                <p className="text-xs text-gray-500">
                  This help is contextual to your current step: <strong>{state.currentStep}</strong>
                </p>
                <button
                  onClick={() => setIsOpen(false)}
                  className="btn-primary text-sm px-4 py-2"
                >
                  Got it!
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ContextualHelp;