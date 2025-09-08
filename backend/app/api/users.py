"""
User management API endpoints.
Handles user creation (admin only), profile updates, and user administration.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
import structlog

from app.database import get_db
from app.models.user import User, UserRole, UserStatus
from app.auth.dependencies import get_current_user, get_admin_user
from app.auth.security import hash_password, generate_temporary_password
from app.utils.validation import (
    UserCreate, 
    UserUpdate, 
    UserResponse,
    validate_pagination
)

# Initialize router and logger
router = APIRouter(prefix="/users", tags=["User Management"])
logger = structlog.get_logger()


@router.post("", response_model=Dict[str, Any])
async def create_user(
    user_data: UserCreate,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Create a new user account (admin only).
    Generates a temporary password and creates the user in pending status.
    """
    try:
        # Check if email already exists
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Generate temporary password
        temp_password = generate_temporary_password()
        hashed_password = hash_password(temp_password)
        
        # Create user
        new_user = User(
            email=user_data.email,
            username=user_data.username,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            hashed_password=hashed_password,
            role=UserRole.ADMIN if user_data.role == "admin" else UserRole.USER,
            status=UserStatus.PENDING
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        logger.info("User created by admin",
                   admin_id=admin_user.id,
                   new_user_id=new_user.id,
                   email=new_user.email,
                   role=new_user.role)
        
        return {
            "user": new_user.to_dict(),
            "temporary_password": temp_password,
            "message": f"User created successfully. Temporary password: {temp_password}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("User creation failed",
                    admin_id=admin_user.id,
                    email=user_data.email,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user"
        )


@router.get("", response_model=Dict[str, Any])
async def get_users(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search by name or email"),
    role: Optional[str] = Query(None, description="Filter by role"),
    status: Optional[str] = Query(None, description="Filter by status"),
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get list of users with pagination and filtering (admin only).
    """
    try:
        # Build query
        query = db.query(User)
        
        # Apply search filter
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    User.username.ilike(search_term),
                    User.email.ilike(search_term),
                    User.first_name.ilike(search_term),
                    User.last_name.ilike(search_term)
                )
            )
        
        # Apply role filter
        if role:
            try:
                role_enum = UserRole(role.lower())
                query = query.filter(User.role == role_enum)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid role filter"
                )
        
        # Apply status filter
        if status:
            try:
                status_enum = UserStatus(status.lower())
                query = query.filter(User.status == status_enum)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid status filter"
                )
        
        # Get total count
        total_count = query.count()
        
        # Apply pagination
        page, limit, offset = validate_pagination(page, limit)
        users = query.offset(offset).limit(limit).all()
        
        # Calculate pagination info
        total_pages = (total_count + limit - 1) // limit
        has_next = page < total_pages
        has_prev = page > 1
        
        logger.info("Users list retrieved by admin",
                   admin_id=admin_user.id,
                   page=page,
                   total_count=total_count)
        
        return {
            "users": [user.to_dict() for user in users],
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
        logger.error("Failed to retrieve users list",
                    admin_id=admin_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users"
        )


@router.get("/{user_id}", response_model=Dict[str, Any])
async def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user profile by ID.
    Users can only see their own profile unless they are admin.
    """
    try:
        # Check permissions
        if user_id != current_user.id and not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view this user's profile"
            )
        
        # Get user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        logger.info("User profile retrieved",
                   requester_id=current_user.id,
                   target_user_id=user_id)
        
        return {"user": user.to_dict()}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to retrieve user profile",
                    requester_id=current_user.id,
                    target_user_id=user_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user profile"
        )


@router.put("/{user_id}", response_model=Dict[str, Any])
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Update user profile.
    Users can update their own profile, admins can update any profile.
    """
    try:
        # Check permissions
        if user_id != current_user.id and not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this user's profile"
            )
        
        # Get user to update
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Update fields if provided
        if user_data.username is not None:
            user.username = user_data.username
        if user_data.first_name is not None:
            user.first_name = user_data.first_name
        if user_data.last_name is not None:
            user.last_name = user_data.last_name
        if user_data.learning_preferences is not None:
            user.learning_preferences = user_data.learning_preferences
        if user_data.ai_settings is not None:
            user.ai_settings = user_data.ai_settings
        
        user.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(user)
        
        logger.info("User profile updated",
                   updater_id=current_user.id,
                   target_user_id=user_id)
        
        return {
            "user": user.to_dict(),
            "message": "Profile updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Failed to update user profile",
                    updater_id=current_user.id,
                    target_user_id=user_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile"
        )


@router.patch("/{user_id}/status")
async def update_user_status(
    user_id: int,
    status: str,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Update user status (admin only).
    Can activate, suspend, or deactivate users.
    """
    try:
        # Validate status
        try:
            status_enum = UserStatus(status.lower())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid status. Must be active, inactive, suspended, or pending"
            )
        
        # Get user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent admin from deactivating themselves
        if user_id == admin_user.id and status_enum != UserStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot change your own status"
            )
        
        # Update status
        old_status = user.status
        user.status = status_enum
        user.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info("User status updated by admin",
                   admin_id=admin_user.id,
                   target_user_id=user_id,
                   old_status=old_status,
                   new_status=status_enum)
        
        return {
            "message": f"User status updated to {status_enum.value}",
            "user": user.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Failed to update user status",
                    admin_id=admin_user.id,
                    target_user_id=user_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user status"
        )


@router.delete("/{user_id}")
async def delete_user(
    user_id: int,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete user account (admin only).
    This is a soft delete - sets status to inactive.
    """
    try:
        # Get user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent admin from deleting themselves
        if user_id == admin_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete your own account"
            )
        
        # Soft delete by setting status to inactive
        user.status = UserStatus.INACTIVE
        user.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info("User account deleted (soft delete) by admin",
                   admin_id=admin_user.id,
                   deleted_user_id=user_id,
                   deleted_email=user.email)
        
        return {"message": "User account has been deactivated"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Failed to delete user",
                    admin_id=admin_user.id,
                    target_user_id=user_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete user"
        )


@router.get("/stats/overview")
async def get_user_stats(
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user statistics overview (admin only).
    """
    try:
        # Get user counts by status
        active_count = db.query(User).filter(User.status == UserStatus.ACTIVE).count()
        pending_count = db.query(User).filter(User.status == UserStatus.PENDING).count()
        inactive_count = db.query(User).filter(User.status == UserStatus.INACTIVE).count()
        suspended_count = db.query(User).filter(User.status == UserStatus.SUSPENDED).count()
        
        # Get user counts by role
        admin_count = db.query(User).filter(User.role == UserRole.ADMIN).count()
        user_count = db.query(User).filter(User.role == UserRole.USER).count()
        
        # Get recent users (last 7 days)
        from sqlalchemy import text
        recent_users_count = db.query(User).filter(
            text("created_at >= NOW() - INTERVAL '7 days'")
        ).count()
        
        total_users = active_count + pending_count + inactive_count + suspended_count
        
        logger.info("User statistics retrieved by admin", admin_id=admin_user.id)
        
        return {
            "total_users": total_users,
            "by_status": {
                "active": active_count,
                "pending": pending_count,
                "inactive": inactive_count,
                "suspended": suspended_count
            },
            "by_role": {
                "admin": admin_count,
                "user": user_count
            },
            "recent_users": recent_users_count
        }
        
    except Exception as e:
        logger.error("Failed to retrieve user statistics",
                    admin_id=admin_user.id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user statistics"
        )