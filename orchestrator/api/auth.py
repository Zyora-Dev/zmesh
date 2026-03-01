"""
Authentication API Endpoints

Handles:
- Register (name, email, mobile)
- Login
- Refresh token
- Get current user (/auth/me)
- Logout
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from pydantic import BaseModel, EmailStr, field_validator
from passlib.hash import bcrypt
import re

from orchestrator.core.database import get_db
from orchestrator.core.jwt import (
    create_token_pair, 
    verify_access_token, 
    verify_refresh_token,
    TokenPair,
    TokenData
)
from orchestrator.models.auth import AuthUser
from orchestrator.services.rate_limiter import RateLimiter

router = APIRouter(prefix="/auth", tags=["auth"])


# ============ Schemas ============

class RegisterRequest(BaseModel):
    """Registration request."""
    name: str
    email: EmailStr
    mobile: str
    password: str
    is_provider: bool = False  # True if registering as provider
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        if len(v.strip()) < 2:
            raise ValueError('Name must be at least 2 characters')
        if len(v) > 100:
            raise ValueError('Name must be less than 100 characters')
        return v.strip()
    
    @field_validator('mobile')
    @classmethod
    def validate_mobile(cls, v):
        # Remove spaces and dashes
        cleaned = re.sub(r'[\s\-]', '', v)
        # Check if valid phone number (10-15 digits, optionally starting with +)
        if not re.match(r'^\+?\d{10,15}$', cleaned):
            raise ValueError('Invalid mobile number format')
        return cleaned
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not re.search(r'[A-Za-z]', v):
            raise ValueError('Password must contain at least one letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one number')
        return v


class LoginRequest(BaseModel):
    """Login request."""
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    """Authentication response with tokens."""
    user: dict
    tokens: TokenPair


class UserResponse(BaseModel):
    """User profile response."""
    id: int
    name: str
    email: str
    mobile: str
    is_provider: bool
    is_verified: bool
    created_at: datetime


class RefreshRequest(BaseModel):
    """Token refresh request."""
    refresh_token: str


class MessageResponse(BaseModel):
    """Simple message response."""
    message: str


# ============ Dependencies ============

def get_client_ip(request: Request) -> str:
    """Get client IP address."""
    # Check for forwarded IP (behind proxy)
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> AuthUser:
    """
    Dependency to get current authenticated user.
    
    Expects: Authorization: Bearer <token>
    """
    auth_header = request.headers.get("Authorization")
    
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = auth_header.split(" ")[1]
    token_data = verify_access_token(token)
    
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user from database
    result = await db.execute(
        select(AuthUser).where(AuthUser.id == token_data.user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    
    return user


# ============ Endpoints ============

@router.post("/register", response_model=AuthResponse)
async def register(
    request: Request,
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user.
    
    - Validates name, email, mobile
    - Checks for duplicates
    - Rate limits by IP
    - Returns JWT tokens
    """
    ip = get_client_ip(request)
    rate_limiter = RateLimiter(db)
    
    # Check IP ban
    if await rate_limiter.is_ip_banned(ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later."
        )
    
    # Check for duplicate email
    result = await db.execute(
        select(AuthUser).where(AuthUser.email == data.email)
    )
    if result.scalar_one_or_none():
        await rate_limiter.record_register_attempt(ip, data.email, data.mobile, False)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check for duplicate mobile
    result = await db.execute(
        select(AuthUser).where(AuthUser.mobile == data.mobile)
    )
    if result.scalar_one_or_none():
        await rate_limiter.record_register_attempt(ip, data.email, data.mobile, False)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mobile number already registered"
        )
    
    # Create user
    user = AuthUser(
        name=data.name,
        email=data.email,
        mobile=data.mobile,
        hashed_password=bcrypt.hash(data.password),
        is_provider=data.is_provider,
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    # Record successful registration
    await rate_limiter.record_register_attempt(ip, data.email, data.mobile, True)
    
    # Create tokens
    tokens = create_token_pair(user.id, user.email, user.is_provider)
    
    return AuthResponse(
        user={
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "mobile": user.mobile,
            "is_provider": user.is_provider,
        },
        tokens=tokens
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    request: Request,
    data: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Login with email and password.
    
    - Rate limits by IP
    - Locks account after too many failed attempts
    - Returns JWT tokens
    """
    ip = get_client_ip(request)
    user_agent = request.headers.get("User-Agent")
    rate_limiter = RateLimiter(db)
    
    # Check IP ban
    if await rate_limiter.is_ip_banned(ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later."
        )
    
    # Find user
    result = await db.execute(
        select(AuthUser).where(AuthUser.email == data.email)
    )
    user = result.scalar_one_or_none()
    
    # Invalid email
    if not user:
        await rate_limiter.record_login_attempt(ip, data.email, False, user_agent)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if account is locked
    if user.locked_until and user.locked_until > datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=f"Account locked. Try again after {user.locked_until.strftime('%H:%M')}"
        )
    
    # Verify password
    if not bcrypt.verify(data.password, user.hashed_password):
        # Increment failed attempts
        user.failed_login_attempts += 1
        
        # Lock account after 5 failed attempts
        if user.failed_login_attempts >= 5:
            user.locked_until = datetime.utcnow() + timedelta(minutes=30)
        
        await db.commit()
        await rate_limiter.record_login_attempt(ip, data.email, False, user_agent)
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled"
        )
    
    # Successful login - reset failed attempts
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.utcnow()
    user.last_login_ip = ip
    
    await db.commit()
    await rate_limiter.record_login_attempt(ip, data.email, True, user_agent)
    
    # Create tokens
    tokens = create_token_pair(user.id, user.email, user.is_provider)
    
    return AuthResponse(
        user={
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "mobile": user.mobile,
            "is_provider": user.is_provider,
        },
        tokens=tokens
    )


@router.post("/refresh", response_model=TokenPair)
async def refresh_token(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token.
    """
    token_data = verify_refresh_token(data.refresh_token)
    
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    # Verify user still exists and is active
    result = await db.execute(
        select(AuthUser).where(AuthUser.id == token_data.user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Create new tokens
    return create_token_pair(user.id, user.email, user.is_provider)


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: AuthUser = Depends(get_current_user)
):
    """
    Get current authenticated user profile.
    
    Requires: Authorization: Bearer <access_token>
    """
    return UserResponse(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        mobile=current_user.mobile,
        is_provider=current_user.is_provider,
        is_verified=current_user.is_verified,
        created_at=current_user.created_at,
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    current_user: AuthUser = Depends(get_current_user)
):
    """
    Logout current user.
    
    Note: JWT is stateless, so this is mainly for client-side cleanup.
    For true logout, implement token blacklisting.
    """
    # In a production system, you might want to:
    # - Add the token to a blacklist in Redis
    # - Invalidate all refresh tokens for this user
    
    return MessageResponse(message="Logged out successfully")


# Import timedelta at the top of function scope
from datetime import timedelta
