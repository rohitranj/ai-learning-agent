/**
 * Authentication service - handles login, logout, and user management
 */
import { apiCrud, tokenManager } from './api';
import type {
  User,
  LoginCredentials,
  AuthTokens,
  PasswordChangeData,
  ApiResponse,
} from '@/types';

export const authService = {
  /**
   * Login user with email and password
   */
  login: async (credentials: LoginCredentials): Promise<{
    tokens: AuthTokens;
    user: User;
  }> => {
    try {
      const response = await apiCrud.post<AuthTokens>('/auth/login', credentials);
      
      // Store tokens
      tokenManager.setTokens(response);
      
      // Get user info
      const user = await authService.getCurrentUser();
      
      return { tokens: response, user };
    } catch (error) {
      // Clear any existing tokens on login failure
      tokenManager.clearTokens();
      throw error;
    }
  },

  /**
   * Logout user and clear tokens
   */
  logout: async (): Promise<void> => {
    try {
      await apiCrud.post('/auth/logout');
    } catch (error) {
      // Even if logout fails on server, clear local tokens
      console.warn('Logout API call failed:', error);
    } finally {
      tokenManager.clearTokens();
    }
  },

  /**
   * Refresh access token
   */
  refreshToken: async (): Promise<AuthTokens> => {
    const refreshToken = tokenManager.getRefreshToken();
    if (!refreshToken) {
      throw new Error('No refresh token available');
    }

    const response = await apiCrud.post<AuthTokens>('/auth/refresh', {
      refresh_token: refreshToken,
    });

    tokenManager.setTokens(response);
    return response;
  },

  /**
   * Get current user information
   */
  getCurrentUser: async (): Promise<User> => {
    const response = await apiCrud.get<{ user: User }>('/auth/me');
    return response.user;
  },

  /**
   * Change user password
   */
  changePassword: async (passwordData: PasswordChangeData): Promise<void> => {
    await apiCrud.post('/auth/change-password', passwordData);
  },

  /**
   * Request password reset
   */
  forgotPassword: async (email: string): Promise<void> => {
    await apiCrud.post('/auth/forgot-password', { email });
  },

  /**
   * Validate current token
   */
  validateToken: async (): Promise<{
    valid: boolean;
    user?: User;
    expires_in?: number;
  }> => {
    const token = tokenManager.getToken();
    if (!token) {
      return { valid: false };
    }

    // Check if token is expired locally first
    if (tokenManager.isTokenExpired(token)) {
      return { valid: false };
    }

    try {
      const response = await apiCrud.get<{
        valid: boolean;
        user: User;
        expires_in: number;
      }>('/auth/validate-token');
      
      return response;
    } catch (error) {
      return { valid: false };
    }
  },

  /**
   * Check if user is authenticated
   */
  isAuthenticated: (): boolean => {
    const token = tokenManager.getToken();
    return token !== null && !tokenManager.isTokenExpired(token);
  },

  /**
   * Check if current user is admin
   */
  isAdmin: async (): Promise<boolean> => {
    try {
      const user = await authService.getCurrentUser();
      return user.is_admin;
    } catch {
      return false;
    }
  },

  /**
   * Get user role
   */
  getUserRole: async (): Promise<string | null> => {
    try {
      const user = await authService.getCurrentUser();
      return user.role;
    } catch {
      return null;
    }
  },
};

// Password validation utilities
export const passwordValidation = {
  /**
   * Check password strength
   */
  checkStrength: (password: string): {
    score: number;
    strength: 'very_weak' | 'weak' | 'medium' | 'strong' | 'very_strong';
    feedback: string[];
  } => {
    const feedback: string[] = [];
    let score = 0;

    // Length check
    if (password.length >= 8) {
      score += 1;
    } else {
      feedback.push('Password must be at least 8 characters long');
    }

    // Uppercase check
    if (/[A-Z]/.test(password)) {
      score += 1;
    } else {
      feedback.push('Password must contain at least one uppercase letter');
    }

    // Lowercase check
    if (/[a-z]/.test(password)) {
      score += 1;
    } else {
      feedback.push('Password must contain at least one lowercase letter');
    }

    // Number check
    if (/\d/.test(password)) {
      score += 1;
    } else {
      feedback.push('Password must contain at least one number');
    }

    // Special character check
    if (/[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]/.test(password)) {
      score += 1;
    } else {
      feedback.push('Password must contain at least one special character');
    }

    // Additional length bonus
    if (password.length >= 12) {
      score += 0.5;
    }

    // Determine strength
    let strength: 'very_weak' | 'weak' | 'medium' | 'strong' | 'very_strong';
    if (score >= 4.5) {
      strength = 'very_strong';
    } else if (score >= 4) {
      strength = 'strong';
    } else if (score >= 3) {
      strength = 'medium';
    } else if (score >= 2) {
      strength = 'weak';
    } else {
      strength = 'very_weak';
    }

    return {
      score: Math.min(score, 5),
      strength,
      feedback,
    };
  },

  /**
   * Validate password matches
   */
  validateMatch: (password: string, confirmPassword: string): boolean => {
    return password === confirmPassword;
  },
};

