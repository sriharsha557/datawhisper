import axios from 'axios';

interface LoginResponse {
  access_token: string;
  token_type: string;
  user_id: string;
  username: string;
  expires_in: number;
}

interface UserInfo {
  user_id: string;
  username: string;
}

interface SessionInfo {
  session_id: string;
  name: string;
  description?: string;
  created_at: string;
  updated_at?: string;
  last_accessed?: string;
}

interface SessionWithState {
  session: SessionInfo;
  state: {
    source_state: any;
    profiling_state: any;
    semantic_state: any;
    modeling_state: any;
    kpi_state: any;
    version: number;
    updated_at: string;
  };
}

class SessionService {
  private accessToken: string | null = null;
  private currentUser: UserInfo | null = null;
  private currentSession: SessionInfo | null = null;
  private baseURL = '/api/v1';

  constructor() {
    // Try to restore auth token from localStorage
    this.accessToken = localStorage.getItem('access_token');
    const userStr = localStorage.getItem('current_user');
    if (userStr) {
      try {
        this.currentUser = JSON.parse(userStr);
      } catch (e) {
        console.warn('Failed to parse stored user info');
      }
    }
    
    const sessionStr = localStorage.getItem('current_session');
    if (sessionStr) {
      try {
        this.currentSession = JSON.parse(sessionStr);
      } catch (e) {
        console.warn('Failed to parse stored session info');
      }
    }
    
    console.log('SessionService initialized with token:', !!this.accessToken);
  }

  // Authentication methods
  async login(username: string, password: string): Promise<LoginResponse> {
    try {
      console.log('Logging in user:', username);
      const response = await axios.post(`${this.baseURL}/auth/login`, {
        username,
        password
      });
      
      const loginData: LoginResponse = response.data;
      
      // Store auth token and user info
      this.accessToken = loginData.access_token;
      this.currentUser = {
        user_id: loginData.user_id,
        username: loginData.username
      };
      
      localStorage.setItem('access_token', this.accessToken);
      localStorage.setItem('current_user', JSON.stringify(this.currentUser));
      
      console.log('Login successful for user:', username);
      return loginData;
    } catch (error) {
      console.error('Login failed:', error);
      throw error;
    }
  }

  async logout(): Promise<void> {
    try {
      // Clean up current session if exists
      if (this.currentSession) {
        // Note: We don't delete the session from the server as it should persist
        this.currentSession = null;
        localStorage.removeItem('current_session');
      }
      
      // Clear auth data
      this.accessToken = null;
      this.currentUser = null;
      localStorage.removeItem('access_token');
      localStorage.removeItem('current_user');
      
      console.log('Logout successful');
    } catch (error) {
      console.error('Logout error:', error);
    }
  }

  async getCurrentUser(): Promise<UserInfo> {
    if (!this.accessToken) {
      throw new Error('Not authenticated');
    }

    try {
      const response = await axios.get(`${this.baseURL}/auth/me`, {
        headers: {
          'Authorization': `Bearer ${this.accessToken}`
        }
      });
      
      this.currentUser = response.data;
      localStorage.setItem('current_user', JSON.stringify(this.currentUser));
      
      if (!this.currentUser) {
        throw new Error('No user data received');
      }
      
      return this.currentUser;
    } catch (error) {
      console.error('Failed to get current user:', error);
      // Clear invalid token
      this.clearAuth();
      throw error;
    }
  }

  async verifyToken(): Promise<boolean> {
    if (!this.accessToken) {
      return false;
    }

    try {
      await axios.post(`${this.baseURL}/auth/verify`, {}, {
        headers: {
          'Authorization': `Bearer ${this.accessToken}`
        }
      });
      return true;
    } catch (error) {
      console.error('Token verification failed:', error);
      this.clearAuth();
      return false;
    }
  }

  // Session management methods
  async createSession(name: string, description?: string): Promise<SessionInfo> {
    if (!this.accessToken) {
      throw new Error('Not authenticated');
    }

    try {
      console.log('Creating new session:', name);
      const response = await axios.post(`${this.baseURL}/sessions`, {
        name,
        description
      }, {
        headers: {
          'Authorization': `Bearer ${this.accessToken}`
        }
      });
      
      const sessionInfo: SessionInfo = response.data;
      this.currentSession = sessionInfo;
      localStorage.setItem('current_session', JSON.stringify(sessionInfo));
      
      console.log('Session created successfully:', sessionInfo.session_id);
      return sessionInfo;
    } catch (error) {
      console.error('Failed to create session:', error);
      throw error;
    }
  }

