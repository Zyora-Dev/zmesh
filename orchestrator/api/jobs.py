"""
Jobs API Endpoints

Handles job submission, status, and VRAM allocation.
"""

from datetime import datetime
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from orchestrator.core.database import get_db
from orchestrator.core.config import get_settings
from orchestrator.models import Job, JobStatus, Provider, ProviderStatus, User

router = APIRouter(prefix="/jobs", tags=["jobs"])
settings = get_settings()


# ============ Schemas ============

class JobSubmitRequest(BaseModel):
    """Request to submit a new job."""
    zpu_required_gb: float
    container_image: Optional[str] = "ubuntu:22.04"


class JobSubmitResponse(BaseModel):
    """Response after job submission."""
    job_id: str
    status: str
    zpu_required_gb: float
    estimated_cost_per_hour_inr: float
    message: str


class JobStatusResponse(BaseModel):
    """Job status with access details."""
    job_id: str
    status: str
    zpu_required_gb: float
    provider_allocations: Optional[dict]
    ssh_host: Optional[str]
    ssh_port: Optional[int]
    ssh_user: Optional[str]
    ssh_password: Optional[str]
    duration_seconds: int
    total_cost_inr: float
    created_at: datetime
    started_at: Optional[datetime]
    error_message: Optional[str]


class ProviderAllocation(BaseModel):
    """Single provider allocation for a job."""
    provider_id: int
    provider_name: str
    gpu_model: str
    allocated_gb: float


class JobAllocationResponse(BaseModel):
    """Detailed allocation info for a job."""
    job_id: str
    total_zpu_gb: float
    allocations: List[ProviderAllocation]


# ============ VRAM Slicing Logic ============

async def allocate_providers(
    db: AsyncSession, 
    required_gb: float
) -> dict:
    """
    VRAM Slicing Algorithm
    
    Find optimal combination of providers to fulfill ZPU requirement.
    Returns: {provider_id: allocated_gb, ...}
    """
    # Get all online providers sorted by available VRAM (largest first)
    result = await db.execute(
        select(Provider).where(
            Provider.status == ProviderStatus.ONLINE,
            Provider.is_active == True,
            Provider.zpu_allocated_gb > 0
        ).order_by(Provider.zpu_allocated_gb.desc())
    )
    providers = result.scalars().all()
    
    if not providers:
        return None
    
    allocations = {}
    remaining = required_gb
    
    for provider in providers:
        if remaining <= 0:
            break
        
        # Allocate what this provider can offer
        available = provider.zpu_allocated_gb
        allocate = min(available, remaining)
        
        if allocate > 0:
            allocations[provider.id] = allocate
            remaining -= allocate
    
    # Check if we fulfilled the requirement
    if remaining > 0:
        return None  # Not enough ZPU available
    
    return allocations


# ============ Endpoints ============

@router.post("/submit", response_model=JobSubmitResponse)
async def submit_job(
    request: JobSubmitRequest,
    api_key: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Submit a new compute job.
    
    Allocates providers based on VRAM requirement (VRAM slicing).
    """
    # Verify user API key
    result = await db.execute(
        select(User).where(User.api_key == api_key, User.is_active == True)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    # Calculate estimated cost
    hourly_cost = request.zpu_required_gb * settings.ZPU_RATE_INR
    
    # Check user balance (need at least 1 hour worth)
    if user.balance_inr < hourly_cost:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Insufficient balance. Need ₹{hourly_cost:.2f} for 1 hour, have ₹{user.balance_inr:.2f}"
        )
    
    # Try to allocate providers
    allocations = await allocate_providers(db, request.zpu_required_gb)
    
    if not allocations:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Not enough ZPU available. Requested {request.zpu_required_gb}GB"
        )
    
    # Create job
    job_id = str(uuid.uuid4())
    job = Job(
        job_id=job_id,
        user_id=user.id,
        zpu_required_gb=request.zpu_required_gb,
        container_image=request.container_image,
        provider_allocations=allocations,
        status=JobStatus.ALLOCATING,
    )
    
    db.add(job)
    
    # Mark allocated providers as busy
    for provider_id in allocations.keys():
        result = await db.execute(
            select(Provider).where(Provider.id == provider_id)
        )
        provider = result.scalar_one()
        provider.status = ProviderStatus.BUSY
    
    await db.commit()
    await db.refresh(job)
    
    return JobSubmitResponse(
        job_id=job_id,
        status=job.status.value,
        zpu_required_gb=request.zpu_required_gb,
        estimated_cost_per_hour_inr=hourly_cost,
        message=f"Job queued. Allocated {len(allocations)} provider(s) for {request.zpu_required_gb}GB ZPU."
    )


@router.get("/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str, db: AsyncSession = Depends(get_db)):
    """Get job status and access details."""
    result = await db.execute(
        select(Job).where(Job.job_id == job_id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    return JobStatusResponse(
        job_id=job.job_id,
        status=job.status.value,
        zpu_required_gb=job.zpu_required_gb,
        provider_allocations=job.provider_allocations,
        ssh_host=job.ssh_host,
        ssh_port=job.ssh_port,
        ssh_user=job.ssh_user,
        ssh_password=job.ssh_password,
        duration_seconds=job.duration_seconds,
        total_cost_inr=job.total_cost_inr,
        created_at=job.created_at,
        started_at=job.started_at,
        error_message=job.error_message,
    )


@router.get("/{job_id}/allocation", response_model=JobAllocationResponse)
async def get_job_allocation(job_id: str, db: AsyncSession = Depends(get_db)):
    """Get detailed provider allocation for a job (VRAM slicing breakdown)."""
    result = await db.execute(
        select(Job).where(Job.job_id == job_id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    allocations = []
    total_gb = 0
    
    if job.provider_allocations:
        for provider_id, allocated_gb in job.provider_allocations.items():
            result = await db.execute(
                select(Provider).where(Provider.id == int(provider_id))
            )
            provider = result.scalar_one_or_none()
            if provider:
                allocations.append(ProviderAllocation(
                    provider_id=provider.id,
                    provider_name=provider.name,
                    gpu_model=provider.gpu_model,
                    allocated_gb=allocated_gb,
                ))
                total_gb += allocated_gb
    
    return JobAllocationResponse(
        job_id=job_id,
        total_zpu_gb=total_gb,
        allocations=allocations,
    )


@router.post("/{job_id}/cancel")
async def cancel_job(
    job_id: str, 
    api_key: str,
    db: AsyncSession = Depends(get_db)
):
    """Cancel a running job."""
    # Verify user
    result = await db.execute(
        select(User).where(User.api_key == api_key)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    # Find job
    result = await db.execute(
        select(Job).where(Job.job_id == job_id, Job.user_id == user.id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    if job.status in [JobStatus.COMPLETED, JobStatus.CANCELLED, JobStatus.FAILED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job already {job.status.value}"
        )
    
    # Cancel job
    job.status = JobStatus.CANCELLED
    job.completed_at = datetime.utcnow()
    
    # Release providers
    if job.provider_allocations:
        for provider_id in job.provider_allocations.keys():
            result = await db.execute(
                select(Provider).where(Provider.id == int(provider_id))
            )
            provider = result.scalar_one_or_none()
            if provider:
                provider.status = ProviderStatus.ONLINE
    
    await db.commit()
    
    return {"status": "cancelled", "job_id": job_id}
