"""
ZMESH Connector Agent

Lightweight background agent that connects provider's GPU to the mesh.
- Auto-detects hardware
- Sends heartbeat every 30s
- Receives commands from dashboard
- System tray icon for status

Designed to be portable, reliable, and minimal.
"""

import asyncio
import json
import platform
import signal
import sys
import time
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, Callable

import httpx

# Local imports
from core.hardware import HardwareDetector, detect_hardware


class AgentStatus(str, Enum):
    NOT_CONFIGURED = "not_configured"
    CONNECTING = "connecting"
    ONLINE = "online"
    BUSY = "busy"
    PAUSED = "paused"
    OFFLINE = "offline"


class Config:
    """Manages agent configuration stored locally."""
    
    def __init__(self):
        self.config_dir = Path.home() / ".zmesh"
        self.config_file = self.config_dir / "config.json"
        self._data = self._load()
    
    def _load(self) -> dict:
        """Load config from file."""
        if self.config_file.exists():
            try:
                return json.loads(self.config_file.read_text())
            except json.JSONDecodeError:
                pass
        return {}
    
    def save(self):
        """Save config to file."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file.write_text(json.dumps(self._data, indent=2))
    
    @property
    def api_key(self) -> Optional[str]:
        return self._data.get("api_key")
    
    @api_key.setter
    def api_key(self, value: str):
        self._data["api_key"] = value
        self._data["configured_at"] = datetime.utcnow().isoformat()
        self.save()
    
    @property
    def server_url(self) -> str:
        return self._data.get("server_url", "http://localhost:8000")
    
    @server_url.setter
    def server_url(self, value: str):
        self._data["server_url"] = value
        self.save()
    
    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)
    
    def clear(self):
        """Clear all config."""
        self._data = {}
        if self.config_file.exists():
            self.config_file.unlink()


class ZMeshAgent:
    """
    Main connector agent.
    
    Lightweight, reliable connection to ZMESH network.
    """
    
    VERSION = "1.0.0"
    HEARTBEAT_INTERVAL = 30  # seconds
    RECONNECT_DELAY = 5  # seconds
    MAX_RECONNECT_DELAY = 60  # max backoff
    
    def __init__(self, config: Config):
        self.config = config
        self.status = AgentStatus.NOT_CONFIGURED if not config.is_configured else AgentStatus.OFFLINE
        self.hardware_info = None
        self.current_job = None
        self.allocated_gb = 0.0  # Set by server
        self.is_running = False
        self.reconnect_delay = self.RECONNECT_DELAY
        
        # Callbacks for UI updates
        self.on_status_change: Optional[Callable] = None
        self.on_hardware_detected: Optional[Callable] = None
        
        # HTTP client
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def start(self):
        """Start the agent."""
        if not self.config.is_configured:
            print("❌ Not configured. Please set API key first.")
            return
        
        self.is_running = True
        print(f"🚀 ZMESH Connector Agent v{self.VERSION}")
        print(f"   Server: {self.config.server_url}")
        
        # Detect hardware
        await self._detect_hardware()
        
        # Start heartbeat loop
        await self._run_loop()
    
    async def stop(self):
        """Stop the agent."""
        self.is_running = False
        self._set_status(AgentStatus.OFFLINE)
        await self.client.aclose()
        print("👋 Agent stopped")
    
    def _set_status(self, status: AgentStatus):
        """Update status and notify UI."""
        if self.status != status:
            self.status = status
            print(f"   Status: {status.value}")
            if self.on_status_change:
                self.on_status_change(status)
    
    async def _detect_hardware(self):
        """Detect GPU hardware."""
        print("🔍 Detecting hardware...")
        
        try:
            detector = HardwareDetector()
            gpus = detector.detect_all()
            
            if gpus:
                self.hardware_info = gpus[0]  # Primary GPU
                print(f"   ✅ Found: {self.hardware_info}")
                if self.on_hardware_detected:
                    self.on_hardware_detected(self.hardware_info)
            else:
                print("   ⚠️ No GPU detected, running in CPU mode")
                self.hardware_info = None
        except Exception as e:
            print(f"   ❌ Hardware detection failed: {e}")
            self.hardware_info = None
    
    async def _run_loop(self):
        """Main heartbeat loop with auto-reconnect."""
        print("🔄 Starting heartbeat loop...")
        
        while self.is_running:
            try:
                # Send heartbeat
                success = await self._send_heartbeat()
                
                if success:
                    self._set_status(AgentStatus.ONLINE if not self.current_job else AgentStatus.BUSY)
                    self.reconnect_delay = self.RECONNECT_DELAY  # Reset backoff
                else:
                    self._set_status(AgentStatus.OFFLINE)
                
                # Wait for next heartbeat
                await asyncio.sleep(self.HEARTBEAT_INTERVAL)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"   ❌ Error: {e}")
                self._set_status(AgentStatus.OFFLINE)
                
                # Exponential backoff
                print(f"   ⏳ Reconnecting in {self.reconnect_delay}s...")
                await asyncio.sleep(self.reconnect_delay)
                self.reconnect_delay = min(self.reconnect_delay * 2, self.MAX_RECONNECT_DELAY)
    
    async def _send_heartbeat(self) -> bool:
        """Send heartbeat to server."""
        if not self.config.api_key:
            return False
        
        payload = {
            "gpu_vram_available_gb": self.hardware_info.vram_available_gb if self.hardware_info else 0,
            "current_jobs": [self.current_job] if self.current_job else [],
        }
        
        # Add hardware info on first connect or periodically
        if self.hardware_info:
            payload["hardware"] = {
                "vendor": self.hardware_info.vendor.value,
                "model": self.hardware_info.name,
                "vram_total_gb": self.hardware_info.vram_total_gb,
                "vram_available_gb": self.hardware_info.vram_available_gb,
                "vram_used_gb": self.hardware_info.vram_used_gb,
                "temperature_c": self.hardware_info.temperature_c,
                "utilization_percent": self.hardware_info.utilization_percent,
            }
        
        try:
            response = await self.client.post(
                f"{self.config.server_url}/providers/heartbeat",
                params={"api_key": self.config.api_key},
                json=payload,
            )
            
            if response.status_code == 200:
                data = response.json()
                # Check for commands from server
                if "commands" in data:
                    await self._handle_commands(data["commands"])
                return True
            elif response.status_code == 401:
                print("   ❌ Invalid API key")
                return False
            else:
                print(f"   ⚠️ Server returned {response.status_code}")
                return False
                
        except httpx.ConnectError:
            print("   ❌ Cannot connect to server")
            return False
        except Exception as e:
            print(f"   ❌ Heartbeat failed: {e}")
            return False
    
    async def _handle_commands(self, commands: list):
        """Handle commands from server."""
        for cmd in commands:
            cmd_type = cmd.get("type")
            
            if cmd_type == "SET_ALLOCATION":
                self.allocated_gb = cmd.get("value", 0)
                print(f"   📊 Allocation set to {self.allocated_gb} GB")
                
            elif cmd_type == "TURN_OFF":
                self._set_status(AgentStatus.PAUSED)
                print("   ⏸️ Paused by dashboard")
                
            elif cmd_type == "TURN_ON":
                self._set_status(AgentStatus.ONLINE)
                print("   ▶️ Resumed by dashboard")
                
            elif cmd_type == "ASSIGN_JOB":
                job_id = cmd.get("job_id")
                print(f"   📥 Job assigned: {job_id}")
                # TODO: Implement job execution
                self.current_job = job_id
                self._set_status(AgentStatus.BUSY)
                
            elif cmd_type == "CANCEL_JOB":
                print(f"   📤 Job cancelled: {self.current_job}")
                self.current_job = None
                self._set_status(AgentStatus.ONLINE)
    
    def configure(self, api_key: str, server_url: str = None):
        """Configure the agent with API key."""
        self.config.api_key = api_key
        if server_url:
            self.config.server_url = server_url
        self._set_status(AgentStatus.OFFLINE)
        print(f"✅ Configured with API key: {api_key[:10]}...")


# ============ Entry Point ============

async def main():
    """Main entry point."""
    config = Config()
    agent = ZMeshAgent(config)
    
    # Handle Ctrl+C gracefully
    def signal_handler(sig, frame):
        print("\n⏹️ Stopping agent...")
        agent.is_running = False
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Check if configured
    if not config.is_configured:
        print("=" * 50)
        print("  ZMESH Connector Agent - First Time Setup")
        print("=" * 50)
        print()
        
        # Get API key from user
        api_key = input("Enter your Provider API Key: ").strip()
        
        if not api_key.startswith("zp_"):
            print("❌ Invalid API key format. Should start with 'zp_'")
            sys.exit(1)
        
        # Optional: custom server URL
        server_url = input(f"Server URL [{config.server_url}]: ").strip()
        
        agent.configure(api_key, server_url if server_url else None)
        print()
    
    # Start agent
    try:
        await agent.start()
    finally:
        await agent.stop()


if __name__ == "__main__":
    asyncio.run(main())
