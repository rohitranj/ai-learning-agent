"""
Notes management API endpoints.
Handles CRUD operations for notes with AI integration.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc, asc, func
import structlog

from app.database import get_db
from app.models.note import Note, Category
from app.models.user import User
from app.auth.dependencies import get_current_user
from app.utils.validation import (
    NoteCreate,
    NoteUpdate,
    NoteResponse,
    validate_pagination
)

# Initialize router and logger
router = APIRouter(prefix="/notes", tags=["Notes Management"])
logger = structlog.get_logger()


@router.post("", response_model=Dict[str, Any])
async def create_note(
    note_data: NoteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Create a new note.
    """
    try:
        # Create note instance
        new_note = Note(
            title=note_data.title,
            content=note_data.content,
            category=note_data.category,
            tags=note_data.tags,
            owner_id=current_user.id
        )
        
        # Update metadata
        new_note.update_metadata()
        
        # Add to database
        db.add(new_note)
        db.commit()
        db.refresh(new_note)
        
        logger.info("Note created",
                   user_id=current_user.id,
                   note_id=new_note.id,
                   title=new_note.title)
        
        return {
            "note": new_note.to_dict(),
            "message": "Note created successfully"
        }
        
    except Exception as e:
        db.rollback()
        logger.error("Failed to create note",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create note"
        )


@router.get("", response_model=Dict[str, Any])
async def get_notes(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search in title and content"),
    category: Optional[str] = Query(None, description="Filter by category"),
    tags: Optional[str] = Query(None, description="Filter by tags (comma-separated)"),
    sort_by: str = Query("updated_at", description="Sort by field"),
    sort_order: str = Query("desc", description="Sort order (asc/desc)"),
    include_archived: bool = Query(False, description="Include archived notes"),
    favorites_only: bool = Query(False, description="Show only favorites"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user's notes with filtering and pagination.
    """
    try:
        # Build base query
        query = db.query(Note).filter(Note.owner_id == current_user.id)
        
        # Filter archived notes
        if not include_archived:
            query = query.filter(Note.is_archived == False)
        
        # Filter favorites only
        if favorites_only:
            query = query.filter(Note.is_favorite == True)
        
        # Apply search filter
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    Note.title.ilike(search_term),
                    Note.content.ilike(search_term)
                )
            )
        
        # Apply category filter
        if category:
            query = query.filter(Note.category == category)
        
        # Apply tags filter
        if tags:
            tag_list = [tag.strip().lower() for tag in tags.split(",")]
            # PostgreSQL JSON operations for tag filtering
            for tag in tag_list:
                query = query.filter(func.json_array_length(Note.tags) > 0)
                # This is a simplified version - in production, use proper JSON operators
        
        # Apply sorting
        sort_column = getattr(Note, sort_by, Note.updated_at)
        if sort_order.lower() == "asc":
            query = query.order_by(asc(sort_column))
        else:
            query = query.order_by(desc(sort_column))
        
        # Get total count
        total_count = query.count()
        
        # Apply pagination
        page, limit, offset = validate_pagination(page, limit)
        notes = query.offset(offset).limit(limit).all()
        
        # Calculate pagination info
        total_pages = (total_count + limit - 1) // limit
        has_next = page < total_pages
        has_prev = page > 1
        
        logger.info("Notes retrieved",
                   user_id=current_user.id,
                   page=page,
                   total_count=total_count,
                   search_query=search)
        
        return {
            "notes": [note.to_dict(include_content=False) for note in notes],
            "pagination": {
                "current_page": page,
                "total_pages": total_pages,
                "total_items": total_count,
                "items_per_page": limit,
                "has_next": has_next,
                "has_prev": has_prev
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to retrieve notes",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notes"
        )


@router.get("/{note_id}", response_model=Dict[str, Any])
async def get_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get a specific note by ID.
    """
    try:
        # Get note with ownership check
        note = db.query(Note).filter(
            Note.id == note_id,
            Note.owner_id == current_user.id
        ).first()
        
        if not note:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Note not found"
            )
        
        logger.info("Note retrieved",
                   user_id=current_user.id,
                   note_id=note_id)
        
        return {"note": note.to_dict(include_content=True)}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to retrieve note",
                    user_id=current_user.id,
                    note_id=note_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve note"
        )


