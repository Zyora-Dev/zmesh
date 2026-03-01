"""
ZMESH Hardware Detection Module

Detects GPU hardware across platforms:
- NVIDIA (nvidia-smi, pynvml)
- AMD (rocm-smi)
- Apple Silicon (system_profiler)
- Intel (future)

Works on Windows, macOS, and Linux.
"""

import subprocess
import platform
import json
import re
from dataclasses import dataclass, asdict
from typing import List, Optional
from enum import Enum


class GPUVendor(str, Enum):
    NVIDIA = "nvidia"
    AMD = "amd"
    APPLE = "apple"
    INTEL = "intel"
    UNKNOWN = "unknown"


@dataclass
class GPUInfo:
    """Information about a detected GPU."""
    vendor: GPUVendor
    name: str
    vram_total_gb: float
    vram_available_gb: float
    vram_used_gb: float
    driver_version: Optional[str] = None
    cuda_version: Optional[str] = None
    rocm_version: Optional[str] = None
    temperature_c: Optional[float] = None
    utilization_percent: Optional[float] = None
    index: int = 0
    
    def to_dict(self):
        return asdict(self)
    
    def __str__(self):
        return f"{self.vendor.value.upper()} {self.name} ({self.vram_total_gb:.1f}GB)"


class HardwareDetector:
    """
    Cross-platform GPU hardware detector.
    
    Usage:
        detector = HardwareDetector()
        gpus = detector.detect_all()
        for gpu in gpus:
            print(gpu)
    """
    
    def __init__(self):
        self.system = platform.system().lower()  # 'windows', 'darwin', 'linux'
    
    def detect_all(self) -> List[GPUInfo]:
        """Detect all GPUs on the system."""
        gpus = []
        
        # Try NVIDIA first
        nvidia_gpus = self._detect_nvidia()
        gpus.extend(nvidia_gpus)
        
        # Try AMD
        amd_gpus = self._detect_amd()
        gpus.extend(amd_gpus)
        
        # Try Apple Silicon (macOS only)
        if self.system == "darwin":
            apple_gpus = self._detect_apple()
            gpus.extend(apple_gpus)
        
        # If nothing found, try generic detection
        if not gpus:
            generic_gpus = self._detect_generic()
            gpus.extend(generic_gpus)
        
        return gpus
    
    def _run_command(self, cmd: List[str], timeout: int = 10) -> Optional[str]:
        """Run a command and return output, or None if failed."""
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            pass
        return None
    
    # ============ NVIDIA Detection ============
    
    def _detect_nvidia(self) -> List[GPUInfo]:
        """Detect NVIDIA GPUs using nvidia-smi."""
        gpus = []
        
        # Query nvidia-smi with CSV format
        output = self._run_command([
            "nvidia-smi",
            "--query-gpu=index,name,memory.total,memory.free,memory.used,driver_version,temperature.gpu,utilization.gpu",
            "--format=csv,noheader,nounits"
        ])
        
        if not output:
            return gpus
        
        # Get CUDA version separately
        cuda_version = None
        cuda_output = self._run_command(["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"])
        nvcc_output = self._run_command(["nvcc", "--version"])
        if nvcc_output:
            match = re.search(r"release (\d+\.\d+)", nvcc_output)
            if match:
                cuda_version = match.group(1)
        
        for line in output.split("\n"):
            if not line.strip():
                continue
            
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 6:
                try:
                    gpu = GPUInfo(
                        vendor=GPUVendor.NVIDIA,
                        index=int(parts[0]),
                        name=parts[1],
                        vram_total_gb=float(parts[2]) / 1024,  # MB to GB
                        vram_available_gb=float(parts[3]) / 1024,
                        vram_used_gb=float(parts[4]) / 1024,
                        driver_version=parts[5] if len(parts) > 5 else None,
                        temperature_c=float(parts[6]) if len(parts) > 6 and parts[6] else None,
                        utilization_percent=float(parts[7]) if len(parts) > 7 and parts[7] else None,
                        cuda_version=cuda_version,
                    )
                    gpus.append(gpu)
                except (ValueError, IndexError):
                    continue
        
        return gpus
    
    # ============ AMD Detection ============
    
    def _detect_amd(self) -> List[GPUInfo]:
        """Detect AMD GPUs using rocm-smi."""
        gpus = []
        
        # Try rocm-smi first
        output = self._run_command(["rocm-smi", "--showproductname", "--showmeminfo", "vram", "--json"])
        
        if output:
            try:
                data = json.loads(output)
                for card_id, card_info in data.items():
                    if card_id.startswith("card"):
                        vram_total = card_info.get("VRAM Total Memory (B)", 0)
                        vram_used = card_info.get("VRAM Total Used Memory (B)", 0)
                        
                        gpu = GPUInfo(
                            vendor=GPUVendor.AMD,
                            index=int(card_id.replace("card", "")),
                            name=card_info.get("Card series", "AMD GPU"),
                            vram_total_gb=vram_total / (1024**3),
                            vram_used_gb=vram_used / (1024**3),
                            vram_available_gb=(vram_total - vram_used) / (1024**3),
                        )
                        gpus.append(gpu)
            except json.JSONDecodeError:
                pass
        
        # Fallback: Try clinfo for OpenCL devices
        if not gpus:
            gpus = self._detect_amd_clinfo()
        
        return gpus
    
    def _detect_amd_clinfo(self) -> List[GPUInfo]:
        """Detect AMD GPUs using clinfo (OpenCL)."""
        gpus = []
        
        output = self._run_command(["clinfo"])
        if not output:
            return gpus
        
        # Parse clinfo output for AMD devices
        current_device = None
        device_name = None
        global_mem = None
        
        for line in output.split("\n"):
            if "Device Name" in line and "AMD" in line:
                device_name = line.split(":")[-1].strip()
            elif "Global memory size" in line and device_name:
                try:
                    mem_bytes = int(re.search(r"(\d+)", line).group(1))
                    global_mem = mem_bytes / (1024**3)
                except:
                    pass
            
            if device_name and global_mem:
                gpu = GPUInfo(
                    vendor=GPUVendor.AMD,
                    index=len(gpus),
                    name=device_name,
                    vram_total_gb=global_mem,
                    vram_available_gb=global_mem * 0.9,  # Estimate
                    vram_used_gb=global_mem * 0.1,
                )
                gpus.append(gpu)
                device_name = None
                global_mem = None
        
        return gpus
    
    # ============ Apple Silicon Detection ============
    
    def _detect_apple(self) -> List[GPUInfo]:
        """Detect Apple Silicon GPU (unified memory)."""
        gpus = []
        
        # Get chip info
        output = self._run_command(["system_profiler", "SPHardwareDataType", "-json"])
        if not output:
            return gpus
        
        try:
            data = json.loads(output)
            hw_info = data.get("SPHardwareDataType", [{}])[0]
            
            chip_name = hw_info.get("chip_type", "")
            
            # Apple Silicon chips
            if "Apple" in chip_name or "M1" in chip_name or "M2" in chip_name or "M3" in chip_name or "M4" in chip_name:
                # Get memory info
                memory_str = hw_info.get("physical_memory", "8 GB")
                memory_gb = float(re.search(r"(\d+)", memory_str).group(1))
                
                # Apple Silicon uses unified memory
                # GPU typically has access to most of it
                # Estimate: ~70% available for GPU workloads
                gpu_available = memory_gb * 0.7
                
                gpu = GPUInfo(
                    vendor=GPUVendor.APPLE,
                    index=0,
                    name=chip_name,
                    vram_total_gb=memory_gb,
                    vram_available_gb=gpu_available,
                    vram_used_gb=memory_gb - gpu_available,
                )
                gpus.append(gpu)
        except (json.JSONDecodeError, KeyError, AttributeError):
            pass
        
        return gpus
    
    # ============ Generic/Fallback Detection ============
    
    def _detect_generic(self) -> List[GPUInfo]:
        """Generic GPU detection using system tools."""
        gpus = []
        
        if self.system == "windows":
            gpus = self._detect_windows_wmi()
        elif self.system == "linux":
            gpus = self._detect_linux_lspci()
        
        return gpus
    
    def _detect_windows_wmi(self) -> List[GPUInfo]:
        """Detect GPUs on Windows using WMIC."""
        gpus = []
        
        output = self._run_command([
            "wmic", "path", "win32_VideoController", "get",
            "Name,AdapterRAM,DriverVersion", "/format:csv"
        ])
        
        if not output:
            return gpus
        
        for line in output.split("\n"):
            if not line.strip() or "Name" in line:
                continue
            
            parts = line.split(",")
            if len(parts) >= 3:
                try:
                    name = parts[1]
                    adapter_ram = int(parts[0]) if parts[0].isdigit() else 0
                    vram_gb = adapter_ram / (1024**3)
                    
                    vendor = GPUVendor.UNKNOWN
                    if "NVIDIA" in name.upper():
                        vendor = GPUVendor.NVIDIA
                    elif "AMD" in name.upper() or "RADEON" in name.upper():
                        vendor = GPUVendor.AMD
                    elif "INTEL" in name.upper():
                        vendor = GPUVendor.INTEL
                    
                    gpu = GPUInfo(
                        vendor=vendor,
                        index=len(gpus),
                        name=name,
                        vram_total_gb=vram_gb,
                        vram_available_gb=vram_gb * 0.9,
                        vram_used_gb=vram_gb * 0.1,
                        driver_version=parts[2] if len(parts) > 2 else None,
                    )
                    gpus.append(gpu)
                except (ValueError, IndexError):
                    continue
        
        return gpus
    
    def _detect_linux_lspci(self) -> List[GPUInfo]:
        """Detect GPUs on Linux using lspci."""
        gpus = []
        
        output = self._run_command(["lspci", "-v"])
        if not output:
            return gpus
        
        # Look for VGA/3D controllers
        current_device = None
        
        for line in output.split("\n"):
            if "VGA compatible controller" in line or "3D controller" in line:
                name = line.split(":")[-1].strip()
                
                vendor = GPUVendor.UNKNOWN
                if "NVIDIA" in name.upper():
                    vendor = GPUVendor.NVIDIA
                elif "AMD" in name.upper() or "RADEON" in name.upper():
                    vendor = GPUVendor.AMD
                elif "INTEL" in name.upper():
                    vendor = GPUVendor.INTEL
                
                # Can't get VRAM from lspci, set placeholder
                gpu = GPUInfo(
                    vendor=vendor,
                    index=len(gpus),
                    name=name,
                    vram_total_gb=0,  # Unknown
                    vram_available_gb=0,
                    vram_used_gb=0,
                )
                gpus.append(gpu)
        
        return gpus
    
    # ============ Summary ============
    
    def get_summary(self) -> dict:
        """Get a summary of all detected GPUs."""
        gpus = self.detect_all()
        
        total_vram = sum(g.vram_total_gb for g in gpus)
        available_vram = sum(g.vram_available_gb for g in gpus)
        
        return {
            "system": self.system,
            "gpu_count": len(gpus),
            "total_vram_gb": round(total_vram, 2),
            "available_vram_gb": round(available_vram, 2),
            "gpus": [g.to_dict() for g in gpus],
        }


