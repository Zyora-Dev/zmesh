"""
Provider API Endpoints

Handles provider registration, heartbeat, and status.
"""

from datetime import datetime
from typing import List, Optional
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr

from orchestrator.core.database import get_db
from orchestrator.models import Provider, ProviderStatus, GPUVendor, AuthUser
from orchestrator.api.auth import get_current_user

router = APIRouter(prefix="/providers", tags=["providers"])


# ============ Schemas ============

class ProviderRegisterRequest(BaseModel):
    """Request to register a new provider."""
    name: str
    email: EmailStr
    gpu_vendor: GPUVendor
    gpu_model: str
    gpu_vram_total_gb: float
    zpu_allocated_gb: float  # How much VRAM to rent out


class ProviderRegisterResponse(BaseModel):
    """Response after successful registration."""
    provider_id: int
    api_key: str
    wireguard_config: str
    message: str


class ProviderHeartbeatRequest(BaseModel):
    """Heartbeat from provider agent."""
    gpu_vram_available_gb: float
    current_jobs: List[str] = []


class ProviderStatusResponse(BaseModel):
    """Provider status info."""
    id: int
    name: str
    gpu_model: str
    gpu_vram_total_gb: float
    zpu_allocated_gb: float
    status: str
    reputation_score: float
    total_earnings_inr: float


class OnlineProvidersResponse(BaseModel):
    """List of online providers."""
    total_online: int
    total_zpu_available_gb: float
    providers: List[ProviderStatusResponse]


class MyProviderRegisterRequest(BaseModel):
    """Request to register as provider (using auth token)."""
    gpu_vendor: str
    gpu_model: str
    vram_total_gb: float
    vram_available_gb: float


class MyProviderResponse(BaseModel):
    """Response for /providers/me endpoint."""
    id: int
    gpu_vendor: str
    gpu_model: str
    vram_total_gb: float
    vram_available_gb: float
    vram_allocated_gb: float
    status: str
    reputation_score: float
    total_earnings: float
    total_jobs: int
    uptime_percent: float
    created_at: datetime
    last_heartbeat: Optional[datetime]


class MyProviderStatsResponse(BaseModel):
    """Provider stats for dashboard."""
    total_earnings: float
    earnings_today: float
    earnings_week: float
    earnings_month: float
    active_hours: float
    jobs_completed: int
    vram_shared: float
    payout_balance: float


# ============ Endpoints ============

@router.get("/me", response_model=MyProviderResponse)
async def get_my_provider(
    current_user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get the current user's provider profile."""
    if not current_user.provider_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not registered as provider"
        )
    
    result = await db.execute(
        select(Provider).where(Provider.id == current_user.provider_id)
    )
    provider = result.scalar_one_or_none()
    
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found"
        )
    
    return MyProviderResponse(
        id=provider.id,
        gpu_vendor=provider.gpu_vendor.value,
        gpu_model=provider.gpu_model,
        vram_total_gb=provider.gpu_vram_total_gb,
        vram_available_gb=provider.gpu_vram_available_gb,
        vram_allocated_gb=provider.zpu_allocated_gb,
        status=provider.status.value,
        reputation_score=provider.reputation_score,
        total_earnings=provider.total_earnings_inr,
        total_jobs=provider.total_jobs_completed,
        uptime_percent=provider.uptime_percent,
        created_at=provider.created_at,
        last_heartbeat=provider.last_heartbeat,
    )


@router.get("/me/stats", response_model=MyProviderStatsResponse)
async def get_my_provider_stats(
    current_user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get the current user's provider stats for dashboard."""
    if not current_user.provider_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not registered as provider"
        )
    
    result = await db.execute(
        select(Provider).where(Provider.id == current_user.provider_id)
    )
    provider = result.scalar_one_or_none()
    
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found"
        )
    
    # Calculate active hours based on uptime
    # In real implementation, this would come from heartbeat logs
    active_hours = provider.uptime_percent * 24 / 100  # Simplified calculation
    
    # For now, return computed values
    # In real implementation, earnings_today/week/month would come from job history
    return MyProviderStatsResponse(
        total_earnings=provider.total_earnings_inr,
        earnings_today=0,  # Would calculate from jobs completed today
        earnings_week=0,   # Would calculate from jobs this week
        earnings_month=0,  # Would calculate from jobs this month
        active_hours=active_hours,
        jobs_completed=provider.total_jobs_completed,
        vram_shared=provider.zpu_allocated_gb,
        payout_balance=provider.total_earnings_inr,  # Pending payout
    )


