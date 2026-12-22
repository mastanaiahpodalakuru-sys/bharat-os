"""Module 1: Core hardware discovery using standard Linux interfaces & utilities.

All probes are read-only, non-destructive, and handle missing tools or
permission errors gracefully (suitable for offline and unprivileged execution).
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable

Runner = Callable[[list[str]], tuple[int, str, str]]


def default_runner(args: list[str], timeout: float = 6.0) -> tuple[int, str, str]:
    """Run an external diagnostic command safely without a shell."""
    if not args or not shutil.which(args[0]):
        return (127, "", f"{args[0] if args else 'command'} not installed")
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return (proc.returncode, proc.stdout.strip(), proc.stderr.strip())
    except PermissionError as exc:
        return (126, "", f"Permission denied: {exc}")
    except subprocess.TimeoutExpired:
        return (124, "", f"Timed out after {timeout}s")
    except OSError as exc:
        return (1, "", str(exc))


@dataclass
class CpuInfo:
    model: str = "Unknown CPU"
    architecture: str = ""
    cores: int = 0
    threads: int = 0
    vendor: str = ""
    virtualization: str = ""


@dataclass
class MemoryInfo:
    total_bytes: int = 0
    available_bytes: int = 0
    used_bytes: int = 0
    used_percent: float = 0.0
    swap_total_bytes: int = 0
    swap_free_bytes: int = 0


@dataclass
class StorageDevice:
    name: str
    size: str
    model: str = ""
    transport: str = ""
    rotational: bool = False
    device_type: str = "disk"
    mountpoint: str = ""
    health: str = "Unknown"


@dataclass
class PciDevice:
    slot: str
    device_class: str
    vendor: str
    model: str
    driver: str = ""
    modules: list[str] = field(default_factory=list)


@dataclass
class UsbDevice:
    bus: str
    device: str
    usb_id: str
    description: str


@dataclass
class DisplayInfo:
    name: str
    status: str = "connected"
    resolution: str = ""


@dataclass
class HardwareInventory:
    hostname: str = ""
    kernel: str = ""
    os_name: str = "BHARAT OS 1.0"
    dmi_vendor: str = ""
    dmi_product: str = ""
    cpu: CpuInfo = field(default_factory=CpuInfo)
    memory: MemoryInfo = field(default_factory=MemoryInfo)
    pci_devices: list[PciDevice] = field(default_factory=list)
    usb_devices: list[UsbDevice] = field(default_factory=list)
    storage: list[StorageDevice] = field(default_factory=list)
    displays: list[DisplayInfo] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    missing_tools: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def parse_lscpu(text: str) -> CpuInfo:
    kv: dict[str, str] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        kv[k.strip().lower()] = v.strip()

    def _int(val: str) -> int:
        m = re.search(r"\d+", val or "")
        return int(m.group(0)) if m else 0

    threads = _int(kv.get("cpu(s)", "0"))
    cores_per_socket = _int(kv.get("core(s) per socket", "0"))
    sockets = _int(kv.get("socket(s)", "1")) or 1
    cores = cores_per_socket * sockets if cores_per_socket else threads

    return CpuInfo(
        model=kv.get("model name", "") or platform.processor() or "Unknown CPU",
        architecture=kv.get("architecture", platform.machine()),
        cores=cores,
        threads=threads or (os.cpu_count() or 0),
        vendor=kv.get("vendor id", ""),
        virtualization=kv.get("virtualization", ""),
    )


def parse_meminfo(text: str) -> MemoryInfo:
    data: dict[str, int] = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            data[parts[0].rstrip(":")] = int(parts[1]) * 1024
    total = data.get("MemTotal", 0)
    avail = data.get("MemAvailable", data.get("MemFree", 0))
    used = max(0, total - avail)
    pct = round((used / total) * 100.0, 1) if total > 0 else 0.0
    return MemoryInfo(
        total_bytes=total,
        available_bytes=avail,
        used_bytes=used,
        used_percent=pct,
        swap_total_bytes=data.get("SwapTotal", 0),
        swap_free_bytes=data.get("SwapFree", 0),
    )


def parse_lspci_k(text: str) -> list[PciDevice]:
    """Parse `lspci -nnk` output into structured PCI device records."""
    devices: list[PciDevice] = []
    current: PciDevice | None = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line:
            continue
        if not line.startswith((" ", "\t")):
            m = re.match(r"^([0-9a-fA-F:.]+)\s+([^:]+):\s*(.+)$", line)
            if not m:
                continue
            slot, dev_class, rest = m.group(1), m.group(2).strip(), m.group(3).strip()
            vendor = rest.split(" ", 1)[0] if rest else ""
            current = PciDevice(slot=slot, device_class=dev_class, vendor=vendor, model=rest)
            devices.append(current)
        elif current is not None:
            stripped = line.strip()
            if stripped.startswith("Kernel driver in use:"):
                current.driver = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("Kernel modules:"):
                mods = stripped.split(":", 1)[1].strip()
                current.modules = [m.strip() for m in mods.split(",") if m.strip()]
    return devices


def parse_lsusb(text: str) -> list[UsbDevice]:
    devices: list[UsbDevice] = []
    pattern = re.compile(r"^Bus\s+(\d+)\s+Device\s+(\d+):\s+ID\s+([0-9a-fA-F:]+)\s*(.*)$")
    for line in text.splitlines():
        m = pattern.match(line.strip())
        if m:
            devices.append(
                UsbDevice(
                    bus=m.group(1),
                    device=m.group(2),
                    usb_id=m.group(3),
                    description=m.group(4).strip(),
                )
            )
    return devices


def parse_lsblk_json(text: str) -> list[StorageDevice]:
    devices: list[StorageDevice] = []
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return devices
    for item in payload.get("blockdevices", []):
        if item.get("type") not in ("disk", "rom"):
            continue
        devices.append(
            StorageDevice(
                name=str(item.get("name", "")),
                size=str(item.get("size", "")),
                model=str(item.get("model") or "").strip(),
                transport=str(item.get("tran") or "").strip(),
                rotational=bool(item.get("rota", False)),
                device_type=str(item.get("type", "disk")),
                mountpoint=str(item.get("mountpoint") or ""),
                health="OK (no SMART check)" if item.get("type") == "disk" else "N/A",
            )
        )
    return devices


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _read_os_name() -> str:
    for candidate in (Path("/etc/os-release"), Path("/usr/lib/os-release")):
        text = _read_text(candidate)
        for line in text.splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    return "BHARAT OS 1.0"


def _detect_displays_sysfs(drm_root: Path = Path("/sys/class/drm")) -> list[DisplayInfo]:
    displays: list[DisplayInfo] = []
    if not drm_root.is_dir():
        return displays
    for entry in sorted(drm_root.iterdir()):
        status_file = entry / "status"
        if not status_file.is_file():
            continue
        status = _read_text(status_file)
        if status != "connected":
            continue
        modes_file = entry / "modes"
        first_mode = ""
        if modes_file.is_file():
            lines = _read_text(modes_file).splitlines()
            first_mode = lines[0].strip() if lines else ""
        displays.append(DisplayInfo(name=entry.name, status=status, resolution=first_mode))
    return displays


def detect_hardware(runner: Runner = default_runner) -> HardwareInventory:
    """Discover system hardware inventory without mutating system state."""
    inv = HardwareInventory(
        hostname=platform.node(),
        kernel=platform.release(),
        os_name=_read_os_name(),
        dmi_vendor=_read_text(Path("/sys/class/dmi/id/sys_vendor")),
        dmi_product=_read_text(Path("/sys/class/dmi/id/product_name")),
    )

    rc, out, err = runner(["lscpu"])
    if rc == 0 and out:
        inv.cpu = parse_lscpu(out)
    else:
        inv.cpu = CpuInfo(
            model=platform.processor() or "Unknown CPU",
            architecture=platform.machine(),
            threads=os.cpu_count() or 0,
            cores=os.cpu_count() or 0,
        )
        if rc == 127:
            inv.missing_tools.append("lscpu")

    mem_path = Path("/proc/meminfo")
    if mem_path.is_file():
        inv.memory = parse_meminfo(_read_text(mem_path))

    rc, out, err = runner(["lspci", "-nnk"])
    if rc == 0 and out:
        inv.pci_devices = parse_lspci_k(out)
    else:
        if rc == 127:
            inv.missing_tools.append("lspci")
        elif err:
            inv.warnings.append(f"PCI discovery limited: {err}")

    rc, out, err = runner(["lsusb"])
    if rc == 0 and out:
        inv.usb_devices = parse_lsusb(out)
    elif rc == 127:
        inv.missing_tools.append("lsusb")

    rc, out, err = runner(["lsblk", "-J", "-o", "NAME,SIZE,TYPE,MODEL,TRAN,ROTA,MOUNTPOINT"])
    if rc == 0 and out:
        inv.storage = parse_lsblk_json(out)
    elif rc == 127:
        inv.missing_tools.append("lsblk")

    # Optional SMART health probe (non-fatal if unprivileged or missing)
    for dev in inv.storage:
        if dev.device_type != "disk" or not dev.name:
            continue
        src, sout, _ = runner(["smartctl", "-H", f"/dev/{dev.name}"])
        if src == 0 and sout:
            if "PASSED" in sout.upper():
                dev.health = "PASSED"
            elif "FAILED" in sout.upper():
                dev.health = "FAILED"
                inv.warnings.append(f"SMART health failure reported on /dev/{dev.name}")

    inv.displays = _detect_displays_sysfs()

    if not inv.dmi_vendor:
        rc, out, _ = runner(["dmidecode", "-s", "system-manufacturer"])
        if rc == 0 and out:
            inv.dmi_vendor = out.splitlines()[0].strip()
        elif rc == 126:
            inv.warnings.append("dmidecode requires administrator privileges for SMBIOS details.")

    return inv
