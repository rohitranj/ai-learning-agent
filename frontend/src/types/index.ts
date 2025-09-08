/**
 * Core TypeScript type definitions for the AI Learning Notes application
 */

// User types
export type UserRole = 'admin' | 'user';
export type UserStatus = 'active' | 'inactive' | 'suspended' | 'pending';

export interface User {
  id: number;
  email: string;
  username: string;
  first_name?: string;
  last_name?: string;
  full_name: string;
  role: UserRole;
  status: UserStatus;
  learning_preferences: {
    daily_goal_minutes?: number;
    reminder_time?: string;
    difficulty_level?: 'beginner' | 'intermediate' | 'advanced';
    ai_assistance_level?: 'minimal' | 'balanced' | 'comprehensive';
  };
  ai_settings: {
    ai_enabled?: boolean;
    model_preference?: string;
    response_style?: 'concise' | 'detailed' | 'educational';
    auto_suggestions?: boolean;
    context_aware?: boolean;
    smart_tags?: boolean;
  };
  is_admin: boolean;
  is_active: boolean;
  created_at: string;
  updated_at?: string;
  last_login?: string;
}

// Authentication types
export interface LoginCredentials {
  email: string;
  password: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface PasswordChangeData {
  current_password: string;
  new_password: string;
  confirm_password: string;
}

// Note types
export interface Note {
  id: number;
  title: string;
  content: string;
  content_preview: string;
  category?: string;
  tags: string[];
  word_count: number;
  reading_time: number;
  metadata?: {
    word_count?: number;
    reading_time_minutes?: number;
    difficulty_score?: number;
    last_reviewed?: string;
    version?: number;
  };
  ai_generated_content?: {
    summary?: string;
    key_concepts?: string[];
    suggested_tags?: string[];
    related_topics?: string[];
    difficulty_analysis?: string;
  };
  is_archived: boolean;
  is_favorite: boolean;
  created_at: string;
  updated_at: string;
}

export interface NoteCreate {
  title: string;
  content: string;
  category?: string;
  tags?: string[];
}

export interface NoteUpdate {
  title?: string;
  content?: string;
  category?: string;
  tags?: string[];
  is_favorite?: boolean;
}

// Chat types
export interface ChatMessage {
  id: number;
  user_id: number;
  user_message: string;
  ai_response: string;
  context?: {
    note_id?: number;
    selected_text?: string;
    conversation_type?: string;
    tokens_used?: number;
    model_used?: string;
    response_time_ms?: number;
  };
  session_id?: string;
  conversation_type: string;
  related_note_id?: number;
  total_tokens: number;
  is_archived: boolean;
  is_favorite: boolean;
  created_at: string;
}

export interface ChatRequest {
  message: string;
  context?: {
    note_id?: number;
    selected_text?: string;
    conversation_type?: string;
    include_related_notes?: boolean;
  };
  session_id?: string;
}

export interface ChatResponse {
  response: string;
  metadata: {
    model: string;
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
    temperature: number;
    processing_time: number;
    content_filtered: boolean;
    context_notes_count: number;
  };
  session_id?: string;
  suggested_actions?: string[];
  context_notes_count: number;
}

// Search types
export interface SearchRequest {
  query: string;
  category?: string;
  tags?: string[];
  page?: number;
  limit?: number;
  include_archived?: boolean;
}

export interface SearchResult {
  note: Note;
  relevance_score: number;
  highlighted_content: string;
}

export interface SearchResponse {
  results: SearchResult[];
  query: string;
  pagination: PaginationInfo;
  filters: {
    category?: string;
    tags?: string[];
    include_archived: boolean;
  };
}

// Pagination types
export interface PaginationInfo {
  current_page: number;
  total_pages: number;
  total_items: number;
  items_per_page: number;
  has_next: boolean;
  has_prev: boolean;
}

// API Response types
export interface ApiResponse<T = any> {
  data?: T;
  message?: string;
  error?: string;
  errors?: Record<string, string[]>;
}

export interface ApiError {
  detail: string;
  error_code?: string;
  timestamp: string;
  path?: string;
}

// Form validation types
export interface ValidationError {
  field: string;
  message: string;
}

export interface FormState {
  isSubmitting: boolean;
  isValid: boolean;
  errors: Record<string, string>;
  touched: Record<string, boolean>;
}

// AI service types
export interface AiSummaryRequest {
  note_id: number;
  summary_type: 'brief' | 'detailed' | 'key_points';
}

export interface AiTagSuggestionRequest {
  note_id: number;
  max_tags?: number;
}

export interface AiExplanationRequest {
  text: string;
  context?: string;
}

export interface AiContentImprovementRequest {
  content: string;
  improvement_type: 'clarity' | 'grammar' | 'structure';
}

// Dashboard types
export interface DashboardStats {
  total_notes: number;
  recent_notes: number;
  favorite_notes: number;
  categories: Record<string, number>;
}

export interface UserStats {
  total_users: number;
  by_status: Record<UserStatus, number>;
  by_role: Record<UserRole, number>;
  recent_users: number;
}

// Loading and UI state types
export interface LoadingState {
  isLoading: boolean;
  error?: string;
  data?: any;
}

export interface UiState {
  sidebar: {
    isOpen: boolean;
    collapsed: boolean;
  };
  theme: 'light' | 'dark' | 'system';
  notifications: Notification[];
}

export interface Notification {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message?: string;
  duration?: number;
  action?: {
    label: string;
    handler: () => void;
  };
}

// Component prop types
export interface BaseComponentProps {
  className?: string;
  children?: React.ReactNode;
}

export interface ButtonProps extends BaseComponentProps {
  variant?: 'primary' | 'secondary' | 'danger' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  disabled?: boolean;
  loading?: boolean;
  type?: 'button' | 'submit' | 'reset';
  onClick?: () => void;
}

export interface InputProps extends BaseComponentProps {
  type?: 'text' | 'email' | 'password' | 'search' | 'number';
  placeholder?: string;
  value?: string;
  defaultValue?: string;
  disabled?: boolean;
  required?: boolean;
  error?: string;
  label?: string;
  help?: string;
  onChange?: (value: string) => void;
  onBlur?: () => void;
  onFocus?: () => void;
}

export interface ModalProps extends BaseComponentProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  closeOnOverlayClick?: boolean;
}

// Route types
export interface RouteConfig {
  path: string;
  component: React.ComponentType;
  title: string;
  requiresAuth: boolean;
  requiresAdmin?: boolean;
  exact?: boolean;
}

// Theme types
export interface ThemeColors {
  primary: Record<string, string>;
  secondary: Record<string, string>;
  success: Record<string, string>;
  warning: Record<string, string>;
  danger: Record<string, string>;
}

// Feature flag types
export interface FeatureFlags {
  ai_assistance: boolean;
  admin_user_creation: boolean;
  notes_management: boolean;
  search: boolean;
  comprehensive_validation: boolean;
}

// Environment types
export interface AppConfig {
  API_BASE_URL: string;
  ENABLE_DEBUG: boolean;
  VERSION: string;
  ENVIRONMENT: 'development' | 'staging' | 'production';
}