  async listSessions(): Promise<SessionInfo[]> {
    if (!this.accessToken) {
      throw new Error('Not authenticated');
    }

    try {
      const response = await axios.get(`${this.baseURL}/sessions`, {
        headers: {
          'Authorization': `Bearer ${this.accessToken}`
        }
      });
      
      return response.data;
    } catch (error) {
      console.error('Failed to list sessions:', error);
      throw error;
    }
  }

  async loadSession(sessionId: string): Promise<SessionWithState> {
    if (!this.accessToken) {
      throw new Error('Not authenticated');
    }

    try {
      console.log('Loading session:', sessionId);
      const response = await axios.get(`${this.baseURL}/sessions/${sessionId}`, {
        headers: {
          'Authorization': `Bearer ${this.accessToken}`
        }
      });
      
      const sessionData: SessionWithState = response.data;
      this.currentSession = sessionData.session;
      localStorage.setItem('current_session', JSON.stringify(sessionData.session));
      
      console.log('Session loaded successfully:', sessionId);
      return sessionData;
    } catch (error) {
      console.error('Failed to load session:', error);
      throw error;
    }
  }

  async updateSessionState(layer: string, stateData: any): Promise<void> {
    if (!this.accessToken || !this.currentSession) {
      throw new Error('Not authenticated or no active session');
    }

    try {
      console.log('Updating session state layer:', layer);
      await axios.put(`${this.baseURL}/sessions/${this.currentSession.session_id}/state`, {
        layer,
        state_data: stateData
      }, {
        headers: {
          'Authorization': `Bearer ${this.accessToken}`
        }
      });
      
      console.log('Session state updated successfully');
    } catch (error) {
      console.error('Failed to update session state:', error);
      throw error;
    }
  }

  async getSessionStateLayer(layer: string): Promise<any> {
    if (!this.accessToken || !this.currentSession) {
      throw new Error('Not authenticated or no active session');
    }

    try {
      const response = await axios.get(
        `${this.baseURL}/sessions/${this.currentSession.session_id}/state/${layer}`,
        {
          headers: {
            'Authorization': `Bearer ${this.accessToken}`
          }
        }
      );
      
      return response.data.data;
    } catch (error) {
      console.error('Failed to get session state layer:', error);
      throw error;
    }
  }

  async deleteSession(sessionId: string): Promise<void> {
    if (!this.accessToken) {
      throw new Error('Not authenticated');
    }

    try {
      await axios.delete(`${this.baseURL}/sessions/${sessionId}`, {
        headers: {
          'Authorization': `Bearer ${this.accessToken}`
        }
      });
      
      // Clear current session if it was deleted
      if (this.currentSession?.session_id === sessionId) {
        this.currentSession = null;
        localStorage.removeItem('current_session');
      }
      
      console.log('Session deleted successfully:', sessionId);
    } catch (error) {
      console.error('Failed to delete session:', error);
      throw error;
    }
  }

  // Utility methods
  isAuthenticated(): boolean {
    return !!this.accessToken;
  }

  getCurrentSession(): SessionInfo | null {
    return this.currentSession;
  }

  getAccessToken(): string | null {
    return this.accessToken;
  }

  getUserInfo(): UserInfo | null {
    return this.currentUser;
  }

  private clearAuth(): void {
    this.accessToken = null;
    this.currentUser = null;
    this.currentSession = null;
    localStorage.removeItem('access_token');
    localStorage.removeItem('current_user');
    localStorage.removeItem('current_session');
  }

  // Legacy methods for backward compatibility
  async ensureSession(): Promise<string> {
    // For backward compatibility, return session ID if available
    if (this.currentSession) {
      return this.currentSession.session_id;
    }
    
    // If not authenticated, throw error
    if (!this.isAuthenticated()) {
      throw new Error('Not authenticated - please login first');
    }
    
    // Create a default session
    const session = await this.createSession('Default Session', 'Auto-created session');
    return session.session_id;
  }

  async ensurePersistencePermission(dataDescription: string, dataSize?: number): Promise<string> {
    // For the new system, we don't need explicit persistence permission
    // Return a dummy ID for backward compatibility
    return 'auto-approved';
  }

  clearSession(): void {
    // Clear current session but keep auth
    this.currentSession = null;
    localStorage.removeItem('current_session');
  }
}

// Export singleton instance
export const sessionService = new SessionService();
export default sessionService;