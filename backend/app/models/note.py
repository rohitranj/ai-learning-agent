"""
Note model for storing user learning notes with AI-enhanced features.
Supports rich text content, categorization, tagging, and AI-generated insights.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON, Index
from sqlalchemy.orm import relationship

from app.database import Base


class Note(Base):
    """
    Note model with rich content support and AI integration.
    """
    __tablename__ = "notes"
    
    # Primary fields
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    content = Column(Text, nullable=False)
    
    # Organization
    category = Column(String(100), index=True)
    tags = Column(JSON, default=list)  # Array of tag strings
    
    # Ownership
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Content metadata
    note_metadata = Column(JSON, default=lambda: {
        "word_count": 0,
        "reading_time_minutes": 0,
        "difficulty_score": 0,
        "last_reviewed": None,
        "version": 1
    })
    
    # AI-generated content
    ai_generated_content = Column(JSON, default=lambda: {
        "summary": None,
        "key_concepts": [],
        "suggested_tags": [],
        "related_topics": [],
        "difficulty_analysis": None
    })
    
    # Status flags
    is_archived = Column(Boolean, default=False, nullable=False, index=True)
    is_favorite = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    owner = relationship("User", back_populates="notes")
    
    # Database indexes for performance
    __table_args__ = (
        Index('idx_notes_owner_category', 'owner_id', 'category'),
        Index('idx_notes_owner_created', 'owner_id', 'created_at'),
        Index('idx_notes_owner_updated', 'owner_id', 'updated_at'),
    )
    
    def __repr__(self):
        return f"<Note(id={self.id}, title='{self.title[:50]}...', owner_id={self.owner_id})>"
    
    @property
    def word_count(self) -> int:
        """Get word count from metadata or calculate it."""
        if self.note_metadata and "word_count" in self.note_metadata:
            return self.note_metadata["word_count"]
        return len(self.content.split()) if self.content else 0
    
    @property
    def reading_time(self) -> int:
        """Get estimated reading time in minutes."""
        # Average reading speed: 200 words per minute
        return max(1, self.word_count // 200)
    
    @property
    def content_preview(self) -> str:
        """Get a preview of the note content."""
        if not self.content:
            return ""
        # Strip HTML/markdown and get first 150 characters
        import re
        clean_content = re.sub(r'<[^>]+>|[#*_`]', '', self.content)
        return clean_content[:150] + "..." if len(clean_content) > 150 else clean_content
    
    def update_metadata(self):
        """Update note metadata based on current content."""
        word_count = len(self.content.split()) if self.content else 0
        reading_time = max(1, word_count // 200)
        
        if not self.note_metadata:
            self.note_metadata = {}
            
        self.note_metadata.update({
            "word_count": word_count,
            "reading_time_minutes": reading_time,
            "version": self.note_metadata.get("version", 0) + 1
        })
    
    def add_tag(self, tag: str):
        """Add a tag to the note."""
        if not self.tags:
            self.tags = []
        tag = tag.strip().lower()
        if tag and tag not in self.tags:
            self.tags.append(tag)
    
    def remove_tag(self, tag: str):
        """Remove a tag from the note."""
        if not self.tags:
            return
        tag = tag.strip().lower()
        if tag in self.tags:
            self.tags.remove(tag)
    
    def has_tag(self, tag: str) -> bool:
        """Check if note has a specific tag."""
        if not self.tags:
            return False
        return tag.strip().lower() in self.tags
    
    def to_dict(self, include_content: bool = True) -> dict:
        """
        Convert note to dictionary representation.
        
        Args:
            include_content: Whether to include full content
            
        Returns:
            dict: Note data
        """
        data = {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "tags": self.tags or [],
            "owner_id": self.owner_id,
            "metadata": self.note_metadata or {},
            "ai_generated_content": self.ai_generated_content or {},
            "is_archived": self.is_archived,
            "is_favorite": self.is_favorite,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "word_count": self.word_count,
            "reading_time": self.reading_time,
            "content_preview": self.content_preview
        }
        
        if include_content:
            data["content"] = self.content
            
        return data


class Category(Base):
    """
    Category model for organizing notes.
    """
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(String(500))
    color = Column(String(7), default="#3B82F6")  # Hex color code
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<Category(id={self.id}, name='{self.name}')>"
    
    def to_dict(self) -> dict:
        """Convert category to dictionary representation."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "color": self.color,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }