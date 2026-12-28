"""Bharat Welcome — First-run onboarding and quick-setup application."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSlot

from bharat_common import read_os_release, run_cmd
from bharat_common.qt_app import launch_qml_app


AUTOSTART_DESKTOP = Path.home() / ".config" / "autostart" / "bharat-welcome.desktop"


def _read_ram_gb() -> str:
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("MemTotal:"):
                kb = int(line.split()[1])
                return f"{kb / (1024 * 1024):.1f} GB"
    return "Unknown"


class WelcomeBackend(QObject):
    def __init__(self) -> None:
        super().__init__()
        self._os = read_os_release()

    @pyqtProperty(str, constant=True)
    def osName(self) -> str:
        return self._os.get("PRETTY_NAME", "BHARAT OS 1.0")

    @pyqtProperty(str, constant=True)
    def kernelVersion(self) -> str:
        return platform.release()

    @pyqtProperty(str, constant=True)
    def cpuArch(self) -> str:
        return platform.machine()

    @pyqtProperty(str, constant=True)
    def totalRam(self) -> str:
        return _read_ram_gb()

    @pyqtProperty(bool)
    def autostartEnabled(self) -> bool:
        if AUTOSTART_DESKTOP.is_file():
            try:
                content = AUTOSTART_DESKTOP.read_text(encoding="utf-8", errors="ignore")
                if "Hidden=true" in content or "X-GNOME-Autostart-enabled=false" in content:
                    return False
                return True
            except OSError:
                return False
        return Path("/etc/xdg/autostart/bharat-welcome.desktop").is_file()

    @pyqtSlot(bool)
    def setAutostart(self, enabled: bool) -> None:
        AUTOSTART_DESKTOP.parent.mkdir(parents=True, exist_ok=True)
        if enabled:
            AUTOSTART_DESKTOP.write_text(
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=Bharat Welcome\n"
                "Exec=bharat-welcome\n"
                "Icon=bharat-welcome\n"
                "Hidden=false\n"
                "X-GNOME-Autostart-enabled=true\n",
                encoding="utf-8",
            )
        else:
            # Override /etc/xdg/autostart/bharat-welcome.desktop via XDG Hidden=true
            AUTOSTART_DESKTOP.write_text(
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=Bharat Welcome\n"
                "Hidden=true\n"
                "X-GNOME-Autostart-enabled=false\n",
                encoding="utf-8",
            )

    @pyqtSlot(str, result=str)
    def applyTheme(self, mode: str) -> str:
        scheme = "BharatMidnight" if mode == "dark" else "BharatDaylight"
        res = run_cmd(["plasma-apply-colorscheme", scheme])
        if res.ok:
            wp = (
                "/usr/share/wallpapers/BharatMidnight/contents/images/1920x1080.png"
                if mode == "dark"
                else "/usr/share/wallpapers/BharatDaylight/contents/images/1920x1080.png"
            )
            if Path(wp).is_file():
                run_cmd(["plasma-apply-wallpaperimage", wp])
            return f"Applied {scheme} theme."
        return f"Theme switch queued ({scheme}): {res.stderr or 'KDE Plasma session required'}"

    @pyqtSlot(str)
    def launchApp(self, binary_name: str) -> None:
        allowed = {
            "bharat-pc",
            "bharat-voice",
            "bharat-settings",
            "bharat-languages",
            "bharat-security",
            "bharat-updates",
            "bharat-appstore",
            "bharat-search",
        }
        if binary_name not in allowed:
            return
        try:
            subprocess.Popen([binary_name], start_new_session=True)
        except OSError:
            pass


def main() -> int:
    backend = WelcomeBackend()
    return launch_qml_app(
        app_id="bharat-welcome",
        app_name="Bharat Welcome",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"welcomeBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
