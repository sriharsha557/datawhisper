import React, { useState } from 'react';
import { useSession } from '../../contexts/SessionContext';
import { useAuth } from '../../contexts/AuthContext';

const SessionManager: React.FC = () => {
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newSessionName, setNewSessionName] = useState('');
  const [newSessionDescription, setNewSessionDescription] = useState('');
  
  const { state: sessionState, createSession, loadSession, deleteSession, clearError } = useSession();
  const { logout } = useAuth();

  const handleCreateSession = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!newSessionName.trim()) {
      return;
    }

    try {
      await createSession(newSessionName.trim(), newSessionDescription.trim() || undefined);
      setNewSessionName('');
      setNewSessionDescription('');
      setShowCreateForm(false);
    } catch (error) {
      console.error('Failed to create session:', error);
    }
  };

  const handleLoadSession = async (sessionId: string) => {
    try {
      await loadSession(sessionId);
    } catch (error) {
      console.error('Failed to load session:', error);
    }
  };

  const handleDeleteSession = async (sessionId: string) => {
    if (!window.confirm('Are you sure you want to delete this session? This action cannot be undone.')) {
      return;
    }

    try {
      await deleteSession(sessionId);
    } catch (error) {
      console.error('Failed to delete session:', error);
    }
  };

  const handleLogout = async () => {
    if (window.confirm('Are you sure you want to logout?')) {
      await logout();
    }
  };

  return (
    <div className="bg-white shadow rounded-lg">
      <div className="px-4 py-5 sm:p-6">
        <div className="flex justify-between items-center mb-6">
          <h3 className="text-lg leading-6 font-medium text-gray-900">
            Session Management
          </h3>
          <button
            onClick={handleLogout}
            className="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
          >
            Logout
          </button>
        </div>

        {sessionState.error && (
          <div className="mb-4 rounded-md bg-red-50 p-4">
            <div className="flex">
              <div className="ml-3">
                <h3 className="text-sm font-medium text-red-800">Error</h3>
                <div className="mt-2 text-sm text-red-700">
                  {sessionState.error}
                </div>
                <div className="mt-3">
                  <button
                    onClick={clearError}
                    className="text-sm font-medium text-red-800 hover:text-red-600"
                  >
                    Dismiss
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Current Session */}
        {sessionState.currentSession && (
          <div className="mb-6 p-4 bg-blue-50 rounded-lg">
            <h4 className="text-sm font-medium text-blue-900 mb-2">Current Session</h4>
            <div className="text-sm text-blue-800">
              <p className="font-medium">{sessionState.currentSession.name}</p>
              {sessionState.currentSession.description && (
                <p className="text-blue-600">{sessionState.currentSession.description}</p>
              )}
              <p className="text-xs text-blue-600 mt-1">
                Created: {new Date(sessionState.currentSession.created_at).toLocaleString()}
              </p>
              {sessionState.sessionState && (
                <p className="text-xs text-blue-600">
                  Version: {sessionState.sessionState.version} | 
                  Updated: {new Date(sessionState.sessionState.updated_at).toLocaleString()}
                </p>
              )}
            </div>
          </div>
        )}

        {/* Create New Session */}
        <div className="mb-6">
          {!showCreateForm ? (
            <button
              onClick={() => setShowCreateForm(true)}
              className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
            >
              Create New Session
            </button>
          ) : (
            <form onSubmit={handleCreateSession} className="space-y-4">
              <div>
                <label htmlFor="session-name" className="block text-sm font-medium text-gray-700">
                  Session Name *
                </label>
                <input
                  type="text"
                  id="session-name"
                  value={newSessionName}
                  onChange={(e) => setNewSessionName(e.target.value)}
                  className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  placeholder="Enter session name"
                  required
                />
              </div>
              <div>
                <label htmlFor="session-description" className="block text-sm font-medium text-gray-700">
                  Description
                </label>
                <textarea
                  id="session-description"
                  value={newSessionDescription}
                  onChange={(e) => setNewSessionDescription(e.target.value)}
                  rows={3}
                  className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  placeholder="Optional description"
                />
              </div>
              <div className="flex space-x-3">
                <button
                  type="submit"
                  disabled={sessionState.isLoading || !newSessionName.trim()}
                  className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {sessionState.isLoading ? 'Creating...' : 'Create'}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowCreateForm(false);
                    setNewSessionName('');
                    setNewSessionDescription('');
                  }}
                  className="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md shadow-sm text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
                >
                  Cancel
                </button>
              </div>
            </form>
          )}
        </div>

        {/* Available Sessions */}
        <div>
          <h4 className="text-sm font-medium text-gray-900 mb-3">Available Sessions</h4>
          {sessionState.availableSessions.length === 0 ? (
            <p className="text-sm text-gray-500">No sessions available</p>
          ) : (
            <div className="space-y-2">
              {sessionState.availableSessions.map((session) => (
                <div
                  key={session.session_id}
                  className={`p-3 border rounded-lg ${
                    sessionState.currentSession?.session_id === session.session_id
                      ? 'border-blue-300 bg-blue-50'
                      : 'border-gray-200 hover:border-gray-300'
                  }`}
                >
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <h5 className="text-sm font-medium text-gray-900">{session.name}</h5>
                      {session.description && (
                        <p className="text-sm text-gray-600 mt-1">{session.description}</p>
                      )}
                      <p className="text-xs text-gray-500 mt-1">
                        Created: {new Date(session.created_at).toLocaleString()}
                        {session.last_accessed && (
                          <> | Last accessed: {new Date(session.last_accessed).toLocaleString()}</>
                        )}
                      </p>
                    </div>
                    <div className="flex space-x-2 ml-4">
                      {sessionState.currentSession?.session_id !== session.session_id && (
                        <button
                          onClick={() => handleLoadSession(session.session_id)}
                          disabled={sessionState.isLoading}
                          className="text-sm text-indigo-600 hover:text-indigo-500 disabled:opacity-50"
                        >
                          Load
                        </button>
                      )}
                      <button
                        onClick={() => handleDeleteSession(session.session_id)}
                        disabled={sessionState.isLoading}
                        className="text-sm text-red-600 hover:text-red-500 disabled:opacity-50"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SessionManager;