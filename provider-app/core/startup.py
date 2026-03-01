"""
Startup Registration

Registers ZMESH Connector to run on system startup.
Works on Windows, macOS, and Linux.
"""

import os
import sys
import platform
from pathlib import Path


class StartupManager:
    """
    Manages auto-start on system boot.
    
    - Windows: Registry or Startup folder
    - macOS: LaunchAgents plist
    - Linux: systemd user service or autostart desktop file
    """
    
    APP_NAME = "ZMeshConnector"
    
    def __init__(self):
        self.system = platform.system().lower()
        self.executable = sys.executable
        self.script_path = Path(__file__).parent.parent / "agent.py"
    
    def is_enabled(self) -> bool:
        """Check if auto-start is enabled."""
        if self.system == "windows":
            return self._windows_is_enabled()
        elif self.system == "darwin":
            return self._macos_is_enabled()
        else:
            return self._linux_is_enabled()
    
    def enable(self) -> bool:
        """Enable auto-start."""
        try:
            if self.system == "windows":
                return self._windows_enable()
            elif self.system == "darwin":
                return self._macos_enable()
            else:
                return self._linux_enable()
        except Exception as e:
            print(f"❌ Failed to enable startup: {e}")
            return False
    
    def disable(self) -> bool:
        """Disable auto-start."""
        try:
            if self.system == "windows":
                return self._windows_disable()
            elif self.system == "darwin":
                return self._macos_disable()
            else:
                return self._linux_disable()
        except Exception as e:
            print(f"❌ Failed to disable startup: {e}")
            return False
    
    # ============ Windows ============
    
    def _windows_startup_path(self) -> Path:
        """Get Windows Startup folder path."""
        return Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup"
    
    def _windows_shortcut_path(self) -> Path:
        return self._windows_startup_path() / f"{self.APP_NAME}.bat"
    
    def _windows_is_enabled(self) -> bool:
        return self._windows_shortcut_path().exists()
    
    def _windows_enable(self) -> bool:
        # Create a batch file in Startup folder
        bat_content = f'''@echo off
cd /d "{self.script_path.parent}"
"{self.executable}" "{self.script_path}"
'''
        self._windows_shortcut_path().write_text(bat_content)
        print(f"✅ Added to Windows Startup")
        return True
    
    def _windows_disable(self) -> bool:
        shortcut = self._windows_shortcut_path()
        if shortcut.exists():
            shortcut.unlink()
            print("✅ Removed from Windows Startup")
        return True
    
    # ============ macOS ============
    
    def _macos_plist_path(self) -> Path:
        return Path.home() / "Library/LaunchAgents/com.zyoralabs.zmesh-connector.plist"
    
    def _macos_is_enabled(self) -> bool:
        return self._macos_plist_path().exists()
    
    def _macos_enable(self) -> bool:
        plist_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.zyoralabs.zmesh-connector</string>
    <key>ProgramArguments</key>
    <array>
        <string>{self.executable}</string>
        <string>{self.script_path}</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>{Path.home()}/.zmesh/agent.log</string>
    <key>StandardErrorPath</key>
    <string>{Path.home()}/.zmesh/agent.error.log</string>
</dict>
</plist>
'''
        plist_path = self._macos_plist_path()
        plist_path.parent.mkdir(parents=True, exist_ok=True)
        plist_path.write_text(plist_content)
        
        # Load the agent
        os.system(f"launchctl load {plist_path}")
        print("✅ Added to macOS Login Items")
        return True
    
    def _macos_disable(self) -> bool:
        plist_path = self._macos_plist_path()
        if plist_path.exists():
            os.system(f"launchctl unload {plist_path}")
            plist_path.unlink()
            print("✅ Removed from macOS Login Items")
        return True
    
    # ============ Linux ============
    
    def _linux_autostart_path(self) -> Path:
        return Path.home() / ".config/autostart/zmesh-connector.desktop"
    
    def _linux_is_enabled(self) -> bool:
        return self._linux_autostart_path().exists()
    
    def _linux_enable(self) -> bool:
        desktop_content = f'''[Desktop Entry]
Type=Application
Name=ZMESH Connector
Comment=ZMESH GPU Provider Agent
Exec={self.executable} {self.script_path}
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
'''
        autostart_path = self._linux_autostart_path()
        autostart_path.parent.mkdir(parents=True, exist_ok=True)
        autostart_path.write_text(desktop_content)
        print("✅ Added to Linux autostart")
        return True
    
    def _linux_disable(self) -> bool:
        autostart_path = self._linux_autostart_path()
        if autostart_path.exists():
            autostart_path.unlink()
            print("✅ Removed from Linux autostart")
        return True


# ============ Quick functions ============

def enable_autostart():
    """Enable auto-start."""
    manager = StartupManager()
    return manager.enable()


def disable_autostart():
    """Disable auto-start."""
    manager = StartupManager()
    return manager.disable()


def is_autostart_enabled() -> bool:
    """Check if auto-start is enabled."""
    manager = StartupManager()
    return manager.is_enabled()


if __name__ == "__main__":
    import sys
    
    manager = StartupManager()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "enable":
            manager.enable()
        elif sys.argv[1] == "disable":
            manager.disable()
        elif sys.argv[1] == "status":
            status = "enabled" if manager.is_enabled() else "disabled"
            print(f"Autostart is {status}")
    else:
        print("Usage: startup.py [enable|disable|status]")