@router.post("/me/register", response_model=MyProviderResponse)
async def register_my_provider(
    request: MyProviderRegisterRequest,
    current_user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Register current user as a provider."""
    if current_user.provider_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already registered as provider"
        )
    
    # Check if email already used by another provider
    existing = await db.execute(
        select(Provider).where(Provider.email == current_user.email)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered as provider"
        )
    
    # Generate API key
    api_key = f"zp_{secrets.token_hex(24)}"
    
    # Parse vendor
    try:
        vendor = GPUVendor(request.gpu_vendor.lower())
    except ValueError:
        vendor = GPUVendor.NVIDIA  # Default
    
    # Create provider
    provider = Provider(
        name=current_user.name,
        email=current_user.email,
        api_key=api_key,
        gpu_vendor=vendor,
        gpu_model=request.gpu_model,
        gpu_vram_total_gb=request.vram_total_gb,
        gpu_vram_available_gb=request.vram_available_gb,
        zpu_allocated_gb=request.vram_available_gb,
        status=ProviderStatus.PENDING,
    )
    
    db.add(provider)
    await db.flush()
    
    # Link to auth user
    current_user.provider_id = provider.id
    current_user.is_provider = True
    await db.commit()
    await db.refresh(provider)
    
    return MyProviderResponse(
        id=provider.id,
        gpu_vendor=provider.gpu_vendor.value,
        gpu_model=provider.gpu_model,
        vram_total_gb=provider.gpu_vram_total_gb,
        vram_available_gb=provider.gpu_vram_available_gb,
        vram_allocated_gb=provider.zpu_allocated_gb,
        status=provider.status.value,
        reputation_score=provider.reputation_score,
        total_earnings=provider.total_earnings_inr,
        total_jobs=provider.total_jobs_completed,
        uptime_percent=provider.uptime_percent,
        created_at=provider.created_at,
        last_heartbeat=provider.last_heartbeat,
    )


@router.put("/me/vram")
async def update_my_vram(
    vram_allocated_gb: float,
    current_user: AuthUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update the VRAM allocation for the current user's provider."""
    if not current_user.provider_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not registered as provider"
        )
    
    result = await db.execute(
        select(Provider).where(Provider.id == current_user.provider_id)
    )
    provider = result.scalar_one_or_none()
    
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found"
        )
    
    if vram_allocated_gb > provider.gpu_vram_total_gb:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot allocate more VRAM than available"
        )
    
    provider.zpu_allocated_gb = vram_allocated_gb
    provider.gpu_vram_available_gb = vram_allocated_gb
    await db.commit()
    
    return {"status": "ok", "vram_allocated_gb": vram_allocated_gb}


@router.post("/register", response_model=ProviderRegisterResponse)
async def register_provider(
    request: ProviderRegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new GPU provider.
    
    Returns API key and WireGuard configuration.
    """
    # Check if email already registered
    existing = await db.execute(
        select(Provider).where(Provider.email == request.email)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Generate API key
    api_key = f"zp_{secrets.token_hex(24)}"
    
    # Create provider
    provider = Provider(
        name=request.name,
        email=request.email,
        api_key=api_key,
        gpu_vendor=request.gpu_vendor,
        gpu_model=request.gpu_model,
        gpu_vram_total_gb=request.gpu_vram_total_gb,
        gpu_vram_available_gb=request.gpu_vram_total_gb,
        zpu_allocated_gb=request.zpu_allocated_gb,
        status=ProviderStatus.PENDING,
    )
    
    db.add(provider)
    await db.commit()
    await db.refresh(provider)
    
    # Generate WireGuard config (placeholder - real implementation later)
    wg_config = f"""[Interface]
PrivateKey = <GENERATED_ON_PROVIDER>
Address = 10.10.0.{provider.id + 10}/24
DNS = 1.1.1.1

[Peer]
PublicKey = <ZMESH_SERVER_PUBKEY>
Endpoint = mesh.zyoralabs.com:51820
AllowedIPs = 10.10.0.0/24
PersistentKeepalive = 25
"""
    
    return ProviderRegisterResponse(
        provider_id=provider.id,
        api_key=api_key,
        wireguard_config=wg_config,
        message="Registration successful. Run zmesh-provider connect to join the mesh."
    )


@router.post("/heartbeat")
async def provider_heartbeat(
    request: ProviderHeartbeatRequest,
    api_key: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Provider heartbeat - updates status and VRAM availability.
    
    Should be called every 30 seconds by provider agent.
    """
    # Find provider by API key
    result = await db.execute(
        select(Provider).where(Provider.api_key == api_key)
    )
    provider = result.scalar_one_or_none()
    
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    # Update provider status
    provider.gpu_vram_available_gb = request.gpu_vram_available_gb
    provider.last_heartbeat = datetime.utcnow()
    provider.status = ProviderStatus.BUSY if request.current_jobs else ProviderStatus.ONLINE
    
    await db.commit()
    
    return {"status": "ok", "provider_status": provider.status.value}


@router.get("/online", response_model=OnlineProvidersResponse)
async def get_online_providers(db: AsyncSession = Depends(get_db)):
    """
    Get all online providers and total available ZPU.
    """
    result = await db.execute(
        select(Provider).where(
            Provider.status.in_([ProviderStatus.ONLINE, ProviderStatus.BUSY]),
            Provider.is_active == True
        )
    )
    providers = result.scalars().all()
    
    total_zpu = sum(p.zpu_allocated_gb for p in providers if p.status == ProviderStatus.ONLINE)
    
    return OnlineProvidersResponse(
        total_online=len(providers),
        total_zpu_available_gb=total_zpu,
        providers=[
            ProviderStatusResponse(
                id=p.id,
                name=p.name,
                gpu_model=p.gpu_model,
                gpu_vram_total_gb=p.gpu_vram_total_gb,
                zpu_allocated_gb=p.zpu_allocated_gb,
                status=p.status.value,
                reputation_score=p.reputation_score,
                total_earnings_inr=p.total_earnings_inr,
            )
            for p in providers
        ]
    )


@router.get("/{provider_id}", response_model=ProviderStatusResponse)
async def get_provider(provider_id: int, db: AsyncSession = Depends(get_db)):
    """Get provider details by ID."""
    result = await db.execute(
        select(Provider).where(Provider.id == provider_id)
    )
    provider = result.scalar_one_or_none()
    
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found"
        )
    
    return ProviderStatusResponse(
        id=provider.id,
        name=provider.name,
        gpu_model=provider.gpu_model,
        gpu_vram_total_gb=provider.gpu_vram_total_gb,
        zpu_allocated_gb=provider.zpu_allocated_gb,
        status=provider.status.value,
        reputation_score=provider.reputation_score,
        total_earnings_inr=provider.total_earnings_inr,
    )
