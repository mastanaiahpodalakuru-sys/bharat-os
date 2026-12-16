"""Bharat Update Manager — Real APT / security update inspector and Polkit applier."""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from bharat_common import run_cmd
from bharat_common.qt_app import launch_qml_app


class UpdateBackend(QObject):
    updatesChanged = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._summary = "Not checked yet."
        self._updates_list = ""
        self._reboot_required = Path("/var/run/reboot-required").is_file()
        self.checkUpdates()

    @pyqtProperty(str, notify=updatesChanged)
    def summary(self) -> str:
        return self._summary

    @pyqtProperty(str, notify=updatesChanged)
    def updatesText(self) -> str:
        return self._updates_list

    @pyqtProperty(bool, notify=updatesChanged)
    def rebootRequired(self) -> bool:
        return self._reboot_required

    @pyqtSlot()
    def checkUpdates(self) -> None:
        self._reboot_required = Path("/var/run/reboot-required").is_file()
        res = run_cmd(["apt", "list", "--upgradable"], timeout=30)
        if not res.ok:
            self._summary = "APT unavailable on this host."
            self._updates_list = res.stderr
            self.updatesChanged.emit()
            return

        lines = [ln for ln in res.stdout.splitlines() if ln and not ln.startswith("Listing")]
        sec_count = sum(1 for ln in lines if "security" in ln.lower())
        if not lines:
            self._summary = "Your system is up to date."
            self._updates_list = "No pending package upgrades."
        else:
            self._summary = f"{len(lines)} updates available ({sec_count} security updates)."
            self._updates_list = "\n".join(lines)
        self.updatesChanged.emit()

    @pyqtSlot(result=str)
    def refreshMetadata(self) -> str:
        res = run_cmd(["pkexec", "apt-get", "update"], timeout=120)
        self.checkUpdates()
        return "Package lists refreshed." if res.ok else f"Refresh failed: {res.stderr}"

    @pyqtSlot(result=str)
    def applyUpdates(self) -> str:
        res = run_cmd(["pkexec", "apt-get", "upgrade", "-y"], timeout=300)
        self.checkUpdates()
        return "Updates installed successfully." if res.ok else f"Upgrade failed: {res.stderr}"


def main() -> int:
    backend = UpdateBackend()
    return launch_qml_app(
        app_id="bharat-updates",
        app_name="Bharat Update Manager",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"updateBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
