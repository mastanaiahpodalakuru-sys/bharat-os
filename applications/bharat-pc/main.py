"""BHARAT PC — Windows 'This PC' style folder & drive explorer for BHARAT OS."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from bharat_common.qt_app import launch_qml_app

# Virtual / pseudo filesystems to hide from "Devices and drives"
_SKIP_FS_TYPES = {
    "proc",
    "sysfs",
    "devtmpfs",
    "devpts",
    "tmpfs",
    "cgroup",
    "cgroup2",
    "pstore",
    "bpf",
    "tracefs",
    "debugfs",
    "securityfs",
    "configfs",
    "fusectl",
    "mqueue",
    "hugetlbfs",
    "autofs",
    "efivarfs",
    "rpc_pipefs",
    "binfmt_misc",
    "nsfs",
    "squashfs",
    "overlay",
    "ramfs",
    "fuse.gvfsd-fuse",
    "fuse.portal",
}


def _fmt_size(num_bytes: int) -> str:
    gb = num_bytes / (1024**3)
    if gb >= 1.0:
        return f"{gb:.1f} GB"
    mb = num_bytes / (1024**2)
    return f"{mb:.0f} MB"


def _human_label(device: str, mountpoint: str, fstype: str) -> tuple[str, str]:
    """Return (label, kind) where kind is 'os' | 'usb' | 'optical' | 'disk'."""
    if mountpoint == "/":
        return ("Bharat OS (/)", "os")
    if fstype in ("iso9660", "udf"):
        name = Path(mountpoint).name or "Optical Drive"
        return (name, "optical")
    if mountpoint.startswith(("/media/", "/run/media/")):
        name = Path(mountpoint).name or Path(device).name
        return (name, "usb")
    name = Path(mountpoint).name or Path(device).name
    return (name, "disk")


class BharatPCBackend(QObject):
    changed = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._folders: list[dict[str, str]] = []
        self._drives: list[dict[str, object]] = []
        self.refresh()

    @pyqtProperty("QVariantList", notify=changed)
    def folders(self) -> list[dict[str, str]]:
        return self._folders

    @pyqtProperty("QVariantList", notify=changed)
    def drives(self) -> list[dict[str, object]]:
        return self._drives

    @pyqtSlot()
    def refresh(self) -> None:
        home = Path.home()
        folder_defs = [
            ("Desktop", home / "Desktop", "desktop"),
            ("Documents", home / "Documents", "documents"),
            ("Downloads", home / "Downloads", "downloads"),
            ("Music", home / "Music", "music"),
            ("Pictures", home / "Pictures", "pictures"),
            ("Videos", home / "Videos", "videos"),
        ]
        self._folders = [
            {"name": name, "path": str(path), "kind": kind}
            for name, path, kind in folder_defs
        ]

        seen_mounts: set[str] = set()
        drives: list[dict[str, object]] = []

        # Primary parse from /proc/mounts (Linux)
        mounts_file = Path("/proc/mounts")
        if mounts_file.is_file():
            try:
                lines = mounts_file.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                lines = []
            for line in lines:
                parts = line.split()
                if len(parts) < 3:
                    continue
                device, mountpoint, fstype = parts[0], parts[1], parts[2]
                mountpoint = mountpoint.replace("\\040", " ")
                if fstype in _SKIP_FS_TYPES:
                    continue
                if mountpoint.startswith(("/boot", "/snap", "/var/lib/docker", "/proc", "/sys", "/dev", "/run/user")):
                    continue
                if not (device.startswith("/dev/") or mountpoint == "/"):
                    continue
                if mountpoint in seen_mounts:
                    continue
                try:
                    usage = shutil.disk_usage(mountpoint)
                except OSError:
                    continue
                if usage.total <= 0:
                    continue
                seen_mounts.add(mountpoint)
                label, kind = _human_label(device, mountpoint, fstype)
                used_pct = min(max(usage.used / usage.total, 0.0), 1.0)
                drives.append(
                    {
                        "name": label,
                        "device": device,
                        "mountpoint": mountpoint,
                        "fstype": fstype.upper(),
                        "kind": kind,
                        "usedRatio": used_pct,
                        "subtitle": f"{_fmt_size(usage.free)} free of {_fmt_size(usage.total)}",
                        "isCritical": used_pct >= 0.90,
                    }
                )

        # Fallback if /proc/mounts unavailable (e.g. dev preview on Windows)
        if not drives:
            target = str(home)
            try:
                usage = shutil.disk_usage(target)
                used_pct = min(max(usage.used / usage.total, 0.0), 1.0) if usage.total else 0.0
                drives.append(
                    {
                        "name": "Local Disk",
                        "device": target,
                        "mountpoint": target,
                        "fstype": "FS",
                        "kind": "os",
                        "usedRatio": used_pct,
                        "subtitle": f"{_fmt_size(usage.free)} free of {_fmt_size(usage.total)}",
                        "isCritical": used_pct >= 0.90,
                    }
                )
            except OSError:
                pass

        # Put OS root drive first, then disks, then USB, then optical
        order = {"os": 0, "disk": 1, "usb": 2, "optical": 3}
        drives.sort(key=lambda d: (order.get(str(d["kind"]), 9), str(d["name"]).lower()))
        self._drives = drives
        self.changed.emit()

    @pyqtSlot(str)
    def openPath(self, target: str) -> None:
        if not target:
            return
        if target.startswith("trash:"):
            cmd = ["dolphin", "trash:/"]
        else:
            p = Path(target)
            if not p.exists():
                try:
                    p.mkdir(parents=True, exist_ok=True)
                except OSError:
                    pass
            cmd = ["dolphin", str(p)]
        try:
            subprocess.Popen(cmd, start_new_session=True)
        except OSError:
            pass

    @pyqtSlot()
    def openHome(self) -> None:
        self.openPath(str(Path.home()))


def main() -> int:
    backend = BharatPCBackend()
    qml_file = Path(__file__).resolve().parent / "main.qml"
    return launch_qml_app(
        app_id="bharat-pc",
        app_name="Bharat PC",
        qml_file=qml_file,
        context_objects={"pcBackend": backend},
    )


if __name__ == "__main__":
    raise SystemExit(main())
