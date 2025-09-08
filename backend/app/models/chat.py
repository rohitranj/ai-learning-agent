"""
Chat model for AI learning assistant conversations.
Stores user interactions with AI for context and history.
"""
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON, Index
from sqlalchemy.orm import relationship

from app.database import Base


class ChatMessage(Base):
    """
    Chat message model for AI learning assistant conversations.
    """
    __tablename__ = "chat_messages"
    
    # Primary fields
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Message content
    user_message = Column(Text, nullable=False)
    ai_response = Column(Text, nullable=False)
    
    # Context and metadata
    context = Column(JSON, default=lambda: {
        "note_id": None,
        "selected_text": None,
        "conversation_type": "general",  # general, note_specific, explanation, summary
        "tokens_used": 0,
        "model_used": "gpt-4o-mini",
        "response_time_ms": 0
    })
    
    # AI processing metadata
    ai_metadata = Column(JSON, default=lambda: {
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "model": "gpt-4o-mini",
        "temperature": 0.7,
        "processing_time": 0,
        "content_filtered": False
    })
    
    # Session information
    session_id = Column(String(100), index=True)  # To group related messages
    
    # Status flags
    is_archived = Column(Boolean, default=False, nullable=False)
    is_favorite = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="chat_history")
    
    # Database indexes for performance
    __table_args__ = (
        Index('idx_chat_user_session', 'user_id', 'session_id'),
        Index('idx_chat_user_created', 'user_id', 'created_at'),
    )
    
    def __repr__(self):
        return f"<ChatMessage(id={self.id}, user_id={self.user_id}, session='{self.session_id}')>"
    
    @property
    def conversation_type(self) -> str:
        """Get the type of conversation this message belongs to."""
        return self.context.get("conversation_type", "general") if self.context else "general"
    
    @property
    def related_note_id(self) -> Optional[int]:
        """Get the ID of the related note if this is a note-specific conversation."""
        return self.context.get("note_id") if self.context else None
    
    @property
    def total_tokens(self) -> int:
        """Get total tokens used for this message."""
        if self.ai_metadata:
            return self.ai_metadata.get("total_tokens", 0)
        return self.context.get("tokens_used", 0) if self.context else 0
    
    def to_dict(self, include_metadata: bool = False) -> dict:
        """
        Convert chat message to dictionary representation.
        
        Args:
            include_metadata: Whether to include AI processing metadata
            
        Returns:
            dict: Chat message data
        """
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "user_message": self.user_message,
            "ai_response": self.ai_response,
            "context": self.context or {},
            "session_id": self.session_id,
            "conversation_type": self.conversation_type,
            "related_note_id": self.related_note_id,
            "total_tokens": self.total_tokens,
            "is_archived": self.is_archived,
            "is_favorite": self.is_favorite,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
        
        if include_metadata:
            data["ai_metadata"] = self.ai_metadata or {}
            
        return data


class ChatSession(Base):
    """
    Chat session model to group related messages.
    """
    __tablename__ = "chat_sessions"
    
    # Primary fields
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Session metadata
    title = Column(String(200))  # Auto-generated or user-provided
    description = Column(String(500))
    
    # Session context
    context = Column(JSON, default=lambda: {
        "topic": None,
        "note_ids": [],  # Related notes
        "session_type": "general",
        "total_messages": 0,
        "total_tokens": 0
    })
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_archived = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_activity = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<ChatSession(id={self.id}, session_id='{self.session_id}', user_id={self.user_id})>"
    
    @property
    def message_count(self) -> int:
        """Get number of messages in this session."""
        return self.context.get("total_messages", 0) if self.context else 0
    
    @property
    def total_tokens_used(self) -> int:
        """Get total tokens used in this session."""
        return self.context.get("total_tokens", 0) if self.context else 0
    
    def increment_message_count(self, tokens_used: int = 0):
        """Increment message count and token usage."""
        if not self.context:
            self.context = {}
        
        self.context["total_messages"] = self.context.get("total_messages", 0) + 1
        self.context["total_tokens"] = self.context.get("total_tokens", 0) + tokens_used
        self.last_activity = datetime.utcnow()
    
    def to_dict(self) -> dict:
        """Convert chat session to dictionary representation."""
        return {
            "id": self.id,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "title": self.title,
            "description": self.description,
            "context": self.context or {},
            "message_count": self.message_count,
            "total_tokens_used": self.total_tokens_used,
            "is_active": self.is_active,
            "is_archived": self.is_archived,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_activity": self.last_activity.isoformat() if self.last_activity else None
        }