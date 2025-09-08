"""
Authentication dependencies for FastAPI route protection.
Provides user authentication, authorization, and role-based access control.
"""
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import structlog

from app.database import get_db
from app.models.user import User, UserRole, UserStatus
from app.auth.security import get_user_id_from_token

# Initialize logger and security scheme
logger = structlog.get_logger()
security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Get current authenticated user from JWT token.
    
    Args:
        credentials: Bearer token from request header
        db: Database session
        
    Returns:
        User: Current authenticated user
        
    Raises:
        HTTPException: If user is not found or not active
    """
    # Extract user ID from token
    user_id = get_user_id_from_token(credentials.credentials)
    
    # Fetch user from database
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.warning("User not found", user_id=user_id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    # Check if user is active
    if user.status != UserStatus.ACTIVE:
        logger.warning("Inactive user attempted access", 
                      user_id=user_id, 
                      status=user.status)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is not active"
        )
    
    logger.info("User authenticated successfully", 
               user_id=user.id, 
               email=user.email)
    
    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Get current active user (additional validation).
    
    Args:
        current_user: Current user from get_current_user
        
    Returns:
        User: Current active user
        
    Raises:
        HTTPException: If user is not active
    """
    if not current_user.is_active:
        logger.warning("Inactive user attempted access", user_id=current_user.id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


def get_admin_user(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Get current user and verify admin privileges.
    
    Args:
        current_user: Current active user
        
    Returns:
        User: Current admin user
        
    Raises:
        HTTPException: If user doesn't have admin privileges
    """
    if not current_user.is_admin:
        logger.warning("Non-admin user attempted admin action", 
                      user_id=current_user.id,
                      role=current_user.role)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    logger.info("Admin access granted", 
               user_id=current_user.id, 
               email=current_user.email)
    
    return current_user


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Get current user if authenticated, None otherwise.
    Useful for optional authentication endpoints.
    
    Args:
        credentials: Optional bearer token
        db: Database session
        
    Returns:
        Optional[User]: Current user if authenticated, None otherwise
    """
    if not credentials:
        return None
    
    try:
        user_id = get_user_id_from_token(credentials.credentials)
        user = db.query(User).filter(
            User.id == user_id,
            User.status == UserStatus.ACTIVE
        ).first()
        
        if user:
            logger.info("Optional user authenticated", user_id=user.id)
        
        return user
        
    except HTTPException:
        # Token is invalid, but that's okay for optional auth
        return None
    except Exception as e:
        logger.error("Unexpected error in optional auth", error=str(e))
        return None


class RequireRole:
    """
    Dependency class for role-based access control.
    """
    
    def __init__(self, required_role: UserRole):
        self.required_role = required_role
    
    def __call__(self, current_user: User = Depends(get_current_active_user)) -> User:
        """
        Verify user has required role.
        
        Args:
            current_user: Current active user
            
        Returns:
            User: User with required role
            
        Raises:
            HTTPException: If user doesn't have required role
        """
        if current_user.role != self.required_role:
            logger.warning("Insufficient role for access",
                          user_id=current_user.id,
                          current_role=current_user.role,
                          required_role=self.required_role)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {self.required_role.value} required"
            )
        
        return current_user


# Common role-based dependencies
require_admin = RequireRole(UserRole.ADMIN)
require_user = RequireRole(UserRole.USER)