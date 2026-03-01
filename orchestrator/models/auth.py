"""
Auth User Model

Separate table for authentication.
"""

from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column
from orchestrator.core.database import Base


class AuthUser(Base):
    """Authentication user table."""
    
    __tablename__ = "auth_users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Identity
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    mobile: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    
    # Password
    hashed_password: Mapped[str] = mapped_column(String(255))
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    is_provider: Mapped[bool] = mapped_column(Boolean, default=False)  # Provider or User
    
    # Linked IDs (optional, set after role-specific registration)
    provider_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Security
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_login_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    
    def __repr__(self):
        return f"<AuthUser {self.email}>"


class IPBan(Base):
    """IP ban table for abuse prevention."""
    
    __tablename__ = "ip_bans"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    
    ip_address: Mapped[str] = mapped_column(String(45), unique=True, index=True)
    reason: Mapped[str] = mapped_column(String(255))
    
    # Ban duration
    banned_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # None = permanent
    
    # Stats
    request_count: Mapped[int] = mapped_column(Integer, default=0)
    
    def __repr__(self):
        return f"<IPBan {self.ip_address}>"


class LoginAttempt(Base):
    """Track login attempts for rate limiting."""
    
    __tablename__ = "login_attempts"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    
    ip_address: Mapped[str] = mapped_column(String(45), index=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    success: Mapped[bool] = mapped_column(Boolean, default=False)
    attempted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)


class RegisterAttempt(Base):
    """Track registration attempts for rate limiting."""
    
    __tablename__ = "register_attempts"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    
    ip_address: Mapped[str] = mapped_column(String(45), index=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mobile: Mapped[str | None] = mapped_column(String(20), nullable=True)
    
    success: Mapped[bool] = mapped_column(Boolean, default=False)
    attempted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
