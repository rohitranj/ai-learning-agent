"""
Validation utilities and schemas using Pydantic.
Provides comprehensive input validation and sanitization.
"""
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr, validator
import re
import html


# User-related schemas
class UserCreate(BaseModel):
    """Schema for creating a new user (admin only)."""
    email: EmailStr = Field(..., description="User's email address")
    username: str = Field(..., min_length=3, max_length=50, description="Display name")
    first_name: Optional[str] = Field(None, max_length=100, description="First name")
    last_name: Optional[str] = Field(None, max_length=100, description="Last name")
    password: str = Field(..., min_length=6, description="User's password")
    role: str = Field(default="user", description="User role (user/admin)")
    
    @validator('username')
    def validate_username(cls, v):
        if not re.match(r'^[a-zA-Z0-9_\-\s]+$', v):
            raise ValueError('Username can only contain letters, numbers, spaces, hyphens, and underscores')
        return v.strip()
    
    @validator('role')
    def validate_role(cls, v):
        if v.lower() not in ['user', 'admin']:
            raise ValueError('Role must be either "user" or "admin"')
        return v.lower()
    
    @validator('first_name', 'last_name')
    def validate_name(cls, v):
        if v:
            v = v.strip()
            if not re.match(r'^[a-zA-Z\s\-\']+$', v):
                raise ValueError('Names can only contain letters, spaces, hyphens, and apostrophes')
        return v


class UserLogin(BaseModel):
    """Schema for user login."""
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=8, description="User's password")


class UserUpdate(BaseModel):
    """Schema for updating user profile."""
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    learning_preferences: Optional[Dict[str, Any]] = Field(None)
    ai_settings: Optional[Dict[str, Any]] = Field(None)
    
    @validator('username')
    def validate_username(cls, v):
        if v:
            if not re.match(r'^[a-zA-Z0-9_\-\s]+$', v):
                raise ValueError('Username can only contain letters, numbers, spaces, hyphens, and underscores')
            return v.strip()
        return v


class PasswordChange(BaseModel):
    """Schema for password change."""
    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=8, description="New password")
    confirm_password: str = Field(..., description="Password confirmation")
    
    @validator('confirm_password')
    def passwords_match(cls, v, values):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v
    
    @validator('new_password')
    def validate_password_strength(cls, v):
        """Validate password meets strength requirements."""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one number')
        if not re.search(r'[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]', v):
            raise ValueError('Password must contain at least one special character')
        return v


# Note-related schemas
class NoteCreate(BaseModel):
    """Schema for creating a new note."""
    title: str = Field(..., min_length=2, max_length=200, description="Note title")
    content: str = Field(..., min_length=10, max_length=50000, description="Note content")
    category: Optional[str] = Field(None, max_length=100, description="Note category")
    tags: Optional[List[str]] = Field(default=[], max_items=10, description="Note tags")
    
    @validator('title')
    def validate_title(cls, v):
        # Sanitize HTML and trim whitespace
        v = html.escape(v.strip())
        if not v:
            raise ValueError('Title cannot be empty')
        return v
    
    @validator('content')
    def validate_content(cls, v):
        # Basic content validation (allowing HTML for rich text)
        v = v.strip()
        if not v:
            raise ValueError('Content cannot be empty')
        if len(v) < 10:
            raise ValueError('Content must be at least 10 characters long')
        return v
    
    @validator('category')
    def validate_category(cls, v):
        if v:
            v = v.strip()
            if not re.match(r'^[a-zA-Z0-9\s\-_]+$', v):
                raise ValueError('Category can only contain letters, numbers, spaces, hyphens, and underscores')
        return v
    
    @validator('tags')
    def validate_tags(cls, v):
        if v:
            validated_tags = []
            for tag in v:
                tag = tag.strip().lower()
                if not tag:
                    continue
                if len(tag) > 20:
                    raise ValueError('Tags must be 20 characters or less')
                if not re.match(r'^[a-zA-Z0-9\s\-_]+$', tag):
                    raise ValueError('Tags can only contain letters, numbers, spaces, hyphens, and underscores')
                if tag not in validated_tags:  # Remove duplicates
                    validated_tags.append(tag)
            return validated_tags[:10]  # Limit to 10 tags
        return []


