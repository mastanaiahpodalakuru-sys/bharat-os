"""Bharat Security Center — AppArmor, UFW, LUKS, Secure Boot, logs, and SBOM."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from bharat_common import read_os_release, run_cmd
from bharat_common.qt_app import launch_qml_app


class SecurityBackend(QObject):
    stateChanged = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._firewall_status = "Unknown"
        self._apparmor_status = "Unknown"
        self._secureboot_status = "Unknown"
        self._encryption_status = "Unknown"
        self._logs_text = ""
        self.refresh()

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

    @pyqtSlot()
    def refresh(self) -> None:
        # 1. AppArmor
        aa_param = Path("/sys/module/apparmor/parameters/enabled")
        if aa_param.is_file() and aa_param.read_text(encoding="utf-8").strip().upper() == "Y":
            self._apparmor_status = "Enabled (Kernel Enforcing)"
        else:
            aa_cmd = run_cmd(["aa-enabled"])
            self._apparmor_status = aa_cmd.stdout if aa_cmd.ok else "Not Active / Check inside VM"

        # 2. UFW Firewall
        ufw = run_cmd(["ufw", "status"])
        if ufw.ok and ufw.stdout:
            self._firewall_status = ufw.stdout.splitlines()[0]
        elif "root" in ufw.stderr.lower() or "permission" in ufw.stderr.lower():
            self._firewall_status = "Installed (admin check required)"
        else:
            self._firewall_status = ufw.stderr or "UFW unavailable"

        # 3. Secure Boot
        sb = run_cmd(["mokutil", "--sb-state"])
        if sb.ok and sb.stdout:
            self._secureboot_status = sb.stdout
        else:
            efi_dir = Path("/sys/firmware/efi/efivars")
            sb_files = list(efi_dir.glob("SecureBoot-*")) if efi_dir.is_dir() else []
            if sb_files:
                raw = sb_files[0].read_bytes()
                self._secureboot_status = "Enabled" if raw and raw[-1] == 1 else "Disabled (UEFI)"
            else:
                self._secureboot_status = "Legacy BIOS / No EFI Vars"

        # 4. LUKS Full Disk Encryption
        blk = run_cmd(["lsblk", "-J", "-o", "NAME,FSTYPE,MOUNTPOINT"])
        if blk.ok:
            if "crypto_LUKS" in blk.stdout:
                self._encryption_status = "LUKS2 Encrypted Volume Present"
            else:
                self._encryption_status = "No LUKS Volume Detected"
        else:
            self._encryption_status = "lsblk unavailable"

        # 5. Security & Warning Logs
        jlog = run_cmd(["journalctl", "-n", "40", "-p", "warning", "--no-pager"])
        self._logs_text = jlog.stdout if jlog.ok and jlog.stdout else (jlog.stderr or "No recent warning logs.")
        self.stateChanged.emit()

    @pyqtSlot(result=str)
    def enableFirewall(self) -> str:
        res = run_cmd(["pkexec", "ufw", "--force", "enable"], timeout=60)
        self.refresh()
        return "UFW Firewall enabled." if res.ok else f"Could not enable UFW: {res.stderr}"

    @pyqtSlot(result=str)
    def exportSbom(self) -> str:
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
        out = Path.home() / "bharat-os-sbom.json"
        out.write_text(json.dumps(sbom, indent=2) + "\n", encoding="utf-8")
        return f"SBOM exported ({len(packages)} packages): {out}"


def main() -> int:
    backend = SecurityBackend()
    return launch_qml_app(
        app_id="bharat-security",
        app_name="Bharat Security Center",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"securityBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
