"""Module 4: Audio, PipeWire/PulseAudio, Printers/Scanners (CUPS), and USB peripherals."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

try:
    from .detector import PciDevice, Runner, UsbDevice, default_runner
except ImportError:
    from detector import PciDevice, Runner, UsbDevice, default_runner


@dataclass
class AudioDevice:
    name: str
    driver: str = "none"
    device_type: str = "output"
    status: str = "Detected"


@dataclass
class PrinterDevice:
    name: str
    status: str = "Unknown"
    is_default: bool = False


@dataclass
class PeripheralsSummary:
    audio_server: str = "Unknown"
    audio_devices: list[AudioDevice] = field(default_factory=list)
    microphones: list[str] = field(default_factory=list)
    speakers: list[str] = field(default_factory=list)
    printers: list[PrinterDevice] = field(default_factory=list)
    scanners: list[str] = field(default_factory=list)
    cups_status: str = "Unknown"
    usb_count: int = 0
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def detect_peripherals(
    pci_devices: list[PciDevice],
    usb_devices: list[UsbDevice],
    runner: Runner = default_runner,
) -> PeripheralsSummary:
    summary = PeripheralsSummary(usb_count=len(usb_devices))

    # Audio server detection (PipeWire / PulseAudio)
    rc, out, _ = runner(["pactl", "info"])
    if rc == 0 and out:
        for line in out.splitlines():
            if line.lower().startswith("server name:"):
                summary.audio_server = line.split(":", 1)[1].strip()
                break
        if summary.audio_server == "Unknown":
            summary.audio_server = "PulseAudio-compatible"
    else:
        rc2, _, _ = runner(["pw-cli", "info", "0"])
        summary.audio_server = "PipeWire" if rc2 == 0 else "Unavailable"

    # Audio PCI controllers
    for dev in pci_devices:
        if "audio" in dev.device_class.lower() or "multimedia" in dev.device_class.lower():
            drv = dev.driver or "none"
            summary.audio_devices.append(
                AudioDevice(
                    name=dev.model,
                    driver=drv,
                    device_type="controller",
                    status="OK" if drv != "none" else "Missing driver",
                )
            )
            if drv == "none":
                summary.warnings.append(f"No kernel driver loaded for audio device: {dev.model}")

    # Sinks / Sources
    rc, out, _ = runner(["pactl", "list", "short", "sinks"])
    if rc == 0 and out:
        for line in out.splitlines():
            cols = line.split("\t")
            if len(cols) >= 2:
                summary.speakers.append(cols[1])

    rc, out, _ = runner(["pactl", "list", "short", "sources"])
    if rc == 0 and out:
        for line in out.splitlines():
            cols = line.split("\t")
            if len(cols) >= 2 and ".monitor" not in cols[1]:
                summary.microphones.append(cols[1])

    # CUPS Printers
    rc, out, _ = runner(["lpstat", "-p", "-d"])
    if rc == 0 and out:
        summary.cups_status = "Active"
        default_name = ""
        for line in out.splitlines():
            if line.startswith("system default destination:"):
                default_name = line.split(":", 1)[1].strip()
        for line in out.splitlines():
            if line.startswith("printer "):
                parts = line.split()
                if len(parts) >= 2:
                    name = parts[1]
                    status = "Idle" if "idle" in line.lower() else "Busy/Check"
                    summary.printers.append(
                        PrinterDevice(name=name, status=status, is_default=(name == default_name))
                    )
    elif rc == 127:
        summary.cups_status = "CUPS tools not installed"
    else:
        summary.cups_status = "No printers / service stopped"

    # Scanners (SANE)
    rc, out, _ = runner(["scanimage", "-L"])
    if rc == 0 and out:
        for line in out.splitlines():
            if line.strip().startswith("device `"):
                summary.scanners.append(line.strip())

    return summary
