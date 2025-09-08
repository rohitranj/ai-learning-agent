"""
Security utilities for authentication and authorization.
Handles password hashing, JWT token generation, and validation.
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi import HTTPException, status
import secrets
import string
import structlog

from app.config import settings

# Initialize logger
logger = structlog.get_logger()

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.
    
    Args:
        password: Plain text password
        
    Returns:
        str: Hashed password
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.
    
    Args:
        plain_password: Plain text password
        hashed_password: Hashed password from database
        
    Returns:
        bool: True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


def generate_temporary_password(length: int = 12) -> str:
    """
    Generate a secure temporary password.
    
    Args:
        length: Password length
        
    Returns:
        str: Temporary password
    """
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    password = ''.join(secrets.choice(alphabet) for _ in range(length))
    
    # Ensure password contains at least one of each character type
    if not any(c.isupper() for c in password):
        password = password[:-1] + secrets.choice(string.ascii_uppercase)
    if not any(c.islower() for c in password):
        password = password[:-1] + secrets.choice(string.ascii_lowercase)
    if not any(c.isdigit() for c in password):
        password = password[:-1] + secrets.choice(string.digits)
    if not any(c in "!@#$%^&*" for c in password):
        password = password[:-1] + secrets.choice("!@#$%^&*")
    
    return password


def create_access_token(
    data: Dict[str, Any], 
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Create a JWT access token.
    
    Args:
        data: Data to encode in the token
        expires_delta: Token expiration time
        
    Returns:
        str: JWT token
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRATION)
    
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    
    try:
        encoded_jwt = jwt.encode(
            to_encode, 
            settings.JWT_SECRET, 
            algorithm=settings.JWT_ALGORITHM
        )
        logger.info("Access token created", user_id=data.get("sub"))
        return encoded_jwt
    except Exception as e:
        logger.error("Failed to create access token", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create access token"
        )


def create_refresh_token(user_id: int) -> str:
    """
    Create a JWT refresh token.
    
    Args:
        user_id: User ID
        
    Returns:
        str: JWT refresh token
    """
    data = {"sub": str(user_id), "type": "refresh"}
    expire = datetime.utcnow() + timedelta(days=30)  # Refresh tokens last 30 days
    
    to_encode = data.copy()
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    
    try:
        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET,
            algorithm=settings.JWT_ALGORITHM
        )
        logger.info("Refresh token created", user_id=user_id)
        return encoded_jwt
    except Exception as e:
        logger.error("Failed to create refresh token", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create refresh token"
        )


def verify_token(token: str) -> Dict[str, Any]:
    """
    Verify and decode a JWT token.
    
    Args:
        token: JWT token to verify
        
    Returns:
        dict: Decoded token payload
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(
            token, 
            settings.JWT_SECRET, 
            algorithms=[settings.JWT_ALGORITHM]
        )
        
        # Check if token has expired
        exp = payload.get("exp")
        if exp and datetime.fromtimestamp(exp) < datetime.utcnow():
            logger.warning("Token expired", exp=exp)
            raise credentials_exception
            
        logger.debug("Token verified successfully", user_id=payload.get("sub"))
        return payload
        
    except JWTError as e:
        logger.warning("JWT verification failed", error=str(e))
        raise credentials_exception
    except Exception as e:
        logger.error("Unexpected error verifying token", error=str(e))
        raise credentials_exception


def get_user_id_from_token(token: str) -> int:
    """
    Extract user ID from JWT token.
    
    Args:
        token: JWT token
        
    Returns:
        int: User ID
        
    Raises:
        HTTPException: If token is invalid or doesn't contain user ID
    """
    payload = verify_token(token)
    user_id = payload.get("sub")
    
    if user_id is None:
        logger.warning("Token missing user ID")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing user ID"
        )
    
    try:
        return int(user_id)
    except ValueError:
        logger.warning("Invalid user ID in token", user_id=user_id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: malformed user ID"
        )


def validate_password_strength(password: str) -> Dict[str, Any]:
    """
    Validate password strength requirements.
    
    Args:
        password: Password to validate
        
    Returns:
        dict: Validation result with strength indicators
    """
    result = {
        "valid": True,
        "errors": [],
        "strength": "weak",
        "score": 0
    }
    
    if len(password) < 8:
        result["errors"].append("Password must be at least 8 characters long")
        result["valid"] = False
    else:
        result["score"] += 1
    
    if not any(c.isupper() for c in password):
        result["errors"].append("Password must contain at least one uppercase letter")
        result["valid"] = False
    else:
        result["score"] += 1
    
    if not any(c.islower() for c in password):
        result["errors"].append("Password must contain at least one lowercase letter")
        result["valid"] = False
    else:
        result["score"] += 1
    
    if not any(c.isdigit() for c in password):
        result["errors"].append("Password must contain at least one number")
        result["valid"] = False
    else:
        result["score"] += 1
    
    if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
        result["errors"].append("Password must contain at least one special character")
        result["valid"] = False
    else:
        result["score"] += 1
    
    # Determine strength based on score
    if result["score"] >= 5:
        result["strength"] = "very_strong"
    elif result["score"] >= 4:
        result["strength"] = "strong"
    elif result["score"] >= 3:
        result["strength"] = "medium"
    elif result["score"] >= 2:
        result["strength"] = "weak"
    else:
        result["strength"] = "very_weak"
    
    return result