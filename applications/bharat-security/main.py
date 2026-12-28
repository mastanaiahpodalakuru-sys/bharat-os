"""Bharat Security Center — Non-blocking AppArmor, UFW, LUKS, Secure Boot, logs, and SBOM."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from bharat_common import read_os_release, run_cmd
from bharat_common.qt_app import launch_qml_app, run_in_worker


def probe_security_state() -> tuple[str, str, str, str, str]:
    aa_param = Path("/sys/module/apparmor/parameters/enabled")
    if aa_param.is_file() and aa_param.read_text(encoding="utf-8").strip().upper() == "Y":
        apparmor_status = "Enabled (Kernel Enforcing)"
    else:
        aa_cmd = run_cmd(["aa-enabled"])
        apparmor_status = aa_cmd.stdout if aa_cmd.ok else "Not Active / Check inside VM"

    ufw = run_cmd(["ufw", "status"])
    if ufw.ok and ufw.stdout:
        firewall_status = ufw.stdout.splitlines()[0]
    elif "root" in ufw.stderr.lower() or "permission" in ufw.stderr.lower():
        firewall_status = "Installed (admin check required)"
    else:
        firewall_status = ufw.stderr or "UFW unavailable"

    sb = run_cmd(["mokutil", "--sb-state"])
    if sb.ok and sb.stdout:
        secureboot_status = sb.stdout
    else:
        efi_dir = Path("/sys/firmware/efi/efivars")
        sb_files = list(efi_dir.glob("SecureBoot-*")) if efi_dir.is_dir() else []
        if sb_files:
            try:
                raw = sb_files[0].read_bytes()
                secureboot_status = "Enabled" if raw and raw[-1] == 1 else "Disabled (UEFI)"
            except OSError:
                secureboot_status = "UEFI SecureBoot var unreadable (admin required)"
        else:
            secureboot_status = "Legacy BIOS / No EFI Vars"

    blk = run_cmd(["lsblk", "-J", "-o", "NAME,FSTYPE,MOUNTPOINT"])
    if blk.ok:
        encryption_status = "LUKS2 Encrypted Volume Present" if "crypto_LUKS" in blk.stdout else "No LUKS Volume Detected"
    else:
        encryption_status = "lsblk unavailable"

    jlog = run_cmd(["journalctl", "-n", "40", "-p", "warning", "--no-pager"])
    logs_text = jlog.stdout if jlog.ok and jlog.stdout else (jlog.stderr or "No recent warning logs.")
    return apparmor_status, firewall_status, secureboot_status, encryption_status, logs_text


def export_spdx_sbom(output_path: Path | None = None) -> str:
    dpkg = run_cmd(["dpkg-query", "-W", "-f=${Package}\t${Version}\t${Architecture}\n"], timeout=30)
    if not dpkg.ok:
        return f"SBOM generation requires dpkg-query: {dpkg.stderr}"
    packages = []
    for line in dpkg.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            packages.append({"name": parts[0], "version": parts[1], "arch": parts[2]})
    sbom = {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "name": read_os_release().get("PRETTY_NAME", "BHARAT OS 1.0"),
        "created": datetime.now(timezone.utc).isoformat(),
        "packageCount": len(packages),
        "packages": packages,
    }
    out = output_path or (Path.home() / "bharat-os-sbom.json")
    out.write_text(json.dumps(sbom, indent=2) + "\n", encoding="utf-8")
    return f"SBOM exported ({len(packages)} packages): {out}"


def create_backend_class():
    from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

    class SecurityBackend(QObject):
        stateChanged = pyqtSignal()

        def __init__(self, defer_probe: bool = True) -> None:
            super().__init__()
            self._firewall_status = "Checking..."
            self._apparmor_status = "Checking..."
            self._secureboot_status = "Checking..."
            self._encryption_status = "Checking..."
            self._logs_text = "Loading recent security logs..."
            self._status_text = ""
            self._busy = False
            if defer_probe:
                QTimer.singleShot(0, self.refresh)

        @pyqtProperty(str, notify=stateChanged)
        def firewallStatus(self) -> str:
            return self._firewall_status

        @pyqtProperty(str, notify=stateChanged)
        def apparmorStatus(self) -> str:
            return self._apparmor_status

        @pyqtProperty(str, notify=stateChanged)
        def secureBootStatus(self) -> str:
            return self._secureboot_status

        @pyqtProperty(str, notify=stateChanged)
        def encryptionStatus(self) -> str:
            return self._encryption_status

        @pyqtProperty(str, notify=stateChanged)
        def logsText(self) -> str:
            return self._logs_text

        @pyqtProperty(str, notify=stateChanged)
        def statusText(self) -> str:
            return self._status_text

        @pyqtProperty(bool, notify=stateChanged)
        def busy(self) -> bool:
            return self._busy

        @pyqtSlot()
        def refresh(self) -> None:
            if self._busy:
                return
            self._busy = True
            self.stateChanged.emit()

            def done(res: tuple[str, str, str, str, str]) -> None:
                (
                    self._apparmor_status,
                    self._firewall_status,
                    self._secureboot_status,
                    self._encryption_status,
                    self._logs_text,
                ) = res
                self._busy = False
                self.stateChanged.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._status_text = f"Security probe error: {err}"
                self.stateChanged.emit()

            run_in_worker(self, probe_security_state, done, fail)

        @pyqtSlot()
        def enableFirewall(self) -> None:
            if self._busy:
                return
            self._busy = True
            self._status_text = "Enabling UFW Firewall (authenticating)..."
            self.stateChanged.emit()

            def work() -> tuple[bool, str, tuple[str, str, str, str, str]]:
                res = run_cmd(["pkexec", "ufw", "--force", "enable"], timeout=60)
                return res.ok, res.stderr, probe_security_state()

            def done(res: tuple[bool, str, tuple[str, str, str, str, str]]) -> None:
                ok, err, state = res
                (
                    self._apparmor_status,
                    self._firewall_status,
                    self._secureboot_status,
                    self._encryption_status,
                    self._logs_text,
                ) = state
                self._status_text = "UFW Firewall enabled." if ok else f"Could not enable UFW: {err or 'cancelled'}"
                self._busy = False
                self.stateChanged.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._status_text = f"Could not enable UFW: {err}"
                self.stateChanged.emit()

            run_in_worker(self, work, done, fail)

        @pyqtSlot()
        def exportSbom(self) -> None:
            if self._busy:
                return
            self._busy = True
            self._status_text = "Generating SPDX-2.3 SBOM..."
            self.stateChanged.emit()

            def done(msg: str) -> None:
                self._status_text = msg
                self._busy = False
                self.stateChanged.emit()

            def fail(err: str) -> None:
                self._status_text = f"SBOM export failed: {err}"
                self._busy = False
                self.stateChanged.emit()

            run_in_worker(self, export_spdx_sbom, done, fail)

    return SecurityBackend


def main() -> int:
    SecurityBackend = create_backend_class()
    backend = SecurityBackend()
    return launch_qml_app(
        app_id="bharat-security",
        app_name="Bharat Security Center",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"securityBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
