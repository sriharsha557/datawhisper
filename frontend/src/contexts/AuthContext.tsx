import React, { createContext, useContext, useReducer, useEffect, ReactNode } from 'react';
import { sessionService } from '../services/sessionService';

// Auth state interface
export interface AuthState {
  isAuthenticated: boolean;
  isLoading: boolean;
  user: {
    user_id: string;
    username: string;
  } | null;
  error: string | null;
}

// Action types
export enum AuthActionType {
  SET_LOADING = 'SET_LOADING',
  LOGIN_SUCCESS = 'LOGIN_SUCCESS',
  LOGIN_FAILURE = 'LOGIN_FAILURE',
  LOGOUT = 'LOGOUT',
  SET_ERROR = 'SET_ERROR',
  CLEAR_ERROR = 'CLEAR_ERROR',
  SET_USER = 'SET_USER',
}

// Action interfaces
export type AuthAction =
  | { type: AuthActionType.SET_LOADING; payload: boolean }
  | { type: AuthActionType.LOGIN_SUCCESS; payload: { user_id: string; username: string } }
  | { type: AuthActionType.LOGIN_FAILURE; payload: string }
  | { type: AuthActionType.LOGOUT }
  | { type: AuthActionType.SET_ERROR; payload: string }
  | { type: AuthActionType.CLEAR_ERROR }
  | { type: AuthActionType.SET_USER; payload: { user_id: string; username: string } | null };

// Initial state
const initialState: AuthState = {
  isAuthenticated: false,
  isLoading: true, // Start with loading to check existing auth
  user: null,
  error: null,
};

// Reducer function
function authReducer(state: AuthState, action: AuthAction): AuthState {
  switch (action.type) {
    case AuthActionType.SET_LOADING:
      return {
        ...state,
        isLoading: action.payload,
      };

    case AuthActionType.LOGIN_SUCCESS:
      return {
        ...state,
        isAuthenticated: true,
        isLoading: false,
        user: action.payload,
        error: null,
      };

    case AuthActionType.LOGIN_FAILURE:
      return {
        ...state,
        isAuthenticated: false,
        isLoading: false,
        user: null,
        error: action.payload,
      };

    case AuthActionType.LOGOUT:
      return {
        ...state,
        isAuthenticated: false,
        isLoading: false,
        user: null,
        error: null,
      };

    case AuthActionType.SET_ERROR:
      return {
        ...state,
        error: action.payload,
        isLoading: false,
      };

    case AuthActionType.CLEAR_ERROR:
      return {
        ...state,
        error: null,
      };

    case AuthActionType.SET_USER:
      return {
        ...state,
        user: action.payload,
        isAuthenticated: !!action.payload,
        isLoading: false,
      };

    default:
      return state;
  }
}

// Context interface
export interface AuthContextType {
  state: AuthState;
  dispatch: React.Dispatch<AuthAction>;
  
  // Helper functions
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => Promise<void>;
  clearError: () => void;
}

// Create context
const AuthContext = createContext<AuthContextType | undefined>(undefined);

// Provider component
export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [state, dispatch] = useReducer(authReducer, initialState);

  // Check authentication status on mount
  useEffect(() => {
    checkAuth();
  }, []);

  const login = async (username: string, password: string): Promise<void> => {
    dispatch({ type: AuthActionType.SET_LOADING, payload: true });
    dispatch({ type: AuthActionType.CLEAR_ERROR });

    try {
      const loginResponse = await sessionService.login(username, password);
      
      dispatch({
        type: AuthActionType.LOGIN_SUCCESS,
        payload: {
          user_id: loginResponse.user_id,
          username: loginResponse.username,
        },
      });
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || error.message || 'Login failed';
      dispatch({
        type: AuthActionType.LOGIN_FAILURE,
        payload: errorMessage,
      });
      throw error;
    }
  };

  const logout = async (): Promise<void> => {
    dispatch({ type: AuthActionType.SET_LOADING, payload: true });

    try {
      await sessionService.logout();
      dispatch({ type: AuthActionType.LOGOUT });
    } catch (error) {
      console.error('Logout error:', error);
      // Even if logout fails, clear local state
      dispatch({ type: AuthActionType.LOGOUT });
    }
  };

  const checkAuth = async (): Promise<void> => {
    dispatch({ type: AuthActionType.SET_LOADING, payload: true });

    try {
      if (!sessionService.isAuthenticated()) {
        dispatch({ type: AuthActionType.SET_USER, payload: null });
        return;
      }

      // Verify token is still valid
      const isValid = await sessionService.verifyToken();
      if (!isValid) {
        dispatch({ type: AuthActionType.SET_USER, payload: null });
        return;
      }

      // Get current user info
      const user = await sessionService.getCurrentUser();
      dispatch({ type: AuthActionType.SET_USER, payload: user });
    } catch (error) {
      console.error('Auth check failed:', error);
      dispatch({ type: AuthActionType.SET_USER, payload: null });
    }
  };

  const clearError = (): void => {
    dispatch({ type: AuthActionType.CLEAR_ERROR });
  };

  const contextValue: AuthContextType = {
    state,
    dispatch,
    login,
    logout,
    checkAuth,
    clearError,
  };

  return (
    <AuthContext.Provider value={contextValue}>
      {children}
    </AuthContext.Provider>
  );
};

// Hook to use auth context
export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export default AuthContext;