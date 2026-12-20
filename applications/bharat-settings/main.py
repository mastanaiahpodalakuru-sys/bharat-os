"""Bharat Settings — Non-blocking unified settings panel for display, network, theme, region, and search."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from bharat_common import load_json_config, read_os_release, run_cmd, save_json_config
from bharat_common.qt_app import launch_qml_app, run_in_worker


SEARCH_CFG_FILE = "search.json"
DEFAULT_SEARCH_CFG = {
    "default_provider": "bharat-search",
    "safe_search": "moderate",
    "history_enabled": True,
}


def probe_system_settings(os_info: dict[str, str]) -> tuple[str, str, str]:
    nm = run_cmd(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "dev", "status"])
    network_summary = nm.stdout if nm.ok and nm.stdout else (nm.stderr or "NetworkManager unavailable")

    ks = run_cmd(["kscreen-doctor", "-o"])
    if ks.ok and ks.stdout:
        display_summary = ks.stdout
    else:
        xr = run_cmd(["xrandr", "--query"])
        display_summary = xr.stdout[:1200] if xr.ok else "Run inside graphical KDE Plasma session to inspect displays."

    td = run_cmd(["timedatectl", "status"])
    system_summary = (
        f"OS: {os_info.get('PRETTY_NAME', 'BHARAT OS 1.0')}\n"
        f"Vendor: {os_info.get('VENDOR_NAME', 'Ganadhipa M.S Softwares Technologies Pvt Ltd')}\n\n"
        f"{td.stdout if td.ok else td.stderr}"
    )
    return network_summary, display_summary, system_summary


def create_backend_class():
    from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

    class SettingsBackend(QObject):
        statusChanged = pyqtSignal()

        def __init__(self, defer_probe: bool = True) -> None:
            super().__init__()
            self._os = read_os_release()
            self._search_cfg = load_json_config(SEARCH_CFG_FILE, DEFAULT_SEARCH_CFG)
            self._network_summary = "Loading NetworkManager state..."
            self._display_summary = "Detecting displays..."
            self._system_summary = (
                f"OS: {self._os.get('PRETTY_NAME', 'BHARAT OS 1.0')}\n"
                f"Vendor: {self._os.get('VENDOR_NAME', 'Ganadhipa M.S Softwares Technologies Pvt Ltd')}\n"
                "Loading timedatectl status..."
            )
            self._busy = False
            if defer_probe:
                QTimer.singleShot(0, self.refreshAll)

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

        @pyqtProperty(bool, notify=statusChanged)
        def busy(self) -> bool:
            return self._busy

        @pyqtSlot()
        def refreshAll(self) -> None:
            if self._busy:
                return
            self._busy = True
            self.statusChanged.emit()

            def work() -> tuple[str, str, str]:
                return probe_system_settings(self._os)

            def done(res: tuple[str, str, str]) -> None:
                self._network_summary, self._display_summary, self._system_summary = res
                self._busy = False
                self.statusChanged.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._system_summary = f"Failed to probe settings: {err}"
                self.statusChanged.emit()

            run_in_worker(self, work, done, fail)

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

    return SettingsBackend


def main() -> int:
    SettingsBackend = create_backend_class()
    backend = SettingsBackend()
    return launch_qml_app(
        app_id="bharat-settings",
        app_name="Bharat Settings",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"settingsBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
