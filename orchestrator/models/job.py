"""
Job Model

Represents a compute job in the ZMESH network.
"""

from datetime import datetime
from enum import Enum
from sqlalchemy import String, Integer, Float, DateTime, Enum as SQLEnum, Text, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from orchestrator.core.database import Base


class JobStatus(str, Enum):
    """Job execution status."""
    QUEUED = "queued"           # Waiting for provider
    ALLOCATING = "allocating"   # Finding providers
    RUNNING = "running"         # Container active
    COMPLETED = "completed"     # Successfully finished
    FAILED = "failed"           # Error occurred
    CANCELLED = "cancelled"     # User cancelled


class Job(Base):
    """Compute job in the ZMESH network."""
    
    __tablename__ = "jobs"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[str] = mapped_column(String(36), unique=True, index=True)  # UUID
    
    # User
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    
    # Requirements
    zpu_required_gb: Mapped[float] = mapped_column(Float)  # VRAM needed
    container_image: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # Allocation (which providers are serving this job)
    provider_allocations: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Format: {"provider_id": allocated_gb, ...}
    # e.g., {1: 8.0, 2: 6.0, 3: 10.0} = 24GB total
    
    # Access (returned to user)
    ssh_host: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ssh_port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ssh_user: Mapped[str | None] = mapped_column(String(50), nullable=True)
    ssh_password: Mapped[str | None] = mapped_column(String(100), nullable=True)
    
    # Status
    status: Mapped[JobStatus] = mapped_column(SQLEnum(JobStatus), default=JobStatus.QUEUED)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Timing
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    
    # Billing
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    total_cost_inr: Mapped[float] = mapped_column(Float, default=0.0)
    
    def __repr__(self):
        return f"<Job {self.job_id} ({self.zpu_required_gb}GB, {self.status.value})>"
