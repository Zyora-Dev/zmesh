"""
System Tray Icon for ZMESH Connector Agent

Lightweight tray icon using pystray.
Shows status and provides quick actions.
"""

import threading
import webbrowser
from typing import Callable, Optional

try:
    import pystray
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False
    print("⚠️ System tray not available (install pystray and pillow)")


class TrayIcon:
    """
    System tray icon manager.
    
    Provides:
    - Status indicator (green/yellow/red)
    - Right-click menu
    - Quick actions
    """
    
    # Colors for status
    COLORS = {
        "online": "#22c55e",      # Green
        "busy": "#eab308",        # Yellow
        "paused": "#6b7280",      # Gray
        "offline": "#ef4444",     # Red
        "connecting": "#3b82f6",  # Blue
    }
    
    def __init__(
        self,
        on_quit: Optional[Callable] = None,
        on_pause: Optional[Callable] = None,
        on_resume: Optional[Callable] = None,
        dashboard_url: str = "https://mesh.zyoralabs.com"
    ):
        self.on_quit = on_quit
        self.on_pause = on_pause
        self.on_resume = on_resume
        self.dashboard_url = dashboard_url
        
        self.status = "offline"
        self.gpu_name = "Detecting..."
        self.allocated_gb = 0
        self.current_job = None
        
        self.icon = None
        self._thread = None
    
    def _create_icon_image(self, color: str, size: int = 64) -> 'Image':
        """Create a simple colored icon."""
        image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Draw a filled circle
        margin = size // 8
        draw.ellipse(
            [margin, margin, size - margin, size - margin],
            fill=color
        )
        
        # Draw "Z" letter
        font_size = size // 2
        draw.text(
            (size // 2, size // 2),
            "Z",
            fill="white",
            anchor="mm"
        )
        
        return image
    
    def _get_menu(self) -> 'pystray.Menu':
        """Build the right-click menu."""
        status_text = f"● {self.status.upper()}"
        
        items = [
            pystray.MenuItem(status_text, None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(f"GPU: {self.gpu_name}", None, enabled=False),
            pystray.MenuItem(f"Allocated: {self.allocated_gb} GB", None, enabled=False),
        ]
        
        if self.current_job:
            items.append(pystray.MenuItem(f"Job: {self.current_job[:8]}...", None, enabled=False))
        
        items.extend([
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("📊 Open Dashboard", self._open_dashboard),
            pystray.Menu.SEPARATOR,
        ])
        
        # Pause/Resume based on status
        if self.status in ["online", "busy"]:
            items.append(pystray.MenuItem("⏸️ Pause", self._pause))
        elif self.status == "paused":
            items.append(pystray.MenuItem("▶️ Resume", self._resume))
        
        items.extend([
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("🚪 Quit", self._quit),
        ])
        
        return pystray.Menu(*items)
    
    def _open_dashboard(self, icon, item):
        """Open dashboard in browser."""
        webbrowser.open(self.dashboard_url)
    
    def _pause(self, icon, item):
        """Pause the agent."""
        if self.on_pause:
            self.on_pause()
    
    def _resume(self, icon, item):
        """Resume the agent."""
        if self.on_resume:
            self.on_resume()
    
    def _quit(self, icon, item):
        """Quit the agent."""
        if self.on_quit:
            self.on_quit()
        self.stop()
    
    def update_status(self, status: str):
        """Update the status and icon color."""
        self.status = status
        if self.icon:
            color = self.COLORS.get(status, self.COLORS["offline"])
            self.icon.icon = self._create_icon_image(color)
            self.icon.menu = self._get_menu()
    
    def update_info(self, gpu_name: str = None, allocated_gb: float = None, current_job: str = None):
        """Update display info."""
        if gpu_name is not None:
            self.gpu_name = gpu_name
        if allocated_gb is not None:
            self.allocated_gb = allocated_gb
        if current_job is not None:
            self.current_job = current_job
        
        if self.icon:
            self.icon.menu = self._get_menu()
    
    def start(self):
        """Start the tray icon in a separate thread."""
        if not HAS_TRAY:
            print("⚠️ System tray not available")
            return
        
        color = self.COLORS.get(self.status, self.COLORS["offline"])
        image = self._create_icon_image(color)
        
        self.icon = pystray.Icon(
            "zmesh",
            image,
            "ZMESH Connector",
            menu=self._get_menu()
        )
        
        # Run in separate thread
        self._thread = threading.Thread(target=self.icon.run, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stop the tray icon."""
        if self.icon:
            self.icon.stop()


# ============ Headless mode (no tray) ============

class HeadlessTray:
    """Dummy tray for systems without GUI."""
    
    def __init__(self, **kwargs):
        pass
    
    def update_status(self, status: str):
        pass
    
    def update_info(self, **kwargs):
        pass
    
    def start(self):
        print("ℹ️ Running in headless mode (no system tray)")
    
    def stop(self):
        pass


def create_tray(**kwargs) -> TrayIcon:
    """Create appropriate tray based on availability."""
    if HAS_TRAY:
        return TrayIcon(**kwargs)
    else:
        return HeadlessTray(**kwargs)