# ============ Mock Detection (for development) ============

class MockHardwareDetector(HardwareDetector):
    """Mock detector for development/testing without real GPU."""
    
    def __init__(self, mock_gpus: Optional[List[GPUInfo]] = None):
        super().__init__()
        self.mock_gpus = mock_gpus or [
            GPUInfo(
                vendor=GPUVendor.NVIDIA,
                index=0,
                name="NVIDIA GeForce RTX 4090",
                vram_total_gb=24.0,
                vram_available_gb=22.5,
                vram_used_gb=1.5,
                driver_version="550.54.14",
                cuda_version="12.4",
                temperature_c=45.0,
                utilization_percent=5.0,
            ),
        ]
    
    def detect_all(self) -> List[GPUInfo]:
        return self.mock_gpus


# ============ Main ============

def detect_hardware(mock: bool = False) -> dict:
    """
    Main function to detect hardware.
    
    Args:
        mock: If True, return mock data for development
        
    Returns:
        Dictionary with GPU information
    """
    if mock:
        detector = MockHardwareDetector()
    else:
        detector = HardwareDetector()
    
    return detector.get_summary()


if __name__ == "__main__":
    # Test detection
    import sys
    
    mock_mode = "--mock" in sys.argv
    
    print("🔍 Detecting hardware...")
    print(f"   Platform: {platform.system()}")
    print(f"   Mock mode: {mock_mode}")
    print()
    
    result = detect_hardware(mock=mock_mode)
    
    print(f"📊 Detection Results:")
    print(f"   GPUs found: {result['gpu_count']}")
    print(f"   Total VRAM: {result['total_vram_gb']} GB")
    print(f"   Available VRAM: {result['available_vram_gb']} GB")
    print()
    
    for gpu in result['gpus']:
        print(f"   🎮 {gpu['vendor'].upper()} {gpu['name']}")
        print(f"      VRAM: {gpu['vram_total_gb']:.1f} GB ({gpu['vram_available_gb']:.1f} GB available)")
        if gpu.get('driver_version'):
            print(f"      Driver: {gpu['driver_version']}")
        if gpu.get('cuda_version'):
            print(f"      CUDA: {gpu['cuda_version']}")
        print()
