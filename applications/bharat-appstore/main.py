"""Bharat App Store — Real APT / dpkg software browser, search, and Polkit installer."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from bharat_common import run_cmd
from bharat_common.qt_app import launch_qml_app


SAFE_PKG_RE = re.compile(r"^[a-z0-9][a-z0-9+.-]+$")

FEATURED_APPS = [
    {"pkg": "firefox-esr", "title": "Firefox ESR", "category": "Browser", "summary": "Fast, privacy-respecting web browser"},
    {"pkg": "libreoffice", "title": "LibreOffice", "category": "Office", "summary": "Full document, spreadsheet, and presentation suite"},
    {"pkg": "vlc", "title": "VLC Media Player", "category": "Media", "summary": "Play video and audio formats effortlessly"},
    {"pkg": "gimp", "title": "GIMP", "category": "Design", "summary": "GNU Image Manipulation Program"},
    {"pkg": "okular", "title": "Okular", "category": "Documents", "summary": "PDF and universal document viewer"},
    {"pkg": "kate", "title": "Kate Editor", "category": "Developer", "summary": "Advanced multi-document text and code editor"},
]


class AppStoreBackend(QObject):
    catalogChanged = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._results_text = self._format_featured()
        self._installed_cache = self._load_installed()

    def _load_installed(self) -> set[str]:
        res = run_cmd(["dpkg-query", "-W", "-f=${Package}\n"], timeout=20)
        return set(res.stdout.splitlines()) if res.ok else set()

    def _format_featured(self) -> str:
        installed = self._load_installed()
        lines = []
        for item in FEATURED_APPS:
            state = "INSTALLED" if item["pkg"] in installed else "AVAILABLE"
            lines.append(f"[{state}] {item['pkg']} — {item['title']} ({item['category']}): {item['summary']}")
        return "\n".join(lines)

    @pyqtProperty(str, notify=catalogChanged)
    def resultsText(self) -> str:
        return self._results_text

    @pyqtSlot(str)
    def searchPackages(self, query: str) -> None:
        q = query.strip()
        if not q:
            self._results_text = self._format_featured()
            self.catalogChanged.emit()
            return
        res = run_cmd(["apt-cache", "search", q], timeout=20)
        if not res.ok:
            self._results_text = res.stderr or "apt-cache unavailable on this host."
        else:
            lines = res.stdout.splitlines()[:40]
            self._results_text = "\n".join(lines) if lines else f"No packages found for '{q}'."
        self.catalogChanged.emit()

    @pyqtSlot(str, result=str)
    def installPackage(self, pkg_name: str) -> str:
        pkg = pkg_name.strip()
        if not SAFE_PKG_RE.match(pkg):
            return "Invalid package name."
        res = run_cmd(["pkexec", "apt-get", "install", "-y", pkg], timeout=300)
        self._installed_cache = self._load_installed()
        self.catalogChanged.emit()
        return f"Installed {pkg}." if res.ok else f"Install failed: {res.stderr}"

    @pyqtSlot(str, result=str)
    def removePackage(self, pkg_name: str) -> str:
        pkg = pkg_name.strip()
        if not SAFE_PKG_RE.match(pkg):
            return "Invalid package name."
        res = run_cmd(["pkexec", "apt-get", "remove", "-y", pkg], timeout=300)
        self._installed_cache = self._load_installed()
        self.catalogChanged.emit()
        return f"Removed {pkg}." if res.ok else f"Remove failed: {res.stderr}"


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
