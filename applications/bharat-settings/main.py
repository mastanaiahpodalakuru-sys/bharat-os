"""Bharat Settings — Unified settings panel for display, network, theme, region, and search."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from bharat_common import load_json_config, read_os_release, run_cmd, save_json_config
from bharat_common.qt_app import launch_qml_app


SEARCH_CFG_FILE = "search.json"
DEFAULT_SEARCH_CFG = {
    "default_provider": "bharat-search",
    "safe_search": "moderate",
    "history_enabled": True,
}


class SettingsBackend(QObject):
    statusChanged = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._os = read_os_release()
        self._search_cfg = load_json_config(SEARCH_CFG_FILE, DEFAULT_SEARCH_CFG)
        self._network_summary = ""
        self._display_summary = ""
        self._system_summary = ""
        self.refreshAll()

    @pyqtProperty(str, notify=statusChanged)
    def networkSummary(self) -> str:
        return self._network_summary

    @pyqtProperty(str, notify=statusChanged)
    def displaySummary(self) -> str:
        return self._display_summary

    @pyqtProperty(str, notify=statusChanged)
    def systemSummary(self) -> str:
        return self._system_summary

    @pyqtProperty(str, notify=statusChanged)
    def searchProvider(self) -> str:
        return str(self._search_cfg.get("default_provider", "bharat-search"))

    @pyqtSlot()
    def refreshAll(self) -> None:
        nm = run_cmd(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "dev", "status"])
        self._network_summary = nm.stdout if nm.ok and nm.stdout else (nm.stderr or "NetworkManager unavailable")

        ks = run_cmd(["kscreen-doctor", "-o"])
        if ks.ok and ks.stdout:
            self._display_summary = ks.stdout
        else:
            xr = run_cmd(["xrandr", "--query"])
            self._display_summary = xr.stdout[:1200] if xr.ok else "Run inside graphical KDE Plasma session to inspect displays."

        td = run_cmd(["timedatectl", "status"])
        self._system_summary = (
            f"OS: {self._os.get('PRETTY_NAME', 'BHARAT OS 1.0')}\n"
            f"Vendor: {self._os.get('VENDOR_NAME', 'Ganadhipa M.S Softwares Technologies Pvt Ltd')}\n\n"
            f"{td.stdout if td.ok else td.stderr}"
        )
        self.statusChanged.emit()

    @pyqtSlot(str, result=str)
    def setColorScheme(self, scheme: str) -> str:
        if scheme not in {"BharatMidnight", "BharatDaylight"}:
            return "Unsupported color scheme"
        res = run_cmd(["plasma-apply-colorscheme", scheme])
        return f"Color scheme set to {scheme}" if res.ok else (res.stderr or "KDE session required")

    @pyqtSlot(str, result=str)
    def setSearchProvider(self, provider: str) -> str:
        if provider not in {"bharat-search", "duckduckgo", "brave", "google"}:
            return "Invalid provider"
        self._search_cfg["default_provider"] = provider
        save_json_config(SEARCH_CFG_FILE, self._search_cfg)
        self.statusChanged.emit()
        return f"Default search provider saved: {provider}"

    @pyqtSlot(str)
    def openKcm(self, kcm_name: str) -> None:
        allowed = {"kcm_kscreen", "kcm_networkmanagement", "kcm_lookandfeel", "kcm_clock"}
        if kcm_name not in allowed:
            return
        try:
            subprocess.Popen(["systemsettings", kcm_name], start_new_session=True)
        except OSError:
            pass


def main() -> int:
    backend = SettingsBackend()
    return launch_qml_app(
        app_id="bharat-settings",
        app_name="Bharat Settings",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"settingsBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
