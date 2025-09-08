/**
 * API service layer for HTTP communications with the backend
 */
import axios, { AxiosInstance, AxiosResponse, AxiosError } from 'axios';
import { toast } from 'react-hot-toast';
import type { ApiError, AuthTokens } from '@/types';

// API configuration
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000, // 30 seconds
  headers: {
    'Content-Type': 'application/json',
  },
});

// Token management
const TOKEN_KEY = 'ai_learning_notes_token';
const REFRESH_TOKEN_KEY = 'ai_learning_notes_refresh_token';

export const tokenManager = {
  getToken: (): string | null => {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  },

  getRefreshToken: (): string | null => {
    try {
      return localStorage.getItem(REFRESH_TOKEN_KEY);
    } catch {
      return null;
    }
  },

  setTokens: (tokens: AuthTokens): void => {
    try {
      localStorage.setItem(TOKEN_KEY, tokens.access_token);
      localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
    } catch (error) {
      console.error('Failed to save tokens:', error);
    }
  },

  clearTokens: (): void => {
    try {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(REFRESH_TOKEN_KEY);
    } catch (error) {
      console.error('Failed to clear tokens:', error);
    }
  },

  isTokenExpired: (token: string): boolean => {
    try {
      const payload = JSON.parse(atob(token.split('.')[1]));
      const exp = payload.exp * 1000; // Convert to milliseconds
      return Date.now() >= exp;
    } catch {
      return true; // Treat malformed tokens as expired
    }
  },
};

// Request interceptor - Add auth token
api.interceptors.request.use(
  (config) => {
    const token = tokenManager.getToken();
    if (token && !tokenManager.isTokenExpired(token)) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    
    // Add timestamp to prevent caching issues
    if (config.method === 'get') {
      config.params = {
        ...config.params,
        _t: Date.now(),
      };
    }
    
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor - Handle auth errors and token refresh
api.interceptors.response.use(
  (response: AxiosResponse) => response,
  async (error: AxiosError) => {
    const original = error.config;
    
    // Handle token refresh for 401 errors
    if (error.response?.status === 401 && !original?._retry) {
      original._retry = true;
      
      const refreshToken = tokenManager.getRefreshToken();
      if (refreshToken && !tokenManager.isTokenExpired(refreshToken)) {
        try {
          const response = await axios.post(`${API_BASE_URL}/auth/refresh`, {
            refresh_token: refreshToken,
          });
          
          const newTokens: AuthTokens = response.data;
          tokenManager.setTokens(newTokens);
          
          // Retry the original request
          if (original?.headers) {
            original.headers.Authorization = `Bearer ${newTokens.access_token}`;
          }
          
          return api(original);
        } catch (refreshError) {
          // Refresh failed, redirect to login
          tokenManager.clearTokens();
          window.location.href = '/login';
          return Promise.reject(refreshError);
        }
      } else {
        // No valid refresh token, redirect to login
        tokenManager.clearTokens();
        window.location.href = '/login';
      }
    }
    
    // Handle other errors
    const apiError: ApiError = {
      detail: 'An unexpected error occurred',
      timestamp: new Date().toISOString(),
      path: original?.url,
    };
    
    if (error.response?.data) {
      const errorData = error.response.data as any;
      apiError.detail = errorData.detail || errorData.message || apiError.detail;
      apiError.error_code = errorData.error_code;
    } else if (error.message) {
      apiError.detail = error.message;
    }
    
    // Show error toast for non-401 errors
    if (error.response?.status !== 401) {
      toast.error(apiError.detail);
    }
    
    return Promise.reject(apiError);
  }
);

// Utility function to handle API responses
export const handleApiResponse = <T>(response: AxiosResponse<T>): T => {
  return response.data;
};

// Utility function to handle API errors
export const handleApiError = (error: any): never => {
  if (error.response?.data) {
    throw error.response.data;
  }
  throw error;
};

// Health check
export const checkApiHealth = async (): Promise<boolean> => {
  try {
    await api.get('/health');
    return true;
  } catch {
    return false;
  }
};

// Generic CRUD operations
export const apiCrud = {
  get: async <T>(endpoint: string, params?: Record<string, any>): Promise<T> => {
    const response = await api.get(endpoint, { params });
    return handleApiResponse(response);
  },

  post: async <T>(
    endpoint: string,
    data?: any,
    config?: any
  ): Promise<T> => {
    const response = await api.post(endpoint, data, config);
    return handleApiResponse(response);
  },

  put: async <T>(endpoint: string, data?: any): Promise<T> => {
    const response = await api.put(endpoint, data);
    return handleApiResponse(response);
  },

  patch: async <T>(endpoint: string, data?: any): Promise<T> => {
    const response = await api.patch(endpoint, data);
    return handleApiResponse(response);
  },

  delete: async <T>(endpoint: string): Promise<T> => {
    const response = await api.delete(endpoint);
    return handleApiResponse(response);
  },
};

// File upload utility
export const uploadFile = async (
  endpoint: string,
  file: File,
  onProgress?: (progress: number) => void
): Promise<any> => {
  const formData = new FormData();
  formData.append('file', file);

  const config = {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: onProgress
      ? (progressEvent: any) => {
          const percentCompleted = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total
          );
          onProgress(percentCompleted);
        }
      : undefined,
  };

  const response = await api.post(endpoint, formData, config);
  return handleApiResponse(response);
};

// Request cancellation
export const createCancelToken = () => {
  const source = axios.CancelToken.source();
  return {
    token: source.token,
    cancel: source.cancel,
  };
};

// Rate limiting helper
const rateLimitMap = new Map<string, number>();
const RATE_LIMIT_WINDOW = 60000; // 1 minute
const MAX_REQUESTS_PER_WINDOW = 100;

export const checkRateLimit = (endpoint: string): boolean => {
  const now = Date.now();
  const key = `${endpoint}_${Math.floor(now / RATE_LIMIT_WINDOW)}`;
  const count = rateLimitMap.get(key) || 0;
  
  if (count >= MAX_REQUESTS_PER_WINDOW) {
    toast.error('Too many requests. Please wait a moment.');
    return false;
  }
  
  rateLimitMap.set(key, count + 1);
  
  // Cleanup old entries
  for (const [mapKey] of rateLimitMap) {
    const timestamp = parseInt(mapKey.split('_').pop() || '0') * RATE_LIMIT_WINDOW;
    if (now - timestamp > RATE_LIMIT_WINDOW * 2) {
      rateLimitMap.delete(mapKey);
    }
  }
  
  return true;
};

// Network status detection
export const getNetworkStatus = (): boolean => {
  return navigator.onLine;
};

// Retry mechanism
export const retryRequest = async <T>(
  requestFn: () => Promise<T>,
  maxRetries: number = 3,
  delay: number = 1000
): Promise<T> => {
  let lastError: any;
  
  for (let i = 0; i <= maxRetries; i++) {
    try {
      return await requestFn();
    } catch (error) {
      lastError = error;
      
      // Don't retry on certain errors
      if (error.response?.status === 400 || error.response?.status === 401) {
        throw error;
      }
      
      // Wait before retrying
      if (i < maxRetries) {
        await new Promise(resolve => setTimeout(resolve, delay * (i + 1)));
      }
    }
  }
  
  throw lastError;
};

// Export the configured axios instance
export default api;