class NoteUpdate(BaseModel):
    """Schema for updating a note."""
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    content: Optional[str] = Field(None, min_length=10, max_length=50000)
    category: Optional[str] = Field(None, max_length=100)
    tags: Optional[List[str]] = Field(None, max_items=10)
    is_favorite: Optional[bool] = Field(None)
    
    @validator('title')
    def validate_title(cls, v):
        if v is not None:
            v = html.escape(v.strip())
            if not v:
                raise ValueError('Title cannot be empty')
        return v
    
    @validator('content')
    def validate_content(cls, v):
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError('Content cannot be empty')
            if len(v) < 10:
                raise ValueError('Content must be at least 10 characters long')
        return v
    
    @validator('category')
    def validate_category(cls, v):
        if v:
            v = v.strip()
            if not re.match(r'^[a-zA-Z0-9\s\-_]+$', v):
                raise ValueError('Category can only contain letters, numbers, spaces, hyphens, and underscores')
        return v
    
    @validator('tags')
    def validate_tags(cls, v):
        if v is not None:
            validated_tags = []
            for tag in v:
                tag = tag.strip().lower()
                if not tag:
                    continue
                if len(tag) > 20:
                    raise ValueError('Tags must be 20 characters or less')
                if not re.match(r'^[a-zA-Z0-9\s\-_]+$', tag):
                    raise ValueError('Tags can only contain letters, numbers, spaces, hyphens, and underscores')
                if tag not in validated_tags:
                    validated_tags.append(tag)
            return validated_tags[:10]
        return None


# AI-related schemas
class ChatRequest(BaseModel):
    """Schema for AI chat requests."""
    message: str = Field(..., min_length=1, max_length=10000, description="User message")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    session_id: Optional[str] = Field(None, max_length=100, description="Chat session ID")
    
    @validator('message')
    def validate_message(cls, v):
        v = v.strip()
        if not v:
            raise ValueError('Message cannot be empty')
        # Basic profanity/harmful content filtering
        harmful_patterns = [
            r'\b(hack|crack|exploit|vulnerability)\b',
            r'\b(password|credit.?card|ssn|social.?security)\b'
        ]
        for pattern in harmful_patterns:
            if re.search(pattern, v, re.IGNORECASE):
                raise ValueError('Message contains potentially harmful content')
        return v


class SummarizeRequest(BaseModel):
    """Schema for note summarization requests."""
    note_id: int = Field(..., description="ID of note to summarize")
    summary_type: str = Field(default="brief", description="Type of summary")
    
    @validator('summary_type')
    def validate_summary_type(cls, v):
        if v not in ['brief', 'detailed', 'key_points']:
            raise ValueError('Summary type must be brief, detailed, or key_points')
        return v


class TagSuggestionRequest(BaseModel):
    """Schema for tag suggestion requests."""
    note_id: int = Field(..., description="ID of note for tag suggestions")
    max_tags: int = Field(default=5, ge=1, le=10, description="Maximum number of tags")


class ExplainTextRequest(BaseModel):
    """Schema for text explanation requests."""
    text: str = Field(..., min_length=1, max_length=1000, description="Text to explain")
    context: Optional[str] = Field(None, max_length=2000, description="Additional context")
    
    @validator('text')
    def validate_text(cls, v):
        v = v.strip()
        if not v:
            raise ValueError('Text to explain cannot be empty')
        return v


# Search schemas
class SearchRequest(BaseModel):
    """Schema for search requests."""
    query: str = Field(..., min_length=1, max_length=500, description="Search query")
    category: Optional[str] = Field(None, max_length=100, description="Category filter")
    tags: Optional[List[str]] = Field(None, max_items=5, description="Tag filters")
    page: int = Field(default=1, ge=1, description="Page number")
    limit: int = Field(default=20, ge=1, le=100, description="Items per page")
    
    @validator('query')
    def validate_query(cls, v):
        v = v.strip()
        if not v:
            raise ValueError('Search query cannot be empty')
        return v


# Response schemas
class TokenResponse(BaseModel):
    """Schema for authentication token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    """Schema for user response data."""
    id: int
    email: str
    username: str
    first_name: Optional[str]
    last_name: Optional[str]
    full_name: str
    role: str
    status: str
    learning_preferences: Dict[str, Any]
    ai_settings: Dict[str, Any]
    is_admin: bool
    is_active: bool
    created_at: str
    last_login: Optional[str]


class NoteResponse(BaseModel):
    """Schema for note response data."""
    id: int
    title: str
    content: Optional[str]
    content_preview: str
    category: Optional[str]
    tags: List[str]
    word_count: int
    reading_time: int
    is_archived: bool
    is_favorite: bool
    created_at: str
    updated_at: str


class ChatResponse(BaseModel):
    """Schema for AI chat response."""
    response: str
    metadata: Dict[str, Any]
    session_id: Optional[str]
    suggested_actions: Optional[List[str]]


class ErrorResponse(BaseModel):
    """Schema for error responses."""
    detail: str
    error_code: Optional[str]
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


# Utility functions
def sanitize_html(content: str) -> str:
    """Sanitize HTML content while preserving basic formatting."""
    # Allow basic HTML tags for rich text
    allowed_tags = ['p', 'br', 'strong', 'b', 'em', 'i', 'u', 'ol', 'ul', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'code', 'pre']
    # Basic implementation - in production, use a proper HTML sanitizer like bleach
    return html.escape(content)


def validate_pagination(page: int, limit: int) -> tuple:
    """Validate and normalize pagination parameters."""
    page = max(1, page)
    limit = max(1, min(100, limit))  # Cap at 100 items per page
    offset = (page - 1) * limit
    return page, limit, offset