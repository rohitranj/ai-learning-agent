"""
AI-powered learning assistant API endpoints.
Handles chat interactions, content analysis, and AI-enhanced note features.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import uuid
import structlog

from app.database import get_db
from app.models.user import User
from app.models.note import Note
from app.models.chat import ChatMessage, ChatSession
from app.auth.dependencies import get_current_user
from app.services.ai_service import ai_service
from app.utils.validation import (
    ChatRequest,
    SummarizeRequest,
    TagSuggestionRequest,
    ExplainTextRequest,
    ChatResponse
)

# Initialize router and logger
router = APIRouter(prefix="/ai", tags=["AI Learning Assistant"])
logger = structlog.get_logger()


@router.post("/chat", response_model=Dict[str, Any])
async def chat_with_ai(
    chat_request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Chat with AI learning assistant.
    Provides context-aware responses based on user's notes and learning history.
    """
    try:
        # Check if AI is enabled for user
        if not current_user.ai_settings.get("ai_enabled", True):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="AI assistance is disabled in your settings"
            )
        
        # Get user's recent notes for context (limit to 10 most recent)
        user_notes = db.query(Note).filter(
            Note.owner_id == current_user.id,
            Note.is_archived == False
        ).order_by(Note.updated_at.desc()).limit(10).all()
        
        # Generate or get session ID
        session_id = chat_request.session_id or str(uuid.uuid4())
        
        # Get or create chat session
        chat_session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id,
            ChatSession.user_id == current_user.id
        ).first()
        
        if not chat_session:
            chat_session = ChatSession(
                session_id=session_id,
                user_id=current_user.id,
                title=chat_request.message[:50] + "..." if len(chat_request.message) > 50 else chat_request.message,
                context=chat_request.context or {}
            )
            db.add(chat_session)
        
        # Generate AI response
        ai_response, metadata = await ai_service.chat_with_ai(
            user_message=chat_request.message,
            user=current_user,
            context=chat_request.context,
            user_notes=user_notes
        )
        
        # Save chat message
        chat_message = ChatMessage(
            user_id=current_user.id,
            user_message=chat_request.message,
            ai_response=ai_response,
            context=chat_request.context or {},
            ai_metadata=metadata,
            session_id=session_id
        )
        
        db.add(chat_message)
        
        # Update session
        chat_session.increment_message_count(metadata.get("total_tokens", 0))
        
        db.commit()
        
        # Generate suggested actions based on context
        suggested_actions = _generate_suggested_actions(chat_request.context, user_notes)
        
        logger.info("AI chat response generated",
                   user_id=current_user.id,
                   session_id=session_id,
                   tokens_used=metadata.get("total_tokens", 0))
        
        return {
            "response": ai_response,
            "metadata": metadata,
            "session_id": session_id,
            "suggested_actions": suggested_actions,
            "context_notes_count": len(user_notes)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("AI chat failed",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI chat service temporarily unavailable"
        )


@router.post("/summarize", response_model=Dict[str, Any])
async def summarize_note(
    summarize_request: SummarizeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Generate AI summary of a note.
    """
    try:
        # Get note with ownership check
        note = db.query(Note).filter(
            Note.id == summarize_request.note_id,
            Note.owner_id == current_user.id
        ).first()
        
        if not note:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Note not found"
            )
        
        # Generate summary
        summary, key_concepts = await ai_service.summarize_note(
            note=note,
            summary_type=summarize_request.summary_type
        )
        
        # Update note's AI-generated content
        if not note.ai_generated_content:
            note.ai_generated_content = {}
        
        note.ai_generated_content.update({
            "summary": summary,
            "key_concepts": key_concepts,
            "last_summarized": datetime.utcnow().isoformat()
        })
        
        db.commit()
        
        logger.info("Note summary generated",
                   user_id=current_user.id,
                   note_id=note.id,
                   summary_type=summarize_request.summary_type)
        
        return {
            "summary": summary,
            "key_concepts": key_concepts,
            "note_id": note.id,
            "summary_type": summarize_request.summary_type
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Note summarization failed",
                    user_id=current_user.id,
                    note_id=summarize_request.note_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Summarization service temporarily unavailable"
        )


@router.post("/suggest-tags", response_model=Dict[str, Any])
async def suggest_tags(
    tag_request: TagSuggestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Generate AI-suggested tags for a note.
    """
    try:
        # Get note with ownership check
        note = db.query(Note).filter(
            Note.id == tag_request.note_id,
            Note.owner_id == current_user.id
        ).first()
        
        if not note:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Note not found"
            )
        
        # Generate tag suggestions
        suggested_tags = await ai_service.suggest_tags(
            note=note,
            max_tags=tag_request.max_tags
        )
        
        # Update note's AI-generated content
        if not note.ai_generated_content:
            note.ai_generated_content = {}
        
        note.ai_generated_content.update({
            "suggested_tags": suggested_tags,
            "tags_generated_at": datetime.utcnow().isoformat()
        })
        
        db.commit()
        
        logger.info("Tags suggested for note",
                   user_id=current_user.id,
                   note_id=note.id,
                   suggested_count=len(suggested_tags))
        
        return {
            "suggested_tags": suggested_tags,
            "note_id": note.id,
            "current_tags": note.tags or []
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Tag suggestion failed",
                    user_id=current_user.id,
                    note_id=tag_request.note_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Tag suggestion service temporarily unavailable"
        )


@router.post("/explain", response_model=Dict[str, Any])
async def explain_text(
    explain_request: ExplainTextRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get AI explanation of selected text or concept.
    """
    try:
        # Generate explanation
        explanation = await ai_service.explain_text(
            text=explain_request.text,
            context=explain_request.context,
            user=current_user
        )
        
        # Save explanation in chat history for reference
        chat_message = ChatMessage(
            user_id=current_user.id,
            user_message=f"Explain: {explain_request.text}",
            ai_response=explanation,
            context={
                "conversation_type": "explanation",
                "selected_text": explain_request.text,
                "additional_context": explain_request.context
            },
            session_id=str(uuid.uuid4())
        )
        
        db.add(chat_message)
        db.commit()
        
        logger.info("Text explanation generated",
                   user_id=current_user.id,
                   text_length=len(explain_request.text))
        
        return {
            "explanation": explanation,
            "original_text": explain_request.text,
            "context": explain_request.context
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Text explanation failed",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Explanation service temporarily unavailable"
        )


@router.post("/improve-content", response_model=Dict[str, Any])
async def improve_content(
    content: str,
    improvement_type: str = "clarity",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get AI suggestions for improving note content.
    """
    try:
        # Validate improvement type
        valid_types = ["clarity", "grammar", "structure"]
        if improvement_type not in valid_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid improvement type. Must be one of: {valid_types}"
            )
        
        # Generate improvement suggestions
        improved_content = await ai_service.improve_content(
            content=content,
            improvement_type=improvement_type
        )
        
        logger.info("Content improvement generated",
                   user_id=current_user.id,
                   improvement_type=improvement_type,
                   content_length=len(content))
        
        return {
            "improved_content": improved_content,
            "original_content": content,
            "improvement_type": improvement_type
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Content improvement failed",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Content improvement service temporarily unavailable"
        )


@router.get("/chat/history")
async def get_chat_history(
    session_id: Optional[str] = None,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get chat history for user or specific session.
    """
    try:
        query = db.query(ChatMessage).filter(ChatMessage.user_id == current_user.id)
        
        if session_id:
            query = query.filter(ChatMessage.session_id == session_id)
        
        messages = query.order_by(ChatMessage.created_at.desc()).limit(limit).all()
        
        logger.info("Chat history retrieved",
                   user_id=current_user.id,
                   session_id=session_id,
                   message_count=len(messages))
        
        return {
            "messages": [msg.to_dict() for msg in messages],
            "session_id": session_id,
            "total_messages": len(messages)
        }
        
    except Exception as e:
        logger.error("Failed to retrieve chat history",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve chat history"
        )


@router.delete("/chat/history")
async def clear_chat_history(
    session_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """
    Clear chat history for user or specific session.
    """
    try:
        query = db.query(ChatMessage).filter(ChatMessage.user_id == current_user.id)
        
        if session_id:
            query = query.filter(ChatMessage.session_id == session_id)
            # Also mark session as archived
            session = db.query(ChatSession).filter(
                ChatSession.session_id == session_id,
                ChatSession.user_id == current_user.id
            ).first()
            if session:
                session.is_archived = True
        
        deleted_count = query.count()
        query.delete()
        
        db.commit()
        
        logger.info("Chat history cleared",
                   user_id=current_user.id,
                   session_id=session_id,
                   deleted_count=deleted_count)
        
        return {
            "message": f"Chat history cleared ({deleted_count} messages deleted)"
        }
        
    except Exception as e:
        db.rollback()
        logger.error("Failed to clear chat history",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clear chat history"
        )


def _generate_suggested_actions(
    context: Optional[Dict[str, Any]], 
    user_notes: List[Note]
) -> List[str]:
    """
    Generate suggested follow-up actions based on chat context.
    """
    suggestions = []
    
    if context:
        if context.get("note_id"):
            suggestions.extend([
                "Edit this note",
                "Create related note",
                "Generate summary"
            ])
        elif context.get("conversation_type") == "explanation":
            suggestions.extend([
                "Ask follow-up question",
                "Create note about this topic",
                "Find related concepts"
            ])
    
    if user_notes:
        suggestions.extend([
            "Review recent notes",
            "Organize by categories",
            "Create study plan"
        ])
    else:
        suggestions.extend([
            "Create your first note",
            "Learn about note-taking",
            "Explore features"
        ])
    
    return suggestions[:4]  # Limit to 4 suggestions