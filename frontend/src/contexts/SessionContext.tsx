import React, { createContext, useContext, useReducer, useEffect, ReactNode } from 'react';
import { sessionService } from '../services/sessionService';
import { useAuth } from './AuthContext';

// Session state interface
export interface SessionState {
  currentSession: {
    session_id: string;
    name: string;
    description?: string;
    created_at: string;
    updated_at?: string;
    last_accessed?: string;
  } | null;
  availableSessions: Array<{
    session_id: string;
    name: string;
    description?: string;
    created_at: string;
    updated_at?: string;
    last_accessed?: string;
  }>;
  sessionState: {
    source_state: any;
    profiling_state: any;
    semantic_state: any;
    modeling_state: any;
    kpi_state: any;
    version: number;
    updated_at: string;
  } | null;
  isLoading: boolean;
  error: string | null;
}

// Action types
export enum SessionActionType {
  SET_LOADING = 'SET_LOADING',
  SET_ERROR = 'SET_ERROR',
  CLEAR_ERROR = 'CLEAR_ERROR',
  SET_CURRENT_SESSION = 'SET_CURRENT_SESSION',
  SET_AVAILABLE_SESSIONS = 'SET_AVAILABLE_SESSIONS',
  SET_SESSION_STATE = 'SET_SESSION_STATE',
  UPDATE_STATE_LAYER = 'UPDATE_STATE_LAYER',
  CLEAR_SESSION = 'CLEAR_SESSION',
}

// Action interfaces
export type SessionAction =
  | { type: SessionActionType.SET_LOADING; payload: boolean }
  | { type: SessionActionType.SET_ERROR; payload: string }
  | { type: SessionActionType.CLEAR_ERROR }
  | { type: SessionActionType.SET_CURRENT_SESSION; payload: SessionState['currentSession'] }
  | { type: SessionActionType.SET_AVAILABLE_SESSIONS; payload: SessionState['availableSessions'] }
  | { type: SessionActionType.SET_SESSION_STATE; payload: SessionState['sessionState'] }
  | { type: SessionActionType.UPDATE_STATE_LAYER; payload: { layer: string; data: any } }
  | { type: SessionActionType.CLEAR_SESSION };

// Initial state
const initialState: SessionState = {
  currentSession: null,
  availableSessions: [],
  sessionState: null,
  isLoading: false,
  error: null,
};

// Reducer function
function sessionReducer(state: SessionState, action: SessionAction): SessionState {
  switch (action.type) {
    case SessionActionType.SET_LOADING:
      return {
        ...state,
        isLoading: action.payload,
      };

    case SessionActionType.SET_ERROR:
      return {
        ...state,
        error: action.payload,
        isLoading: false,
      };

    case SessionActionType.CLEAR_ERROR:
      return {
        ...state,
        error: null,
      };

    case SessionActionType.SET_CURRENT_SESSION:
      return {
        ...state,
        currentSession: action.payload,
      };

    case SessionActionType.SET_AVAILABLE_SESSIONS:
      return {
        ...state,
        availableSessions: action.payload,
      };

    case SessionActionType.SET_SESSION_STATE:
      return {
        ...state,
        sessionState: action.payload,
      };

    case SessionActionType.UPDATE_STATE_LAYER:
      if (!state.sessionState) {
        return state;
      }
      
      const layerKey = `${action.payload.layer}_state`;
      return {
        ...state,
        sessionState: {
          ...state.sessionState,
          [layerKey]: action.payload.data,
          version: state.sessionState.version + 1,
          updated_at: new Date().toISOString(),
        },
      };

    case SessionActionType.CLEAR_SESSION:
      return {
        ...state,
        currentSession: null,
        sessionState: null,
      };

    default:
      return state;
  }
}

// Context interface
export interface SessionContextType {
  state: SessionState;
  dispatch: React.Dispatch<SessionAction>;
  
  // Helper functions
  createSession: (name: string, description?: string) => Promise<void>;
  loadSession: (sessionId: string) => Promise<void>;
  listSessions: () => Promise<void>;
  updateStateLayer: (layer: string, data: any) => Promise<void>;
  getStateLayer: (layer: string) => Promise<any>;
  deleteSession: (sessionId: string) => Promise<void>;
  clearError: () => void;
}

// Create context
const SessionContext = createContext<SessionContextType | undefined>(undefined);

// Provider component
export const SessionProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [state, dispatch] = useReducer(sessionReducer, initialState);
  const { state: authState } = useAuth();

  // Load sessions when user is authenticated
  useEffect(() => {
    if (authState.isAuthenticated && !authState.isLoading) {
      listSessions();
      
      // Try to restore current session from localStorage
      const currentSession = sessionService.getCurrentSession();
      if (currentSession) {
        loadSession(currentSession.session_id);
      }
    } else if (!authState.isAuthenticated) {
      // Clear session data when not authenticated
      dispatch({ type: SessionActionType.CLEAR_SESSION });
      dispatch({ type: SessionActionType.SET_AVAILABLE_SESSIONS, payload: [] });
    }
  }, [authState.isAuthenticated, authState.isLoading]);

  const createSession = async (name: string, description?: string): Promise<void> => {
    dispatch({ type: SessionActionType.SET_LOADING, payload: true });
    dispatch({ type: SessionActionType.CLEAR_ERROR });

    try {
      const session = await sessionService.createSession(name, description);
      
      dispatch({
        type: SessionActionType.SET_CURRENT_SESSION,
        payload: {
          session_id: session.session_id,
          name: session.name,
          description: session.description,
          created_at: session.created_at,
        },
      });

      // Initialize empty state
      dispatch({
        type: SessionActionType.SET_SESSION_STATE,
        payload: {
          source_state: {},
          profiling_state: {},
          semantic_state: {},
          modeling_state: {},
          kpi_state: {},
          version: 1,
          updated_at: new Date().toISOString(),
        },
      });

      // Refresh session list
      await listSessions();
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || error.message || 'Failed to create session';
      dispatch({ type: SessionActionType.SET_ERROR, payload: errorMessage });
      throw error;
    } finally {
      dispatch({ type: SessionActionType.SET_LOADING, payload: false });
    }
  };

  const loadSession = async (sessionId: string): Promise<void> => {
    dispatch({ type: SessionActionType.SET_LOADING, payload: true });
    dispatch({ type: SessionActionType.CLEAR_ERROR });

    try {
      const sessionData = await sessionService.loadSession(sessionId);
      
      dispatch({
        type: SessionActionType.SET_CURRENT_SESSION,
        payload: {
          session_id: sessionData.session.session_id,
          name: sessionData.session.name,
          description: sessionData.session.description,
          created_at: sessionData.session.created_at,
          updated_at: sessionData.session.updated_at,
          last_accessed: sessionData.session.last_accessed,
        },
      });

      dispatch({
        type: SessionActionType.SET_SESSION_STATE,
        payload: sessionData.state,
      });
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || error.message || 'Failed to load session';
      dispatch({ type: SessionActionType.SET_ERROR, payload: errorMessage });
      throw error;
    } finally {
      dispatch({ type: SessionActionType.SET_LOADING, payload: false });
    }
  };

  const listSessions = async (): Promise<void> => {
    try {
      const sessions = await sessionService.listSessions();
      
      dispatch({
        type: SessionActionType.SET_AVAILABLE_SESSIONS,
        payload: sessions.map(session => ({
          session_id: session.session_id,
          name: session.name,
          description: session.description,
          created_at: session.created_at,
          updated_at: session.updated_at,
          last_accessed: session.last_accessed,
        })),
      });
    } catch (error: any) {
      console.error('Failed to list sessions:', error);
      // Don't show error for listing sessions as it's not critical
    }
  };

  const updateStateLayer = async (layer: string, data: any): Promise<void> => {
    if (!state.currentSession) {
      throw new Error('No active session');
    }

    try {
      await sessionService.updateSessionState(layer, data);
      
      // Update local state
      dispatch({
        type: SessionActionType.UPDATE_STATE_LAYER,
        payload: { layer, data },
      });
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || error.message || 'Failed to update session state';
      dispatch({ type: SessionActionType.SET_ERROR, payload: errorMessage });
      throw error;
    }
  };

  const getStateLayer = async (layer: string): Promise<any> => {
    if (!state.currentSession) {
      throw new Error('No active session');
    }

    try {
      return await sessionService.getSessionStateLayer(layer);
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || error.message || 'Failed to get session state';
      dispatch({ type: SessionActionType.SET_ERROR, payload: errorMessage });
      throw error;
    }
  };

  const deleteSession = async (sessionId: string): Promise<void> => {
    dispatch({ type: SessionActionType.SET_LOADING, payload: true });
    dispatch({ type: SessionActionType.CLEAR_ERROR });

    try {
      await sessionService.deleteSession(sessionId);
      
      // Clear current session if it was deleted
      if (state.currentSession?.session_id === sessionId) {
        dispatch({ type: SessionActionType.CLEAR_SESSION });
      }

      // Refresh session list
      await listSessions();
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || error.message || 'Failed to delete session';
      dispatch({ type: SessionActionType.SET_ERROR, payload: errorMessage });
      throw error;
    } finally {
      dispatch({ type: SessionActionType.SET_LOADING, payload: false });
    }
  };

  const clearError = (): void => {
    dispatch({ type: SessionActionType.CLEAR_ERROR });
  };

  const contextValue: SessionContextType = {
    state,
    dispatch,
    createSession,
    loadSession,
    listSessions,
    updateStateLayer,
    getStateLayer,
    deleteSession,
    clearError,
  };

  return (
    <SessionContext.Provider value={contextValue}>
      {children}
    </SessionContext.Provider>
  );
};

// Hook to use session context
export const useSession = (): SessionContextType => {
  const context = useContext(SessionContext);
  if (context === undefined) {
    throw new Error('useSession must be used within a SessionProvider');
  }
  return context;
};

export default SessionContext;