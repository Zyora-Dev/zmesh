"""
Users API Endpoints

Handles user registration, authentication, and wallet.
"""

import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from passlib.hash import bcrypt

from orchestrator.core.database import get_db
from orchestrator.models import User

router = APIRouter(prefix="/users", tags=["users"])


# ============ Schemas ============

class UserRegisterRequest(BaseModel):
    """Request to register a new user."""
    email: EmailStr
    name: str
    password: str


class UserRegisterResponse(BaseModel):
    """Response after user registration."""
    user_id: int
    api_key: str
    message: str


class UserProfileResponse(BaseModel):
    """User profile info."""
    id: int
    email: str
    name: str
    balance_inr: float
    total_spent_inr: float
    total_jobs: int
    total_zpu_hours: float
    created_at: datetime


class AddBalanceRequest(BaseModel):
    """Request to add balance."""
    amount_inr: float


# ============ Endpoints ============

@router.post("/register", response_model=UserRegisterResponse)
async def register_user(
    request: UserRegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user."""
    # Check if email already exists
    result = await db.execute(
        select(User).where(User.email == request.email)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Generate API key
    api_key = f"zu_{secrets.token_hex(24)}"
    
    # Create user
    user = User(
        email=request.email,
        name=request.name,
        hashed_password=bcrypt.hash(request.password),
        api_key=api_key,
        balance_inr=100.0,  # Free starting credits
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    return UserRegisterResponse(
        user_id=user.id,
        api_key=api_key,
        message="Registration successful. ₹100 free credits added!"
    )


@router.get("/me", response_model=UserProfileResponse)
async def get_profile(
    api_key: str,
    db: AsyncSession = Depends(get_db)
):
    """Get current user profile."""
    result = await db.execute(
        select(User).where(User.api_key == api_key)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    return UserProfileResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        balance_inr=user.balance_inr,
        total_spent_inr=user.total_spent_inr,
        total_jobs=user.total_jobs,
        total_zpu_hours=user.total_zpu_hours,
        created_at=user.created_at,
    )


@router.post("/balance/add")
async def add_balance(
    request: AddBalanceRequest,
    api_key: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Add balance to user wallet.
    
    In production, this would integrate with Razorpay.
    For now, it's a simple endpoint for testing.
    """
    result = await db.execute(
        select(User).where(User.api_key == api_key)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    if request.amount_inr <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Amount must be positive"
        )
    
    user.balance_inr += request.amount_inr
    await db.commit()
    
    return {
        "message": f"Added ₹{request.amount_inr:.2f}",
        "new_balance_inr": user.balance_inr
    }
