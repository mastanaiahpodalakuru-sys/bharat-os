"""Module 2: Graphics driver detection & advisory management (Intel, AMD, NVIDIA).

Safety rules enforced:
- Never removes or replaces a working driver automatically.
- Never installs proprietary NVIDIA drivers without explicit user confirmation.
- Explains UEFI Secure Boot MOK signing requirements for out-of-tree modules.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Callable

try:
    from .detector import PciDevice, Runner, default_runner
except ImportError:
    from detector import PciDevice, Runner, default_runner

GPU_CLASS_RE = re.compile(r"(VGA compatible controller|3D controller|Display controller)", re.IGNORECASE)


@dataclass
class GpuStatus:
    slot: str
    vendor: str
    model: str
    active_driver: str = "none"
    available_drivers: list[str] = field(default_factory=list)
    driver_version: str = "Unknown"
    module_loaded: bool = False
    acceleration: str = "Unknown"
    status: str = "Unknown"
    install_command: str = ""
    requires_confirmation: bool = False
    secure_boot_note: str = ""
    proprietary_available: bool = False
    warning: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _classify_vendor(model: str) -> str:
    low = model.lower()
    if "nvidia" in low:
        return "NVIDIA"
    if "advanced micro devices" in low or "amd" in low or "ati" in low or "radeon" in low:
        return "AMD"
    if "intel" in low:
        return "Intel"
    if "virtio" in low or "red hat" in low:
        return "VirtIO (QEMU)"
    if "vmware" in low or "bochs" in low or "qemu" in low:
        return "Virtual GPU"
    return "Other"


def _module_version(module_name: str, runner: Runner) -> str:
    if not module_name:
        return "Unknown"
    rc, out, _ = runner(["modinfo", "-F", "version", module_name])
    if rc == 0 and out:
        return out.splitlines()[0].strip()
    return "Kernel built-in"


def _is_module_loaded(module_name: str, runner: Runner) -> bool:
    if not module_name:
        return False
    rc, out, _ = runner(["lsmod"])
    if rc != 0 or not out:
        return False
    target = module_name.replace("-", "_")
    for line in out.splitlines()[1:]:
        if line.split() and line.split()[0] == target:
            return True
    return False


def _detect_acceleration(runner: Runner) -> str:
    rc, out, _ = runner(["glxinfo", "-B"])
    if rc == 0 and out:
        low = out.lower()
        if "direct rendering: yes" in low:
            if "llvmpipe" in low or "softpipe" in low:
                return "Software (llvmpipe)"
            return "Hardware accelerated"
        if "direct rendering: no" in low:
            return "Disabled"
    return "Unknown (glxinfo unavailable)"


def _nvidia_repo_available(runner: Runner) -> bool:
    rc, out, _ = runner(["apt-cache", "policy", "nvidia-driver"])
    if rc == 0 and "Candidate:" in out:
        for line in out.splitlines():
            if line.strip().startswith("Candidate:"):
                cand = line.split(":", 1)[1].strip()
                return cand not in ("(none)", "")
    return False


def detect_graphics(
    pci_devices: list[PciDevice],
    runner: Runner = default_runner,
) -> list[GpuStatus]:
    """Detect Intel, AMD, NVIDIA, and virtual GPUs with driver & acceleration info."""
    accel = _detect_acceleration(runner)
    gpus: list[GpuStatus] = []

    for dev in pci_devices:
        if not GPU_CLASS_RE.search(dev.device_class):
            continue
        vendor = _classify_vendor(dev.model)
        active = dev.driver or "none"
        loaded = _is_module_loaded(active, runner) if active != "none" else False
        version = _module_version(active, runner) if active != "none" else "N/A"
        modules = list(dev.modules)

        gpu = GpuStatus(
            slot=dev.slot,
            vendor=vendor,
            model=dev.model,
            active_driver=active,
            available_drivers=modules,
            driver_version=version,
            module_loaded=loaded,
            acceleration=accel,
        )

        if vendor == "Intel":
            gpu.status = "OK — Open-source kernel driver active" if active in ("i915", "xe") else "Review driver"
            gpu.secure_boot_note = "In-tree kernel driver (i915/xe) is compatible with Secure Boot."
        elif vendor == "AMD":
            gpu.status = "OK — Open-source amdgpu driver active" if active == "amdgpu" else "Review driver"
            gpu.secure_boot_note = "In-tree amdgpu driver is compatible with Secure Boot."
            if active == "radeon":
                gpu.warning = "Legacy radeon driver active; newer GPUs perform better with amdgpu."
        elif vendor == "NVIDIA":
            prop_avail = _nvidia_repo_available(runner)
            gpu.proprietary_available = prop_avail
            gpu.requires_confirmation = True
            gpu.secure_boot_note = (
                "Proprietary NVIDIA DKMS modules require MOK signing or disabling "
                "UEFI Secure Boot. In-tree nouveau works out of the box."
            )
            if active == "nvidia":
                gpu.status = "OK — Proprietary NVIDIA driver active"
            elif active == "nouveau":
                gpu.status = "Open-source nouveau active (proprietary optional)"
                if prop_avail:
                    gpu.install_command = "pkexec apt-get install -y nvidia-driver firmware-misc-nonfree"
                else:
                    gpu.warning = (
                        "Proprietary nvidia-driver is not available in current APT sources. "
                        "Enable Debian 'non-free' component only if required."
                    )
            else:
                gpu.status = "Missing active GPU driver"
                gpu.warning = "No active NVIDIA kernel driver detected."
        elif vendor == "VirtIO (QEMU)":
            gpu.status = "OK — Virtual GPU active (virtio-gpu)" if active == "virtio-pci" or "virtio" in active else "OK — Virtual display"
            gpu.secure_boot_note = "In-tree virtio_gpu driver is compatible with Secure Boot."
        else:
            gpu.status = f"Active ({active})" if active != "none" else "No active driver"
            if active == "none":
                gpu.warning = f"No kernel driver bound to GPU at {dev.slot}."

        gpus.append(gpu)

    return gpus


def build_driver_install_plan(gpu: GpuStatus, user_confirmed: bool) -> dict[str, object]:
    """Return a safe driver install plan; refuses without explicit user confirmation."""
    if not gpu.install_command:
        return {
            "allowed": False,
            "reason": "No additional driver package installation is needed or available.",
            "command": "",
        }
    if not user_confirmed:
        return {
            "allowed": False,
            "reason": "Explicit user confirmation is required before installing proprietary drivers.",
            "command": gpu.install_command,
            "secure_boot_note": gpu.secure_boot_note,
        }
    return {
        "allowed": True,
        "reason": "User confirmed installation. Existing driver will be backed up in APT history.",
        "command": gpu.install_command,
        "secure_boot_note": gpu.secure_boot_note,
    }
