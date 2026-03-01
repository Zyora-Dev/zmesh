"""
Provider Model

Represents a GPU provider in the ZMESH network.
"""

from datetime import datetime
from enum import Enum
from sqlalchemy import String, Integer, Float, DateTime, Enum as SQLEnum, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from orchestrator.core.database import Base


class ProviderStatus(str, Enum):
    """Provider connection status."""
    PENDING = "pending"      # Registered but not yet verified
    ONLINE = "online"        # Connected and available
    BUSY = "busy"           # Connected but processing job
    OFFLINE = "offline"     # Not responding to heartbeats


class GPUVendor(str, Enum):
    """Supported GPU vendors."""
    NVIDIA = "nvidia"
    AMD = "amd"
    APPLE = "apple"     # Future
    INTEL = "intel"     # Future


class Provider(Base):
    """GPU Provider in the ZMESH network."""
    
    __tablename__ = "providers"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Identity
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    api_key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    
    # GPU Info
    gpu_vendor: Mapped[GPUVendor] = mapped_column(SQLEnum(GPUVendor))
    gpu_model: Mapped[str] = mapped_column(String(100))  # e.g., "RTX 4090"
    gpu_vram_total_gb: Mapped[float] = mapped_column(Float)  # Total VRAM in GB
    gpu_vram_available_gb: Mapped[float] = mapped_column(Float)  # Available for rent
    
    # ZPU Allocation (provider sets how much to rent out)
    zpu_allocated_gb: Mapped[float] = mapped_column(Float, default=0.0)  # GB allocated to mesh
    
    # Network
    wireguard_pubkey: Mapped[str | None] = mapped_column(String(44), nullable=True)
    wireguard_ip: Mapped[str | None] = mapped_column(String(15), nullable=True)  # VPN IP
    external_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)  # Public IP
    
    # Status
    status: Mapped[ProviderStatus] = mapped_column(
        SQLEnum(ProviderStatus), 
        default=ProviderStatus.PENDING
    )
    last_heartbeat: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    
    # Stats
    total_jobs_completed: Mapped[int] = mapped_column(Integer, default=0)
    total_earnings_inr: Mapped[float] = mapped_column(Float, default=0.0)
    uptime_percent: Mapped[float] = mapped_column(Float, default=0.0)
    reputation_score: Mapped[float] = mapped_column(Float, default=100.0)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    def __repr__(self):
        return f"<Provider {self.name} ({self.gpu_model}, {self.gpu_vram_total_gb}GB)>"
