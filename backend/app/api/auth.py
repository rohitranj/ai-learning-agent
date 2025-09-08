"""
Authentication API endpoints.
Handles user login, token refresh, and password management.
"""
from datetime import datetime, timedelta
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import structlog

from app.database import get_db
from app.models.user import User, UserStatus
from app.auth.security import (
    verify_password, 
    create_access_token, 
    create_refresh_token,
    verify_token
)
from app.auth.dependencies import get_current_user
from app.utils.validation import UserLogin, TokenResponse, PasswordChange

# Initialize router and logger
router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = structlog.get_logger()


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLogin,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    User login endpoint.
    Validates credentials and returns JWT tokens.
    """
    try:
        # Find user by email
        user = db.query(User).filter(User.email == credentials.email).first()
        
        if not user:
            logger.warning("Login attempt with non-existent email", 
                          email=credentials.email)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Verify password
        if not verify_password(credentials.password, user.hashed_password):
            logger.warning("Login attempt with invalid password", 
                          user_id=user.id, 
                          email=credentials.email)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Check user status
        if user.status != UserStatus.ACTIVE:
            logger.warning("Login attempt by inactive user", 
                          user_id=user.id, 
                          status=user.status)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Account is {user.status.value}. Please contact administrator."
            )
        
        # Update last login timestamp
        user.last_login = datetime.utcnow()
        db.commit()
        
        # Create tokens
        access_token = create_access_token({"sub": str(user.id), "role": user.role.value})
        refresh_token = create_refresh_token(user.id)
        
        logger.info("User logged in successfully", 
                   user_id=user.id, 
                   email=user.email)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": 24 * 3600  # 24 hours in seconds
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Login error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token: str,
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Refresh access token using refresh token.
    """
    try:
        # Verify refresh token
        payload = verify_token(refresh_token)
        
        # Check token type
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        # Get user
        user_id = int(payload.get("sub"))
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user or user.status != UserStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        # Create new access token
        access_token = create_access_token({"sub": str(user.id), "role": user.role.value})
        
        logger.info("Access token refreshed", user_id=user.id)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,  # Keep the same refresh token
            "token_type": "bearer",
            "expires_in": 24 * 3600
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Token refresh error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )


@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user)
) -> Dict[str, str]:
    """
    User logout endpoint.
    In a stateless JWT system, this is mainly for logging purposes.
    """
    logger.info("User logged out", user_id=current_user.id, email=current_user.email)
    
    return {"message": "Successfully logged out"}


@router.post("/change-password")
async def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """
    Change user password.
    """
    try:
        # Verify current password
        if not verify_password(password_data.current_password, current_user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )
        
        # Update password
        from app.auth.security import hash_password
        current_user.hashed_password = hash_password(password_data.new_password)
        current_user.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info("Password changed successfully", user_id=current_user.id)
        
        return {"message": "Password changed successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Password change error", user_id=current_user.id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password change failed"
        )


@router.post("/forgot-password")
async def forgot_password(
    email: str,
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """
    Initiate password reset process.
    In this MVP, we'll log the request but not implement email sending.
    """
    try:
        user = db.query(User).filter(User.email == email).first()
        
        if user:
            # In production, generate reset token and send email
            logger.info("Password reset requested", user_id=user.id, email=email)
        else:
            # Don't reveal if email exists or not for security
            logger.info("Password reset requested for non-existent email", email=email)
        
        # Always return success to prevent email enumeration
        return {
            "message": "If the email exists, a password reset link has been sent"
        }
        
    except Exception as e:
        logger.error("Forgot password error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password reset request failed"
        )


@router.get("/me")
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get current user information.
    """
    return current_user.to_dict()


@router.get("/validate-token")
async def validate_token(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Validate current token and return user info.
    Useful for frontend token validation.
    """
    return {
        "valid": True,
        "user": current_user.to_dict(),
        "expires_in": 24 * 3600  # Approximate remaining time
    }