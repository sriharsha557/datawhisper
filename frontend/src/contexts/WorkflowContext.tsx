import React, { createContext, useContext, useReducer, useEffect, ReactNode } from 'react';
import { DataSource, DataProfile, DimensionalModel, KPI } from '../types';
import { useSession } from './SessionContext';

// Workflow steps
export enum WorkflowStep {
  DATA_CONNECTION = 'data-connection',
  DATA_PROFILING = 'data-profiling',
  METADATA_ENHANCEMENT = 'metadata-enhancement',
  DIMENSIONAL_MODELING = 'dimensional-modeling',
  KPI_DEFINITION = 'kpi-definition',
  VISUALIZATION = 'visualization',
}

// Workflow state interface
export interface WorkflowState {
  currentStep: WorkflowStep;
  completedSteps: Set<WorkflowStep>;
  dataSource: DataSource | null;
  dataProfile: DataProfile | null;
  enhancedMetadata: any | null; // Enhanced metadata from LLM
  dimensionalModel: DimensionalModel | null;
  kpis: KPI[];
  isLoading: boolean;
  error: string | null;
  navigationHistory: WorkflowStep[];
}

// Action types
export enum WorkflowActionType {
  SET_STEP = 'SET_STEP',
  SET_DATA_SOURCE = 'SET_DATA_SOURCE',
  SET_DATA_PROFILE = 'SET_DATA_PROFILE',
  SET_ENHANCED_METADATA = 'SET_ENHANCED_METADATA',
  SET_DIMENSIONAL_MODEL = 'SET_DIMENSIONAL_MODEL',
  ADD_KPI = 'ADD_KPI',
  UPDATE_KPI = 'UPDATE_KPI',
  REMOVE_KPI = 'REMOVE_KPI',
  SET_LOADING = 'SET_LOADING',
  SET_ERROR = 'SET_ERROR',
  CLEAR_ERROR = 'CLEAR_ERROR',
  COMPLETE_STEP = 'COMPLETE_STEP',
  RESET_WORKFLOW = 'RESET_WORKFLOW',
  GO_BACK = 'GO_BACK',
  LOAD_FROM_SESSION = 'LOAD_FROM_SESSION',
}

// Action interfaces
export type WorkflowAction =
  | { type: WorkflowActionType.SET_STEP; payload: WorkflowStep }
  | { type: WorkflowActionType.SET_DATA_SOURCE; payload: DataSource | null }
  | { type: WorkflowActionType.SET_DATA_PROFILE; payload: DataProfile | null }
  | { type: WorkflowActionType.SET_ENHANCED_METADATA; payload: any | null }
  | { type: WorkflowActionType.SET_DIMENSIONAL_MODEL; payload: DimensionalModel | null }
  | { type: WorkflowActionType.ADD_KPI; payload: KPI }
  | { type: WorkflowActionType.UPDATE_KPI; payload: { id: string; kpi: Partial<KPI> } }
  | { type: WorkflowActionType.REMOVE_KPI; payload: string }
  | { type: WorkflowActionType.SET_LOADING; payload: boolean }
  | { type: WorkflowActionType.SET_ERROR; payload: string | null }
  | { type: WorkflowActionType.CLEAR_ERROR }
  | { type: WorkflowActionType.COMPLETE_STEP; payload: WorkflowStep }
  | { type: WorkflowActionType.RESET_WORKFLOW }
  | { type: WorkflowActionType.GO_BACK }
  | { type: WorkflowActionType.LOAD_FROM_SESSION; payload: Partial<WorkflowState> };

// Initial state
const initialState: WorkflowState = {
  currentStep: WorkflowStep.DATA_CONNECTION,
  completedSteps: new Set(),
  dataSource: null,
  dataProfile: null,
  enhancedMetadata: null,
  dimensionalModel: null,
  kpis: [],
  isLoading: false,
  error: null,
  navigationHistory: [WorkflowStep.DATA_CONNECTION],
};

