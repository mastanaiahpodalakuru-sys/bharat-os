"""Module 6: Hardware diagnostics (CPU, RAM, thermals, battery, warnings)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

try:
    from .detector import HardwareInventory
except ImportError:
    from detector import HardwareInventory


@dataclass
class ThermalReading:
    label: str
    celsius: float


@dataclass
class BatteryInfo:
    name: str
    status: str = "Unknown"
    capacity_percent: int = -1
    health: str = "Unknown"


@dataclass
class DiagnosticsSummary:
    cpu_load_1m: float = 0.0
    memory_used_percent: float = 0.0
    thermals: list[ThermalReading] = field(default_factory=list)
    batteries: list[BatteryInfo] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def read_thermals(thermal_root: Path = Path("/sys/class/thermal")) -> list[ThermalReading]:
    readings: list[ThermalReading] = []
    if not thermal_root.is_dir():
        return readings
    for zone in sorted(thermal_root.glob("thermal_zone*")):
        raw_temp = _read_text(zone / "temp")
        if not raw_temp or not raw_temp.lstrip("-").isdigit():
            continue
        celsius = round(int(raw_temp) / 1000.0, 1)
        label = _read_text(zone / "type") or zone.name
        readings.append(ThermalReading(label=label, celsius=celsius))
    return readings


def read_batteries(power_root: Path = Path("/sys/class/power_supply")) -> list[BatteryInfo]:
    batteries: list[BatteryInfo] = []
    if not power_root.is_dir():
        return batteries
    for entry in sorted(power_root.iterdir()):
        if _read_text(entry / "type").lower() != "battery":
            continue
        cap_raw = _read_text(entry / "capacity")
        cap = int(cap_raw) if cap_raw.isdigit() else -1
        status = _read_text(entry / "status") or "Unknown"
        full_design = _read_text(entry / "energy_full_design") or _read_text(entry / "charge_full_design")
        full_now = _read_text(entry / "energy_full") or _read_text(entry / "charge_full")
        health = "Unknown"
        if full_design.isdigit() and full_now.isdigit() and int(full_design) > 0:
            pct = round((int(full_now) / int(full_design)) * 100.0, 1)
            health = f"{pct}% of design capacity"
        batteries.append(BatteryInfo(name=entry.name, status=status, capacity_percent=cap, health=health))
    return batteries


def collect_diagnostics(inventory: HardwareInventory) -> DiagnosticsSummary:
    summary = DiagnosticsSummary(
        memory_used_percent=inventory.memory.used_percent,
        thermals=read_thermals(),
        batteries=read_batteries(),
        warnings=list(inventory.warnings),
    )

    loadavg = _read_text(Path("/proc/loadavg"))
    if loadavg:
        try:
            summary.cpu_load_1m = float(loadavg.split()[0])
        except (ValueError, IndexError):
            pass

    if summary.memory_used_percent >= 90.0:
        summary.warnings.append(f"High memory usage: {summary.memory_used_percent}%")

    for t in summary.thermals:
        if t.celsius >= 90.0:
            summary.warnings.append(f"High temperature on {t.label}: {t.celsius}°C")

    return summary
