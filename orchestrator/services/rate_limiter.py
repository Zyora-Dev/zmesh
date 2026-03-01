"""
Rate Limiting & IP Ban Service

Prevents abuse on register and login endpoints.
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete

from orchestrator.models.auth import IPBan, LoginAttempt, RegisterAttempt


# Rate limit settings (relaxed for development)
LOGIN_MAX_ATTEMPTS = 10         # Max failed logins
LOGIN_WINDOW_MINUTES = 5        # Within this window
LOGIN_BAN_MINUTES = 5           # Ban duration after exceeding

REGISTER_MAX_ATTEMPTS = 20      # Max register attempts (high for dev)
REGISTER_WINDOW_MINUTES = 5     # Within this window
REGISTER_BAN_HOURS = 1          # Ban duration after exceeding


class RateLimiter:
    """Rate limiting and IP ban management."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ============ IP Ban Checks ============
    
    async def is_ip_banned(self, ip_address: str) -> bool:
        """Check if IP is currently banned."""
        result = await self.db.execute(
            select(IPBan).where(
                IPBan.ip_address == ip_address
            )
        )
        ban = result.scalar_one_or_none()
        
        if not ban:
            return False
        
        # Check if ban has expired
        if ban.expires_at and ban.expires_at < datetime.utcnow():
            # Ban expired, remove it
            await self.db.delete(ban)
            await self.db.commit()
            return False
        
        return True
    
    async def ban_ip(
        self, 
        ip_address: str, 
        reason: str, 
        duration_minutes: Optional[int] = None
    ):
        """Ban an IP address."""
        expires_at = None
        if duration_minutes:
            expires_at = datetime.utcnow() + timedelta(minutes=duration_minutes)
        
        # Check if already banned
        result = await self.db.execute(
            select(IPBan).where(IPBan.ip_address == ip_address)
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            existing.reason = reason
            existing.expires_at = expires_at
            existing.banned_at = datetime.utcnow()
        else:
            ban = IPBan(
                ip_address=ip_address,
                reason=reason,
                expires_at=expires_at
            )
            self.db.add(ban)
        
        await self.db.commit()
    
    async def unban_ip(self, ip_address: str):
        """Remove IP ban."""
        await self.db.execute(
            delete(IPBan).where(IPBan.ip_address == ip_address)
        )
        await self.db.commit()
    
    # ============ Login Rate Limiting ============
    
    async def record_login_attempt(
        self, 
        ip_address: str, 
        email: Optional[str] = None,
        success: bool = False,
        user_agent: Optional[str] = None
    ):
        """Record a login attempt."""
        attempt = LoginAttempt(
            ip_address=ip_address,
            email=email,
            success=success,
            user_agent=user_agent
        )
        self.db.add(attempt)
        await self.db.commit()
        
        # Check if should ban
        if not success:
            await self._check_login_rate_limit(ip_address)
    
    async def _check_login_rate_limit(self, ip_address: str):
        """Check if IP has exceeded login rate limit."""
        window_start = datetime.utcnow() - timedelta(minutes=LOGIN_WINDOW_MINUTES)
        
        result = await self.db.execute(
            select(func.count(LoginAttempt.id)).where(
                LoginAttempt.ip_address == ip_address,
                LoginAttempt.success == False,
                LoginAttempt.attempted_at >= window_start
            )
        )
        failed_count = result.scalar()
        
        if failed_count >= LOGIN_MAX_ATTEMPTS:
            await self.ban_ip(
                ip_address,
                f"Too many failed login attempts ({failed_count})",
                LOGIN_BAN_MINUTES
            )
    
    async def get_login_attempts_count(self, ip_address: str) -> int:
        """Get recent failed login attempts count."""
        window_start = datetime.utcnow() - timedelta(minutes=LOGIN_WINDOW_MINUTES)
        
        result = await self.db.execute(
            select(func.count(LoginAttempt.id)).where(
                LoginAttempt.ip_address == ip_address,
                LoginAttempt.success == False,
                LoginAttempt.attempted_at >= window_start
            )
        )
        return result.scalar()
    
    # ============ Register Rate Limiting ============
    
    async def record_register_attempt(
        self, 
        ip_address: str, 
        email: Optional[str] = None,
        mobile: Optional[str] = None,
        success: bool = False
    ):
        """Record a registration attempt."""
        attempt = RegisterAttempt(
            ip_address=ip_address,
            email=email,
            mobile=mobile,
            success=success
        )
        self.db.add(attempt)
        await self.db.commit()
        
        # Check if should ban
        await self._check_register_rate_limit(ip_address)
    
    async def _check_register_rate_limit(self, ip_address: str):
        """Check if IP has exceeded registration rate limit."""
        window_start = datetime.utcnow() - timedelta(minutes=REGISTER_WINDOW_MINUTES)
        
        result = await self.db.execute(
            select(func.count(RegisterAttempt.id)).where(
                RegisterAttempt.ip_address == ip_address,
                RegisterAttempt.attempted_at >= window_start
            )
        )
        attempt_count = result.scalar()
        
        if attempt_count >= REGISTER_MAX_ATTEMPTS:
            await self.ban_ip(
                ip_address,
                f"Too many registration attempts ({attempt_count})",
                REGISTER_BAN_HOURS * 60
            )
    
    async def get_register_attempts_count(self, ip_address: str) -> int:
        """Get recent registration attempts count."""
        window_start = datetime.utcnow() - timedelta(minutes=REGISTER_WINDOW_MINUTES)
        
        result = await self.db.execute(
            select(func.count(RegisterAttempt.id)).where(
                RegisterAttempt.ip_address == ip_address,
                RegisterAttempt.attempted_at >= window_start
            )
        )
        return result.scalar()
    
    # ============ Cleanup ============
    
    async def cleanup_old_attempts(self, days: int = 30):
        """Remove old attempt records."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        await self.db.execute(
            delete(LoginAttempt).where(LoginAttempt.attempted_at < cutoff)
        )
        await self.db.execute(
            delete(RegisterAttempt).where(RegisterAttempt.attempted_at < cutoff)
        )
        await self.db.commit()
