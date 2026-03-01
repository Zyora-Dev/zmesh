"""
User Model

Represents a user (consumer) in the ZMESH network.
"""

from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from orchestrator.core.database import Base


class User(Base):
    """User who consumes GPU resources from the mesh."""
    
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Identity
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    hashed_password: Mapped[str] = mapped_column(String(255))
    
    # API Access
    api_key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    
    # Wallet
    balance_inr: Mapped[float] = mapped_column(Float, default=0.0)
    total_spent_inr: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Stats
    total_jobs: Mapped[int] = mapped_column(Integer, default=0)
    total_zpu_hours: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    def __repr__(self):
        return f"<User {self.email}>"