// Reducer function
function workflowReducer(state: WorkflowState, action: WorkflowAction): WorkflowState {
  switch (action.type) {
    case WorkflowActionType.SET_STEP:
      return {
        ...state,
        currentStep: action.payload,
        navigationHistory: [...state.navigationHistory, action.payload],
      };

    case WorkflowActionType.SET_DATA_SOURCE:
      return {
        ...state,
        dataSource: action.payload,
      };

    case WorkflowActionType.SET_DATA_PROFILE:
      return {
        ...state,
        dataProfile: action.payload,
      };

    case WorkflowActionType.SET_ENHANCED_METADATA:
      return {
        ...state,
        enhancedMetadata: action.payload,
      };

    case WorkflowActionType.SET_DIMENSIONAL_MODEL:
      return {
        ...state,
        dimensionalModel: action.payload,
      };

    case WorkflowActionType.ADD_KPI:
      return {
        ...state,
        kpis: [...state.kpis, action.payload],
      };

    case WorkflowActionType.UPDATE_KPI:
      return {
        ...state,
        kpis: state.kpis.map(kpi =>
          kpi.id === action.payload.id ? { ...kpi, ...action.payload.kpi } : kpi
        ),
      };

    case WorkflowActionType.REMOVE_KPI:
      return {
        ...state,
        kpis: state.kpis.filter(kpi => kpi.id !== action.payload),
      };

    case WorkflowActionType.SET_LOADING:
      return {
        ...state,
        isLoading: action.payload,
      };

    case WorkflowActionType.SET_ERROR:
      return {
        ...state,
        error: action.payload,
        isLoading: false,
      };

    case WorkflowActionType.CLEAR_ERROR:
      return {
        ...state,
        error: null,
      };

    case WorkflowActionType.COMPLETE_STEP:
      const newCompletedSteps = new Set(state.completedSteps);
      newCompletedSteps.add(action.payload);
      return {
        ...state,
        completedSteps: newCompletedSteps,
      };

    case WorkflowActionType.RESET_WORKFLOW:
      return {
        ...initialState,
      };

    case WorkflowActionType.GO_BACK:
      const history = [...state.navigationHistory];
      history.pop(); // Remove current step
      const previousStep = history[history.length - 1] || WorkflowStep.DATA_CONNECTION;
      
      return {
        ...state,
        currentStep: previousStep,
        navigationHistory: history,
      };

    case WorkflowActionType.LOAD_FROM_SESSION:
      return {
        ...state,
        ...action.payload,
        // Ensure completedSteps is a Set
        completedSteps: action.payload.completedSteps instanceof Set 
          ? action.payload.completedSteps 
          : new Set(action.payload.completedSteps || []),
      };

    default:
      return state;
  }
}

// Context interface
export interface WorkflowContextType {
  state: WorkflowState;
  dispatch: React.Dispatch<WorkflowAction>;
  
  // Helper functions
  setStep: (step: WorkflowStep) => void;
  completeStep: (step: WorkflowStep) => void;
  setDataSource: (dataSource: DataSource | null) => void;
  setDataProfile: (profile: DataProfile | null) => void;
  setEnhancedMetadata: (metadata: any | null) => void;
  setDimensionalModel: (model: DimensionalModel | null) => void;
  addKPI: (kpi: KPI) => void;
  updateKPI: (id: string, kpi: Partial<KPI>) => void;
  removeKPI: (id: string) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  clearError: () => void;
  resetWorkflow: () => void;
  goBack: () => void;
  
  // Navigation helpers
  canNavigateToStep: (step: WorkflowStep) => boolean;
  getNextStep: () => WorkflowStep | null;
  getPreviousStep: () => WorkflowStep | null;
  isStepCompleted: (step: WorkflowStep) => boolean;
  getStepProgress: () => number;
}

// Create context
const WorkflowContext = createContext<WorkflowContextType | undefined>(undefined);

