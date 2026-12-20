"""Bharat Update Manager — Non-blocking APT / security update inspector and Polkit applier."""

from __future__ import annotations

import sys
from pathlib import Path

from bharat_common import run_cmd
from bharat_common.qt_app import launch_qml_app, run_in_worker


def parse_upgradable_output(ok: bool, stdout: str, stderr: str) -> tuple[str, str]:
    if not ok:
        return "APT unavailable on this host.", stderr
    lines = [ln for ln in stdout.splitlines() if ln and not ln.startswith("Listing")]
    sec_count = sum(1 for ln in lines if "security" in ln.lower())
    if not lines:
        return "Your system is up to date.", "No pending package upgrades."
    return f"{len(lines)} updates available ({sec_count} security updates).", "\n".join(lines)


def create_backend_class():
    from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

    class UpdateBackend(QObject):
        updatesChanged = pyqtSignal()

        def __init__(self, defer_probe: bool = True) -> None:
            super().__init__()
            self._summary = "Checking for available updates..."
            self._updates_list = "Querying APT..."
            self._status_text = ""
            self._busy = False
            self._reboot_required = Path("/var/run/reboot-required").is_file()
            if defer_probe:
                QTimer.singleShot(0, self.checkUpdates)

        @pyqtProperty(str, notify=updatesChanged)
        def summary(self) -> str:
            return self._summary

        @pyqtProperty(str, notify=updatesChanged)
        def updatesText(self) -> str:
            return self._updates_list

        @pyqtProperty(str, notify=updatesChanged)
        def statusText(self) -> str:
            return self._status_text

        @pyqtProperty(bool, notify=updatesChanged)
        def busy(self) -> bool:
            return self._busy

        @pyqtProperty(bool, notify=updatesChanged)
        def rebootRequired(self) -> bool:
            return self._reboot_required

        @pyqtSlot()
        def checkUpdates(self) -> None:
            if self._busy:
                return
            self._busy = True
            self.updatesChanged.emit()

            def work() -> tuple[bool, str, str, bool]:
                reboot = Path("/var/run/reboot-required").is_file()
                res = run_cmd(["apt", "list", "--upgradable"], timeout=30)
                return res.ok, res.stdout, res.stderr, reboot

            def done(res: tuple[bool, str, str, bool]) -> None:
                ok, stdout, stderr, reboot = res
                self._reboot_required = reboot
                self._summary, self._updates_list = parse_upgradable_output(ok, stdout, stderr)
                self._busy = False
                self.updatesChanged.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._summary = "Update check failed."
                self._updates_list = err
                self.updatesChanged.emit()

            run_in_worker(self, work, done, fail)

        @pyqtSlot()
        def refreshMetadata(self) -> None:
            if self._busy:
                return
            self._busy = True
            self._status_text = "Refreshing APT metadata (authenticating)..."
            self.updatesChanged.emit()

            def work() -> tuple[bool, str, bool, str, str, bool]:
                upd = run_cmd(["pkexec", "apt-get", "update"], timeout=120)
                chk = run_cmd(["apt", "list", "--upgradable"], timeout=30)
                reboot = Path("/var/run/reboot-required").is_file()
                return upd.ok, upd.stderr, chk.ok, chk.stdout, chk.stderr, reboot

            def done(res: tuple[bool, str, bool, str, str, bool]) -> None:
                upd_ok, upd_err, chk_ok, chk_out, chk_err, reboot = res
                self._reboot_required = reboot
                self._summary, self._updates_list = parse_upgradable_output(chk_ok, chk_out, chk_err)
                self._status_text = "Package lists refreshed." if upd_ok else f"Refresh failed: {upd_err or 'cancelled'}"
                self._busy = False
                self.updatesChanged.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._status_text = f"Refresh failed: {err}"
                self.updatesChanged.emit()

            run_in_worker(self, work, done, fail)

        @pyqtSlot()
        def applyUpdates(self) -> None:
            if self._busy:
                return
            self._busy = True
            self._status_text = "Installing signed updates (authenticating)..."
            self.updatesChanged.emit()

            def work() -> tuple[bool, str, bool, str, str, bool]:
                upg = run_cmd(["pkexec", "apt-get", "upgrade", "-y"], timeout=300)
                chk = run_cmd(["apt", "list", "--upgradable"], timeout=30)
                reboot = Path("/var/run/reboot-required").is_file()
                return upg.ok, upg.stderr, chk.ok, chk.stdout, chk.stderr, reboot

            def done(res: tuple[bool, str, bool, str, str, bool]) -> None:
                upg_ok, upg_err, chk_ok, chk_out, chk_err, reboot = res
                self._reboot_required = reboot
                self._summary, self._updates_list = parse_upgradable_output(chk_ok, chk_out, chk_err)
                self._status_text = "Updates installed successfully." if upg_ok else f"Upgrade failed: {upg_err or 'cancelled'}"
                self._busy = False
                self.updatesChanged.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._status_text = f"Upgrade failed: {err}"
                self.updatesChanged.emit()

            run_in_worker(self, work, done, fail)

    return UpdateBackend


def main() -> int:
    UpdateBackend = create_backend_class()
    backend = UpdateBackend()
    return launch_qml_app(
        app_id="bharat-updates",
        app_name="Bharat Update Manager",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"updateBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
