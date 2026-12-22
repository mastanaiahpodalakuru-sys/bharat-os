"""Module 3: Network, Wi-Fi, and Bluetooth adapter discovery & diagnostics.

Privacy rule: Never reads, stores, logs, or exports Wi-Fi PSKs or credentials.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

try:
    from .detector import PciDevice, Runner, UsbDevice, default_runner
except ImportError:
    from detector import PciDevice, Runner, UsbDevice, default_runner

NET_CLASS_RE = re.compile(r"(Network controller|Ethernet controller|Wireless)", re.IGNORECASE)
SECRET_KEY_RE = re.compile(r"(psk|password|passphrase|secret|key)\s*[:=]\s*\S+", re.IGNORECASE)


@dataclass
class NetworkAdapter:
    slot: str
    kind: str  # wifi | ethernet | virtual
    model: str
    driver: str = "none"
    firmware_status: str = "Unknown"
    status: str = "Unknown"
    troubleshooting: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class BluetoothAdapter:
    name: str
    source: str
    powered: str = "Unknown"
    status: str = "Unknown"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class NetworkSummary:
    adapters: list[NetworkAdapter] = field(default_factory=list)
    bluetooth: list[BluetoothAdapter] = field(default_factory=list)
    nm_state: str = "Unknown"
    connectivity: str = "Unknown"
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def redact_secrets(text: str) -> str:
    """Redact any accidental credential/PSK fragments from diagnostic text."""
    return SECRET_KEY_RE.sub(lambda m: f"{m.group(1)}=<REDACTED>", text)


def _check_dmesg_firmware_missing(runner: Runner) -> list[str]:
    rc, out, _ = runner(["dmesg", "-T", "--level=err,warn"])
    if rc != 0 or not out:
        return []
    hits: list[str] = []
    for line in out.splitlines():
        if "firmware" in line.lower() and ("failed to load" in line.lower() or "direct firmware load" in line.lower()):
            hits.append(redact_secrets(line.strip()))
    return hits[:10]


def detect_network(
    pci_devices: list[PciDevice],
    usb_devices: list[UsbDevice],
    runner: Runner = default_runner,
) -> NetworkSummary:
    summary = NetworkSummary()
    fw_warnings = _check_dmesg_firmware_missing(runner)
    summary.warnings.extend(fw_warnings)

    for dev in pci_devices:
        if not NET_CLASS_RE.search(dev.device_class):
            continue
        low = dev.model.lower()
        if "wireless" in low or "wi-fi" in low or "wifi" in low or "network controller" in dev.device_class.lower():
            kind = "wifi"
        elif "virtio" in low:
            kind = "virtual"
        else:
            kind = "ethernet"

        driver = dev.driver or "none"
        fw_status = "OK"
        troubleshooting = ""
        if driver == "none":
            status = "Missing driver"
            fw_status = "Unknown"
            troubleshooting = (
                "No kernel driver is bound. Verify firmware packages "
                "(firmware-iwlwifi, firmware-realtek, firmware-atheros, firmware-mediatek) "
                "and check `rfkill list`."
            )
            summary.warnings.append(f"No driver active for {kind} adapter: {dev.model}")
        elif fw_warnings and kind == "wifi":
            status = "Firmware warning"
            fw_status = "Check firmware"
            troubleshooting = "Firmware load warning detected. Install matching Debian non-free-firmware package and reboot."
        else:
            status = "OK"

        summary.adapters.append(
            NetworkAdapter(
                slot=dev.slot,
                kind=kind,
                model=dev.model,
                driver=driver,
                firmware_status=fw_status,
                status=status,
                troubleshooting=troubleshooting,
            )
        )

    # Bluetooth via USB + rfkill/bluetoothctl
    for usb in usb_devices:
        if "bluetooth" in usb.description.lower():
            summary.bluetooth.append(
                BluetoothAdapter(
                    name=usb.description,
                    source=f"USB {usb.bus}:{usb.device} ({usb.usb_id})",
                    powered="Check rfkill",
                    status="Detected",
                )
            )

    rc, out, _ = runner(["nmcli", "-t", "-f", "STATE,CONNECTIVITY", "general", "status"])
    if rc == 0 and out:
        parts = out.splitlines()[0].split(":")
        summary.nm_state = redact_secrets(parts[0]) if parts else "Unknown"
        summary.connectivity = redact_secrets(parts[1]) if len(parts) > 1 else "Unknown"
    elif rc == 127:
        summary.nm_state = "nmcli unavailable"
    else:
        summary.nm_state = "Offline / unavailable"

    return summary