// Provider component
export const WorkflowProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [state, dispatch] = useReducer(workflowReducer, initialState);
  const { state: sessionState, updateStateLayer, getStateLayer } = useSession();

  // Load workflow state from session when session changes
  useEffect(() => {
    const loadWorkflowFromSession = async () => {
      if (sessionState.currentSession && sessionState.sessionState) {
        try {
          // Map session state layers to workflow state
          const workflowData: Partial<WorkflowState> = {};
          
          // Load source state
          if (sessionState.sessionState.source_state?.dataSource) {
            workflowData.dataSource = sessionState.sessionState.source_state.dataSource;
          }
          
          // Load profiling state
          if (sessionState.sessionState.profiling_state?.dataProfile) {
            workflowData.dataProfile = sessionState.sessionState.profiling_state.dataProfile;
          }
          
          // Load semantic state (enhanced metadata)
          if (sessionState.sessionState.semantic_state?.enhancedMetadata) {
            workflowData.enhancedMetadata = sessionState.sessionState.semantic_state.enhancedMetadata;
          }
          
          // Load modeling state
          if (sessionState.sessionState.modeling_state?.dimensionalModel) {
            workflowData.dimensionalModel = sessionState.sessionState.modeling_state.dimensionalModel;
          }
          
          // Load KPI state
          if (sessionState.sessionState.kpi_state?.kpis) {
            workflowData.kpis = sessionState.sessionState.kpi_state.kpis;
          }
          
          // Load workflow metadata
          if (sessionState.sessionState.source_state?.workflowMetadata) {
            const metadata = sessionState.sessionState.source_state.workflowMetadata;
            workflowData.currentStep = metadata.currentStep || WorkflowStep.DATA_CONNECTION;
            workflowData.completedSteps = new Set(metadata.completedSteps || []);
            workflowData.navigationHistory = metadata.navigationHistory || [WorkflowStep.DATA_CONNECTION];
          }
          
          if (Object.keys(workflowData).length > 0) {
            dispatch({ type: WorkflowActionType.LOAD_FROM_SESSION, payload: workflowData });
          }
        } catch (error) {
          console.error('Failed to load workflow from session:', error);
        }
      }
    };

    loadWorkflowFromSession();
  }, [sessionState.currentSession, sessionState.sessionState]);

  // Persist workflow state to session when it changes
  useEffect(() => {
    const persistWorkflowToSession = async () => {
      if (!sessionState.currentSession) {
        return;
      }

      try {
        // Update source state with data source and workflow metadata
        await updateStateLayer('source', {
          dataSource: state.dataSource,
          workflowMetadata: {
            currentStep: state.currentStep,
            completedSteps: Array.from(state.completedSteps),
            navigationHistory: state.navigationHistory,
          },
        });

        // Update profiling state
        if (state.dataProfile) {
          await updateStateLayer('profiling', {
            dataProfile: state.dataProfile,
          });
        }

        // Update semantic state (enhanced metadata)
        if (state.enhancedMetadata) {
          await updateStateLayer('semantic', {
            enhancedMetadata: state.enhancedMetadata,
          });
        }

        // Update modeling state
        if (state.dimensionalModel) {
          await updateStateLayer('modeling', {
            dimensionalModel: state.dimensionalModel,
          });
        }

        // Update KPI state
        if (state.kpis.length > 0) {
          await updateStateLayer('kpi', {
            kpis: state.kpis,
          });
        }
      } catch (error) {
        console.error('Failed to persist workflow to session:', error);
      }
    };

    // Debounce the persistence to avoid too many updates
    const timeoutId = setTimeout(persistWorkflowToSession, 1000);
    return () => clearTimeout(timeoutId);
  }, [
    state.dataSource,
    state.dataProfile,
    state.enhancedMetadata,
    state.dimensionalModel,
    state.kpis,
    state.currentStep,
    state.completedSteps,
    state.navigationHistory,
    sessionState.currentSession,
    updateStateLayer,
  ]);

  // Helper functions
  const setStep = (step: WorkflowStep) => {
    dispatch({ type: WorkflowActionType.SET_STEP, payload: step });
  };

  const completeStep = (step: WorkflowStep) => {
    dispatch({ type: WorkflowActionType.COMPLETE_STEP, payload: step });
  };

  const setDataSource = (dataSource: DataSource | null) => {
    dispatch({ type: WorkflowActionType.SET_DATA_SOURCE, payload: dataSource });
  };

  const setDataProfile = (profile: DataProfile | null) => {
    dispatch({ type: WorkflowActionType.SET_DATA_PROFILE, payload: profile });
  };

  const setEnhancedMetadata = (metadata: any | null) => {
    dispatch({ type: WorkflowActionType.SET_ENHANCED_METADATA, payload: metadata });
  };

  const setDimensionalModel = (model: DimensionalModel | null) => {
    dispatch({ type: WorkflowActionType.SET_DIMENSIONAL_MODEL, payload: model });
  };

  const addKPI = (kpi: KPI) => {
    dispatch({ type: WorkflowActionType.ADD_KPI, payload: kpi });
  };

  const updateKPI = (id: string, kpi: Partial<KPI>) => {
    dispatch({ type: WorkflowActionType.UPDATE_KPI, payload: { id, kpi } });
  };

  const removeKPI = (id: string) => {
    dispatch({ type: WorkflowActionType.REMOVE_KPI, payload: id });
  };

  const setLoading = (loading: boolean) => {
    dispatch({ type: WorkflowActionType.SET_LOADING, payload: loading });
  };

  const setError = (error: string | null) => {
    dispatch({ type: WorkflowActionType.SET_ERROR, payload: error });
  };

  const clearError = () => {
    dispatch({ type: WorkflowActionType.CLEAR_ERROR });
  };

  const resetWorkflow = () => {
    dispatch({ type: WorkflowActionType.RESET_WORKFLOW });
  };

  const goBack = () => {
    dispatch({ type: WorkflowActionType.GO_BACK });
  };

  // Navigation helpers
  const canNavigateToStep = (step: WorkflowStep): boolean => {
    const stepOrder = [
      WorkflowStep.DATA_CONNECTION,
      WorkflowStep.DATA_PROFILING,
      WorkflowStep.METADATA_ENHANCEMENT,
      WorkflowStep.DIMENSIONAL_MODELING,
      WorkflowStep.KPI_DEFINITION,
      WorkflowStep.VISUALIZATION,
    ];

    const currentIndex = stepOrder.indexOf(state.currentStep);
    const targetIndex = stepOrder.indexOf(step);

    // Can always go back to previous steps
    if (targetIndex <= currentIndex) {
      return true;
    }

    // Can only go forward if previous steps are completed
    for (let i = 0; i < targetIndex; i++) {
      if (!state.completedSteps.has(stepOrder[i])) {
        return false;
      }
    }

    return true;
  };

  const getNextStep = (): WorkflowStep | null => {
    const stepOrder = [
      WorkflowStep.DATA_CONNECTION,
      WorkflowStep.DATA_PROFILING,
      WorkflowStep.METADATA_ENHANCEMENT,
      WorkflowStep.DIMENSIONAL_MODELING,
      WorkflowStep.KPI_DEFINITION,
      WorkflowStep.VISUALIZATION,
    ];

    const currentIndex = stepOrder.indexOf(state.currentStep);
    if (currentIndex < stepOrder.length - 1) {
      return stepOrder[currentIndex + 1];
    }
    return null;
  };

  const getPreviousStep = (): WorkflowStep | null => {
    const stepOrder = [
      WorkflowStep.DATA_CONNECTION,
      WorkflowStep.DATA_PROFILING,
      WorkflowStep.METADATA_ENHANCEMENT,
      WorkflowStep.DIMENSIONAL_MODELING,
      WorkflowStep.KPI_DEFINITION,
      WorkflowStep.VISUALIZATION,
    ];

    const currentIndex = stepOrder.indexOf(state.currentStep);
    if (currentIndex > 0) {
      return stepOrder[currentIndex - 1];
    }
    return null;
  };

  const isStepCompleted = (step: WorkflowStep): boolean => {
    return state.completedSteps.has(step);
  };

  const getStepProgress = (): number => {
    const totalSteps = 6; // Updated for new metadata enhancement step
    const completedCount = state.completedSteps.size;
    return (completedCount / totalSteps) * 100;
  };

  const contextValue: WorkflowContextType = {
    state,
    dispatch,
    setStep,
    completeStep,
    setDataSource,
    setDataProfile,
    setEnhancedMetadata,
    setDimensionalModel,
    addKPI,
    updateKPI,
    removeKPI,
    setLoading,
    setError,
    clearError,
    resetWorkflow,
    goBack,
    canNavigateToStep,
    getNextStep,
    getPreviousStep,
    isStepCompleted,
    getStepProgress,
  };

  return (
    <WorkflowContext.Provider value={contextValue}>
      {children}
    </WorkflowContext.Provider>
  );
};

// Hook to use workflow context
export const useWorkflow = (): WorkflowContextType => {
  const context = useContext(WorkflowContext);
  if (context === undefined) {
    throw new Error('useWorkflow must be used within a WorkflowProvider');
  }
  return context;
};

export default WorkflowContext;