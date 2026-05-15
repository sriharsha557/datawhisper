import React from 'react';
import { WorkflowProvider } from '../contexts/WorkflowContext';
import WorkflowContainer from '../components/Workflow/WorkflowContainer';

const WorkflowPage: React.FC = () => {
  return (
    <WorkflowProvider>
      <WorkflowContainer />
    </WorkflowProvider>
  );
};

export default WorkflowPage;