// Form validation schemas
export const authValidationRules = {
  email: {
    required: 'Email is required',
    pattern: {
      value: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
      message: 'Please enter a valid email address',
    },
  },

  password: {
    required: 'Password is required',
    minLength: {
      value: 8,
      message: 'Password must be at least 8 characters long',
    },
    validate: (value: string) => {
      const { strength, feedback } = passwordValidation.checkStrength(value);
      if (strength === 'very_weak' || strength === 'weak') {
        return feedback.join('. ');
      }
      return true;
    },
  },

  confirmPassword: (password: string) => ({
    required: 'Please confirm your password',
    validate: (value: string) => {
      if (!passwordValidation.validateMatch(password, value)) {
        return 'Passwords do not match';
      }
      return true;
    },
  }),

  username: {
    required: 'Username is required',
    minLength: {
      value: 3,
      message: 'Username must be at least 3 characters long',
    },
    maxLength: {
      value: 50,
      message: 'Username must not exceed 50 characters',
    },
    pattern: {
      value: /^[a-zA-Z0-9_\-\s]+$/,
      message: 'Username can only contain letters, numbers, spaces, hyphens, and underscores',
    },
  },

  name: {
    required: 'Name is required',
    minLength: {
      value: 2,
      message: 'Name must be at least 2 characters long',
    },
    maxLength: {
      value: 100,
      message: 'Name must not exceed 100 characters',
    },
    pattern: {
      value: /^[a-zA-Z\s\-']+$/,
      message: 'Name can only contain letters, spaces, hyphens, and apostrophes',
    },
  },
};

// Authentication context helpers
export const authHelpers = {
  /**
   * Format user display name
   */
  getDisplayName: (user: User): string => {
    if (user.first_name || user.last_name) {
      return `${user.first_name || ''} ${user.last_name || ''}`.trim();
    }
    return user.username;
  },

  /**
   * Get user initials
   */
  getUserInitials: (user: User): string => {
    const displayName = authHelpers.getDisplayName(user);
    const names = displayName.split(' ');
    
    if (names.length >= 2) {
      return `${names[0][0]}${names[1][0]}`.toUpperCase();
    }
    
    return displayName.substring(0, 2).toUpperCase();
  },

  /**
   * Check if user account is active
   */
  isUserActive: (user: User): boolean => {
    return user.status === 'active' && user.is_active;
  },

  /**
   * Get user status color
   */
  getStatusColor: (status: string): string => {
    switch (status) {
      case 'active':
        return 'text-success-600 bg-success-100';
      case 'pending':
        return 'text-warning-600 bg-warning-100';
      case 'suspended':
        return 'text-danger-600 bg-danger-100';
      case 'inactive':
        return 'text-secondary-600 bg-secondary-100';
      default:
        return 'text-secondary-600 bg-secondary-100';
    }
  },

  /**
   * Format last login time
   */
  formatLastLogin: (lastLogin?: string): string => {
    if (!lastLogin) return 'Never';
    
    const date = new Date(lastLogin);
    const now = new Date();
    const diffInMs = now.getTime() - date.getTime();
    const diffInHours = Math.floor(diffInMs / (1000 * 60 * 60));
    const diffInDays = Math.floor(diffInHours / 24);
    
    if (diffInHours < 1) return 'Just now';
    if (diffInHours < 24) return `${diffInHours} hour${diffInHours !== 1 ? 's' : ''} ago`;
    if (diffInDays < 7) return `${diffInDays} day${diffInDays !== 1 ? 's' : ''} ago`;
    
    return date.toLocaleDateString();
  },
};