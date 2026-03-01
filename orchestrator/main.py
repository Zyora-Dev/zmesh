"""
ZMESH Orchestrator

Main FastAPI application for the ZPU mesh network.
"""

from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from orchestrator.core.config import get_settings
from orchestrator.core.database import init_db
from orchestrator.api import providers_router, jobs_router, users_router, auth_router

settings = get_settings()

# Static files directory
STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    print("🚀 Starting ZMESH Orchestrator...")
    await init_db()
    print("✅ Database initialized")
    yield
    # Shutdown
    print("👋 Shutting down ZMESH Orchestrator...")


app = FastAPI(
    title="ZMESH Orchestrator",
    description="""
    **ZMESH** - Decentralized ZPU Mesh Network
    
    The first VRAM-slicing GPU rental network. 
    Rent fractional GPU compute from gamers, YouTubers, and agencies worldwide.
    
    ## Features
    - **VRAM Slicing**: Request any amount (e.g., 24GB = 4+6+8+6 from multiple providers)
    - **ZPU Abstraction**: Any hardware → unified compute units  
    - **Provider Network**: Anyone with NVIDIA/AMD GPU can earn
    - **Pay per use**: ₹5/GB/hour
    
    ## Quick Start
    1. Register: `POST /users/register`
    2. Get API key
    3. Submit job: `POST /jobs/submit?api_key=...`
    4. Get SSH access to your container
    
    ---
    **Zyora Labs** | [zyoralabs.com](https://zyoralabs.com)
    """,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(providers_router)
app.include_router(jobs_router)
app.include_router(users_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "ZMESH Orchestrator",
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/stats")
async def stats():
    """Network statistics."""
    # TODO: Implement real stats from database
    return {
        "total_providers": 0,
        "online_providers": 0,
        "total_zpu_available_gb": 0,
        "total_jobs_completed": 0,
        "platform_version": settings.APP_VERSION,
    }


# Dashboard route
@app.get("/dashboard")
async def dashboard():
    """Serve the provider dashboard."""
    return FileResponse(STATIC_DIR / "index.html")


# Mount static files (CSS, JS) - must be after other routes
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def run():
    """Run the server."""
    import uvicorn
    uvicorn.run(
        "orchestrator.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )


if __name__ == "__main__":
    run()
