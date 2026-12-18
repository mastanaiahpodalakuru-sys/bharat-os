"""Bharat App Store — Real APT / dpkg software browser with icons and Polkit installer."""

from __future__ import annotations

import re
import sys
import threading
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from bharat_common import run_cmd
from bharat_common.qt_app import launch_qml_app, resolve_app_icon_url


SAFE_PKG_RE = re.compile(r"^[a-z0-9][a-z0-9+.-]+$")

FEATURED_APPS = [
    {"pkg": "firefox-esr", "title": "Firefox ESR", "category": "Browser", "icon": "internet-web-browser", "summary": "Fast, privacy-respecting web browser"},
    {"pkg": "libreoffice", "title": "LibreOffice", "category": "Office", "icon": "libreoffice-startcenter", "summary": "Full document, spreadsheet, and presentation suite"},
    {"pkg": "vlc", "title": "VLC Media Player", "category": "Media", "icon": "vlc", "summary": "Play video and audio formats effortlessly"},
    {"pkg": "gimp", "title": "GIMP", "category": "Design", "icon": "gimp", "summary": "GNU Image Manipulation Program"},
    {"pkg": "okular", "title": "Okular", "category": "Documents", "icon": "okular", "summary": "PDF and universal document viewer"},
    {"pkg": "kate", "title": "Kate Editor", "category": "Developer", "icon": "kate", "summary": "Advanced multi-document text and code editor"},
    {"pkg": "bharat-search", "title": "Bharat Search", "category": "Built-in", "icon": "bharat-search", "summary": "Privacy-respecting, India-focused search engine"},
    {"pkg": "bharat-security", "title": "Bharat Security Center", "category": "Built-in", "icon": "bharat-security", "summary": "AppArmor, UFW firewall, Secure Boot & SBOM"},
]


class AppStoreBackend(QObject):
    catalogChanged = pyqtSignal()
    statusChanged = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._installed_cache = self._load_installed()
        self._last_query = ""
        self._busy = False
        self._status = "Click Featured apps or search Debian / BHARAT OS packages."
        self._catalog_items: list[dict[str, object]] = self._build_featured_items()

    def _load_installed(self) -> set[str]:
        res = run_cmd(["dpkg-query", "-W", "-f=${Package}\n"], timeout=20)
        installed = set(res.stdout.splitlines()) if res.ok else set()
        # Include built-in Bharat OS wrappers present in /usr/bin
        for builtin in ("bharat-search", "bharat-security", "bharat-welcome", "bharat-settings"):
            if Path(f"/usr/bin/{builtin}").is_file():
                installed.add(builtin)
        return installed

    def _build_featured_items(self) -> list[dict[str, object]]:
        items: list[dict[str, object]] = []
        for entry in FEATURED_APPS:
            pkg = entry["pkg"]
            items.append(
                {
                    "pkg": pkg,
                    "title": entry["title"],
                    "category": entry["category"],
                    "summary": entry["summary"],
                    "iconUrl": resolve_app_icon_url(entry["icon"], fallback="bharat-appstore"),
                    "installed": pkg in self._installed_cache,
                    "builtin": pkg.startswith("bharat-"),
                }
            )
        return items

    @pyqtProperty("QVariantList", notify=catalogChanged)
    def catalogItems(self) -> list[dict[str, object]]:
        return self._catalog_items

    @pyqtProperty(str, notify=statusChanged)
    def statusText(self) -> str:
        return self._status

    @pyqtProperty(bool, notify=statusChanged)
    def busy(self) -> bool:
        return self._busy

    @pyqtSlot(str)
    def searchPackages(self, query: str) -> None:
        q = query.strip()
        self._last_query = q
        self._installed_cache = self._load_installed()
        if not q:
            self._catalog_items = self._build_featured_items()
            self._status = f"Showing {len(self._catalog_items)} featured BHARAT OS & Debian apps."
            self.catalogChanged.emit()
            self.statusChanged.emit()
            return

        res = run_cmd(["apt-cache", "search", q], timeout=20)
        if not res.ok:
            self._catalog_items = []
            self._status = res.stderr or "apt-cache unavailable on this host."
        else:
            items: list[dict[str, object]] = []
            for line in res.stdout.splitlines()[:40]:
                if " - " in line:
                    pkg, desc = line.split(" - ", 1)
                else:
                    pkg, desc = line, ""
                pkg = pkg.strip()
                items.append(
                    {
                        "pkg": pkg,
                        "title": pkg,
                        "category": "APT Package",
                        "summary": desc.strip(),
                        "iconUrl": resolve_app_icon_url(pkg, fallback="bharat-appstore"),
                        "installed": pkg in self._installed_cache,
                        "builtin": False,
                    }
                )
            self._catalog_items = items
            self._status = f"Found {len(items)} packages matching '{q}'."
        self.catalogChanged.emit()
        self.statusChanged.emit()

    def _run_pkg_op(self, action: str, pkg: str) -> None:
        self._busy = True
        self._status = f"{'Installing' if action == 'install' else 'Removing'} {pkg} (authenticating)..."
        self.statusChanged.emit()

        def worker() -> None:
            if action == "install":
                run_cmd(["pkexec", "apt-get", "update"], timeout=120)
            res = run_cmd(["pkexec", "apt-get", action, "-y", pkg], timeout=300)
            self._installed_cache = self._load_installed()
            self._busy = False
            if res.ok:
                self._status = f"{'Installed' if action == 'install' else 'Removed'} {pkg} successfully."
            else:
                self._status = f"{action.title()} failed for {pkg}: {res.stderr or 'cancelled or network unavailable'}"
            self.searchPackages(self._last_query)
            self.statusChanged.emit()

        threading.Thread(target=worker, daemon=True).start()

    @pyqtSlot(str)
    def installPackage(self, pkg_name: str) -> None:
        pkg = pkg_name.strip()
        if not SAFE_PKG_RE.match(pkg):
            self._status = "Select an app card or enter a valid package name (e.g. vlc)."
            self.statusChanged.emit()
            return
        self._run_pkg_op("install", pkg)

    @pyqtSlot(str)
    def removePackage(self, pkg_name: str) -> None:
        pkg = pkg_name.strip()
        if not SAFE_PKG_RE.match(pkg):
            self._status = "Select an app card or enter a valid package name (e.g. vlc)."
            self.statusChanged.emit()
            return
        if pkg.startswith("bharat-"):
            self._status = f"{pkg} is a core BHARAT OS component."
            self.statusChanged.emit()
            return
        self._run_pkg_op("remove", pkg)


def main() -> int:
    backend = AppStoreBackend()
    return launch_qml_app(
        app_id="bharat-appstore",
        app_name="Bharat App Store",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"storeBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
