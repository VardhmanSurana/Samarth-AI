import axios from 'axios';
import { QueryResponse, SessionsResponse } from './types';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
const API_KEY = process.env.REACT_APP_API_KEY;

const headers: Record<string, string> = {
  'Content-Type': 'application/json',
};

// Only add API key if it's set (for production)
if (API_KEY) {
  headers['X-API-Key'] = API_KEY;
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers,
});

export const chatAPI = {
  sendQuery: async (message: string, sessionId?: string): Promise<QueryResponse> => {
    const response = await apiClient.post<QueryResponse>('/query', {
      message,
      session_id: sessionId,
    });
    return response.data;
  },

  getSessions: async (): Promise<SessionsResponse> => {
    const response = await apiClient.get<SessionsResponse>('/sessions');
    return response.data;
  },

  getSession: async (sessionId: string) => {
    const response = await apiClient.get(`/session/${sessionId}`);
    return response.data;
  },

  deleteSession: async (sessionId: string) => {
    const response = await apiClient.delete(`/session/${sessionId}`);
    return response.data;
  },

  healthCheck: async () => {
    const response = await apiClient.get('/health');
    return response.data;
  },
};