@router.put("/{note_id}", response_model=Dict[str, Any])
async def update_note(
    note_id: int,
    note_data: NoteUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Update a note.
    """
    try:
        # Get note with ownership check
        note = db.query(Note).filter(
            Note.id == note_id,
            Note.owner_id == current_user.id
        ).first()
        
        if not note:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Note not found"
            )
        
        # Update fields if provided
        if note_data.title is not None:
            note.title = note_data.title
        if note_data.content is not None:
            note.content = note_data.content
        if note_data.category is not None:
            note.category = note_data.category
        if note_data.tags is not None:
            note.tags = note_data.tags
        if note_data.is_favorite is not None:
            note.is_favorite = note_data.is_favorite
        
        # Update metadata and timestamp
        note.update_metadata()
        note.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(note)
        
        logger.info("Note updated",
                   user_id=current_user.id,
                   note_id=note_id)
        
        return {
            "note": note.to_dict(),
            "message": "Note updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Failed to update note",
                    user_id=current_user.id,
                    note_id=note_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update note"
        )


@router.delete("/{note_id}")
async def delete_note(
    note_id: int,
    permanent: bool = Query(False, description="Permanently delete (true) or archive (false)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete or archive a note.
    """
    try:
        # Get note with ownership check
        note = db.query(Note).filter(
            Note.id == note_id,
            Note.owner_id == current_user.id
        ).first()
        
        if not note:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Note not found"
            )
        
        if permanent:
            # Permanent deletion
            db.delete(note)
            message = "Note deleted permanently"
            logger.info("Note deleted permanently",
                       user_id=current_user.id,
                       note_id=note_id)
        else:
            # Archive note (soft delete)
            note.is_archived = True
            note.updated_at = datetime.utcnow()
            message = "Note archived"
            logger.info("Note archived",
                       user_id=current_user.id,
                       note_id=note_id)
        
        db.commit()
        
        return {"message": message}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Failed to delete note",
                    user_id=current_user.id,
                    note_id=note_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete note"
        )


@router.post("/{note_id}/restore")
async def restore_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """
    Restore an archived note.
    """
    try:
        # Get archived note with ownership check
        note = db.query(Note).filter(
            Note.id == note_id,
            Note.owner_id == current_user.id,
            Note.is_archived == True
        ).first()
        
        if not note:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Archived note not found"
            )
        
        # Restore note
        note.is_archived = False
        note.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info("Note restored from archive",
                   user_id=current_user.id,
                   note_id=note_id)
        
        return {"message": "Note restored successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Failed to restore note",
                    user_id=current_user.id,
                    note_id=note_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to restore note"
        )


@router.get("/categories/list")
async def get_categories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, List[str]]:
    """
    Get list of categories used by the user.
    """
    try:
        # Get distinct categories from user's notes
        categories = db.query(Note.category).filter(
            Note.owner_id == current_user.id,
            Note.category.isnot(None),
            Note.is_archived == False
        ).distinct().all()
        
        category_list = [cat[0] for cat in categories if cat[0]]
        
        logger.info("Categories retrieved",
                   user_id=current_user.id,
                   count=len(category_list))
        
        return {"categories": sorted(category_list)}
        
    except Exception as e:
        logger.error("Failed to retrieve categories",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve categories"
        )


@router.get("/tags/list")
async def get_tags(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, List[str]]:
    """
    Get list of tags used by the user.
    """
    try:
        # Get all notes with tags
        notes_with_tags = db.query(Note.tags).filter(
            Note.owner_id == current_user.id,
            Note.tags.isnot(None),
            Note.is_archived == False
        ).all()
        
        # Flatten tag lists
        all_tags = set()
        for note_tags in notes_with_tags:
            if note_tags[0]:  # tags is stored as JSON array
                all_tags.update(note_tags[0])
        
        tag_list = sorted(list(all_tags))
        
        logger.info("Tags retrieved",
                   user_id=current_user.id,
                   count=len(tag_list))
        
        return {"tags": tag_list}
        
    except Exception as e:
        logger.error("Failed to retrieve tags",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve tags"
        )


@router.get("/stats/overview")
async def get_notes_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get notes statistics for the user.
    """
    try:
        # Basic counts
        total_notes = db.query(Note).filter(
            Note.owner_id == current_user.id,
            Note.is_archived == False
        ).count()
        
        archived_notes = db.query(Note).filter(
            Note.owner_id == current_user.id,
            Note.is_archived == True
        ).count()
        
        favorite_notes = db.query(Note).filter(
            Note.owner_id == current_user.id,
            Note.is_favorite == True,
            Note.is_archived == False
        ).count()
        
        # Category distribution
        categories = db.query(
            Note.category, 
            func.count(Note.id).label('count')
        ).filter(
            Note.owner_id == current_user.id,
            Note.is_archived == False
        ).group_by(Note.category).all()
        
        category_stats = {cat[0] or 'Uncategorized': cat[1] for cat in categories}
        
        # Recent activity (last 7 days)
        from sqlalchemy import text
        recent_notes = db.query(Note).filter(
            Note.owner_id == current_user.id,
            text("created_at >= NOW() - INTERVAL '7 days'")
        ).count()
        
        logger.info("Notes statistics retrieved", user_id=current_user.id)
        
        return {
            "total_notes": total_notes,
            "archived_notes": archived_notes,
            "favorite_notes": favorite_notes,
            "recent_notes": recent_notes,
            "categories": category_stats
        }
        
    except Exception as e:
        logger.error("Failed to retrieve notes statistics",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notes statistics"
        )