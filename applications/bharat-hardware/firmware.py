"""Module 5: Firmware Center (fwupd integration).

Safety rule: Never forces firmware updates or applies updates without explicit
user confirmation. Works gracefully offline when fwupd is absent or unreachable.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

try:
    from .detector import Runner, default_runner
except ImportError:
    from detector import Runner, default_runner


@dataclass
class FirmwareDevice:
    name: str
    vendor: str = ""
    current_version: str = "Unknown"
    available_update: str = ""
    guid: str = ""
    updatable: bool = False
    status: str = "Up to date"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FirmwareSummary:
    fwupd_available: bool = False
    devices: list[FirmwareDevice] = field(default_factory=list)
    updates_available: int = 0
    recovery_note: str = (
        "Keep AC power connected during firmware updates. Never interrupt reboot "
        "while flashing UEFI/BIOS or device firmware."
    )
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def detect_firmware(runner: Runner = default_runner) -> FirmwareSummary:
    summary = FirmwareSummary()
    rc, out, err = runner(["fwupdmgr", "get-devices", "--json"])
    if rc == 127:
        summary.warnings.append("fwupd (fwupdmgr) is not installed on this system.")
        return summary
    if rc != 0 or not out:
        summary.fwupd_available = True
        summary.warnings.append(err or "No fwupd-managed firmware devices reported (offline or virtualized).")
        return summary

    summary.fwupd_available = True
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        summary.warnings.append("Could not parse fwupdmgr JSON output.")
        return summary

    for item in data.get("Devices", []):
        flags = set(item.get("Flags", []))
        guids = item.get("Guid", [])
        dev = FirmwareDevice(
            name=str(item.get("Name", "Firmware device")),
            vendor=str(item.get("Vendor", "")),
            current_version=str(item.get("Version", "Unknown")),
            guid=str(guids[0]) if guids else "",
            updatable=("updatable" in flags),
        )
        summary.devices.append(dev)

    # Check cached/offline available updates (never downloads automatically)
    urc, uout, _ = runner(["fwupdmgr", "get-updates", "--json", "--no-unreported-check"])
    if urc == 0 and uout:
        try:
            udata = json.loads(uout)
            by_name = {d.name: d for d in summary.devices}
            for item in udata.get("Devices", []):
                releases = item.get("Releases", [])
                if not releases:
                    continue
                new_ver = str(releases[0].get("Version", ""))
                if not new_ver:
                    continue
                name = str(item.get("Name", ""))
                if name in by_name:
                    by_name[name].available_update = new_ver
                    by_name[name].status = f"Update available ({new_ver})"
                    summary.updates_available += 1
        except json.JSONDecodeError:
            pass

    return summary


def build_firmware_update_plan(device: FirmwareDevice, user_confirmed: bool) -> dict[str, object]:
    """Return a safe update plan; refuses unless explicitly confirmed by the user."""
    if not device.available_update:
        return {
            "allowed": False,
            "reason": "No firmware update is available for this device.",
            "command": "",
        }
    if not user_confirmed:
        return {
            "allowed": False,
            "reason": "Explicit user confirmation is required before flashing firmware.",
            "command": "pkexec fwupdmgr update",
        }
    return {
        "allowed": True,
        "reason": "User confirmed firmware update. Ensure AC power is connected before continuing.",
        "command": "pkexec fwupdmgr update",
    }
