"""
ZMESH Connector Agent - Full Application

Combines:
- Hardware detection
- Server connection & heartbeat
- System tray icon
- Auto-startup registration
"""

import asyncio
import signal
import sys
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from core.hardware import HardwareDetector, GPUInfo
from core.tray import create_tray
from core.startup import StartupManager
from agent import ZMeshAgent, Config, AgentStatus


class ZMeshConnectorApp:
    """
    Complete Connector Application.
    
    Orchestrates all components:
    - Agent (heartbeat, commands)
    - Tray icon (status display)
    - Startup (auto-run on boot)
    """
    
    def __init__(self):
        self.config = Config()
        self.agent = ZMeshAgent(self.config)
        self.startup = StartupManager()
        
        # Create tray with callbacks
        self.tray = create_tray(
            on_quit=self._on_quit,
            on_pause=self._on_pause,
            on_resume=self._on_resume,
            dashboard_url=f"{self.config.server_url.replace('http://localhost:8000', 'https://mesh.zyoralabs.com')}"
        )
        
        # Connect agent callbacks to tray
        self.agent.on_status_change = self._on_status_change
        self.agent.on_hardware_detected = self._on_hardware_detected
        
        self._running = False
    
    def _on_status_change(self, status: AgentStatus):
        """Update tray when agent status changes."""
        self.tray.update_status(status.value)
    
    def _on_hardware_detected(self, gpu: GPUInfo):
        """Update tray when hardware is detected."""
        self.tray.update_info(
            gpu_name=f"{gpu.name} ({gpu.vram_total_gb:.0f}GB)"
        )
    
    def _on_quit(self):
        """Handle quit from tray menu."""
        print("📤 Quit requested from tray")
        self._running = False
    
    def _on_pause(self):
        """Handle pause from tray menu."""
        print("⏸️ Pause requested from tray")
        self.agent._set_status(AgentStatus.PAUSED)
    
    def _on_resume(self):
        """Handle resume from tray menu."""
        print("▶️ Resume requested from tray")
        self.agent._set_status(AgentStatus.ONLINE)
    
    async def run(self):
        """Run the application."""
        self._running = True
        
        # Handle signals
        def signal_handler(sig, frame):
            print("\n⏹️ Stopping...")
            self._running = False
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # First-time setup if needed
        if not self.config.is_configured:
            await self._first_time_setup()
            if not self.config.is_configured:
                print("❌ Setup cancelled")
                return
        
        print()
        print("=" * 50)
        print("  ZMESH Connector Agent")
        print("=" * 50)
        print()
        
        # Start tray icon
        self.tray.start()
        
        # Offer to enable autostart
        if not self.startup.is_enabled():
            print("💡 Tip: Enable auto-start so agent runs on boot")
            response = input("   Enable auto-start? [Y/n]: ").strip().lower()
            if response != 'n':
                self.startup.enable()
        
        print()
        
        # Start agent
        try:
            await self.agent.start()
        finally:
            self.tray.stop()
            await self.agent.stop()
    
    async def _first_time_setup(self):
        """First-time setup wizard."""
        print()
        print("=" * 50)
        print("  ZMESH Connector - First Time Setup")
        print("=" * 50)
        print()
        print("  Welcome! Let's connect your GPU to ZMESH.")
        print()
        print("  Don't have an API key?")
        print("  Sign up at: https://mesh.zyoralabs.com")
        print()
        
        # Get API key
        api_key = input("  Enter your Provider API Key: ").strip()
        
        if not api_key:
            return
        
        if not api_key.startswith("zp_"):
            print("  ❌ Invalid API key format (should start with 'zp_')")
            return
        
        # Server URL (optional, for dev)
        print()
        print(f"  Server URL (default: {self.config.server_url})")
        server_url = input("  Press Enter to use default, or enter URL: ").strip()
        
        # Configure
        self.agent.configure(api_key, server_url if server_url else None)
        
        print()
        print("  ✅ Configuration saved!")
        print()


async def main():
    """Main entry point."""
    app = ZMeshConnectorApp()
    await app.run()


if __name__ == "__main__":
    asyncio.run(main())
