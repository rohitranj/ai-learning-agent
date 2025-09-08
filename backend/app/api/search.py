"""
Search API endpoints.
Provides basic text search functionality for notes.
"""
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func, text
import structlog

from app.database import get_db
from app.models.note import Note
from app.models.user import User
from app.auth.dependencies import get_current_user
from app.utils.validation import validate_pagination

# Initialize router and logger
router = APIRouter(prefix="/search", tags=["Search"])
logger = structlog.get_logger()


@router.get("", response_model=Dict[str, Any])
async def search_notes(
    query: str = Query(..., min_length=1, max_length=500, description="Search query"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=50, description="Items per page"),
    category: Optional[str] = Query(None, description="Filter by category"),
    tags: Optional[str] = Query(None, description="Filter by tags (comma-separated)"),
    include_archived: bool = Query(False, description="Include archived notes"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Search user's notes using basic text search.
    Searches in title, content, category, and tags.
    """
    try:
        # Clean and prepare search query
        search_query = query.strip()
        if not search_query:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Search query cannot be empty"
            )
        
        # Build base query
        base_query = db.query(Note).filter(Note.owner_id == current_user.id)
        
        # Filter archived notes
        if not include_archived:
            base_query = base_query.filter(Note.is_archived == False)
        
        # Apply search across multiple fields
        search_term = f"%{search_query}%"
        search_conditions = [
            Note.title.ilike(search_term),
            Note.content.ilike(search_term)
        ]
        
        # Add category search if applicable
        if category:
            search_conditions.append(Note.category.ilike(f"%{category}%"))
        else:
            search_conditions.append(Note.category.ilike(search_term))
        
        # Combine search conditions
        search_filter = or_(*search_conditions)
        query_with_search = base_query.filter(search_filter)
        
        # Apply additional filters
        if category and category != search_query:
            query_with_search = query_with_search.filter(Note.category == category)
        
        # Apply tag filtering (simplified for PostgreSQL)
        if tags:
            tag_list = [tag.strip().lower() for tag in tags.split(",")]
            for tag in tag_list:
                # This is a simplified JSON search - in production use proper JSON operators
                query_with_search = query_with_search.filter(
                    text(f"JSON_UNQUOTE(JSON_EXTRACT(tags, '$')) LIKE '%{tag}%'")
                )
        
        # Order by relevance (title matches first, then recent updates)
        ordered_query = query_with_search.order_by(
            Note.title.ilike(search_term).desc(),  # Title matches first
            Note.updated_at.desc()  # Then by recent updates
        )
        
        # Get total count
        total_count = ordered_query.count()
        
        # Apply pagination
        page, limit, offset = validate_pagination(page, limit)
        results = ordered_query.offset(offset).limit(limit).all()
        
        # Calculate pagination info
        total_pages = (total_count + limit - 1) // limit
        has_next = page < total_pages
        has_prev = page > 1
        
        # Process results with highlighting
        processed_results = []
        for note in results:
            result = note.to_dict(include_content=False)
            
            # Add relevance information
            result["relevance_score"] = _calculate_relevance_score(note, search_query)
            
            # Add highlighted snippets
            result["highlighted_content"] = _generate_highlighted_snippet(
                note, search_query
            )
            
            processed_results.append(result)
        
        logger.info("Search completed",
                   user_id=current_user.id,
                   query=search_query,
                   results_count=len(processed_results),
                   total_count=total_count)
        
        return {
            "results": processed_results,
            "query": search_query,
            "pagination": {
                "current_page": page,
                "total_pages": total_pages,
                "total_items": total_count,
                "items_per_page": limit,
                "has_next": has_next,
                "has_prev": has_prev
            },
            "filters": {
                "category": category,
                "tags": tags.split(",") if tags else None,
                "include_archived": include_archived
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Search failed",
                    user_id=current_user.id,
                    query=query,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Search service temporarily unavailable"
        )


@router.get("/suggestions")
async def get_search_suggestions(
    query: str = Query(..., min_length=2, description="Partial search query"),
    limit: int = Query(5, ge=1, le=10, description="Maximum suggestions"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, List[str]]:
    """
    Get search suggestions based on user's notes.
    Returns suggestions for titles, categories, and tags.
    """
    try:
        search_term = f"%{query.strip()}%"
        suggestions = {
            "titles": [],
            "categories": [],
            "tags": []
        }
        
        # Get title suggestions
        title_matches = db.query(Note.title).filter(
            Note.owner_id == current_user.id,
            Note.title.ilike(search_term),
            Note.is_archived == False
        ).distinct().limit(limit).all()
        
        suggestions["titles"] = [title[0] for title in title_matches]
        
        # Get category suggestions
        category_matches = db.query(Note.category).filter(
            Note.owner_id == current_user.id,
            Note.category.ilike(search_term),
            Note.category.isnot(None),
            Note.is_archived == False
        ).distinct().limit(limit).all()
        
        suggestions["categories"] = [cat[0] for cat in category_matches]
        
        # Get tag suggestions (simplified)
        notes_with_tags = db.query(Note.tags).filter(
            Note.owner_id == current_user.id,
            Note.tags.isnot(None),
            Note.is_archived == False
        ).all()
        
        matching_tags = set()
        for note_tags in notes_with_tags:
            if note_tags[0]:  # tags is JSON array
                for tag in note_tags[0]:
                    if query.lower() in tag.lower():
                        matching_tags.add(tag)
                        if len(matching_tags) >= limit:
                            break
        
        suggestions["tags"] = list(matching_tags)[:limit]
        
        logger.info("Search suggestions generated",
                   user_id=current_user.id,
                   query=query,
                   suggestion_counts={
                       k: len(v) for k, v in suggestions.items()
                   })
        
        return suggestions
        
    except Exception as e:
        logger.error("Failed to generate search suggestions",
                    user_id=current_user.id,
                    query=query,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate search suggestions"
        )


@router.get("/popular")
async def get_popular_searches(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, List[str]]:
    """
    Get popular search terms based on user's content.
    Returns most used categories and tags.
    """
    try:
        # Get most used categories
        popular_categories = db.query(
            Note.category,
            func.count(Note.id).label('usage_count')
        ).filter(
            Note.owner_id == current_user.id,
            Note.category.isnot(None),
            Note.is_archived == False
        ).group_by(Note.category).order_by(
            text('usage_count DESC')
        ).limit(10).all()
        
        # Get most used tags (simplified)
        notes_with_tags = db.query(Note.tags).filter(
            Note.owner_id == current_user.id,
            Note.tags.isnot(None),
            Note.is_archived == False
        ).all()
        
        tag_counts = {}
        for note_tags in notes_with_tags:
            if note_tags[0]:
                for tag in note_tags[0]:
                    tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        # Sort tags by usage
        popular_tags = sorted(
            tag_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        result = {
            "categories": [cat[0] for cat in popular_categories],
            "tags": [tag[0] for tag in popular_tags]
        }
        
        logger.info("Popular searches retrieved",
                   user_id=current_user.id,
                   categories_count=len(result["categories"]),
                   tags_count=len(result["tags"]))
        
        return result
        
    except Exception as e:
        logger.error("Failed to retrieve popular searches",
                    user_id=current_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve popular searches"
        )


def _calculate_relevance_score(note: Note, search_query: str) -> float:
    """
    Calculate relevance score for search result.
    Simple scoring based on term frequency and location.
    """
    score = 0.0
    query_lower = search_query.lower()
    
    # Title matches get highest score
    if query_lower in note.title.lower():
        score += 10.0
        # Exact title match gets bonus
        if query_lower == note.title.lower():
            score += 5.0
    
    # Category matches
    if note.category and query_lower in note.category.lower():
        score += 5.0
    
    # Content matches (count occurrences)
    content_lower = note.content.lower()
    content_matches = content_lower.count(query_lower)
    score += content_matches * 1.0
    
    # Tag matches
    if note.tags:
        for tag in note.tags:
            if query_lower in tag.lower():
                score += 3.0
    
    # Recency bonus (newer notes get slight boost)
    from datetime import datetime, timedelta
    if note.updated_at:
        days_old = (datetime.utcnow() - note.updated_at).days
        if days_old < 7:
            score += 2.0
        elif days_old < 30:
            score += 1.0
    
    return round(score, 2)


def _generate_highlighted_snippet(note: Note, search_query: str, snippet_length: int = 200) -> str:
    """
    Generate a highlighted snippet showing search terms in context.
    """
    content = note.content
    query_lower = search_query.lower()
    content_lower = content.lower()
    
    # Find first occurrence of search term
    match_index = content_lower.find(query_lower)
    
    if match_index == -1:
        # No match in content, return beginning
        snippet = content[:snippet_length]
        if len(content) > snippet_length:
            snippet += "..."
        return snippet
    
    # Calculate snippet start position
    start = max(0, match_index - snippet_length // 2)
    end = min(len(content), start + snippet_length)
    
    # Adjust start if we're at the end
    if end == len(content) and len(content) > snippet_length:
        start = max(0, end - snippet_length)
    
    snippet = content[start:end]
    
    # Add ellipsis if needed
    if start > 0:
        snippet = "..." + snippet
    if end < len(content):
        snippet += "..."
    
    # Basic highlighting (replace with HTML-safe version in production)
    import re
    highlighted = re.sub(
        re.escape(search_query),
        f"**{search_query}**",
        snippet,
        flags=re.IGNORECASE
    )
    
    return highlighted