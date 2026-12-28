"""Bharat App Store — Non-blocking APT / dpkg browser with Qt-thread-safe workers."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from bharat_common import run_cmd
from bharat_common.qt_app import launch_qml_app, resolve_app_icon_url, run_in_worker


SAFE_PKG_RE = re.compile(r"^[a-z0-9][a-z0-9+.-]+$")

FEATURED_APPS = [
    {"pkg": "firefox-esr", "title": "Firefox ESR", "category": "Browser", "icon": "internet-web-browser", "summary": "Fast, privacy-respecting web browser"},
    {"pkg": "libreoffice", "title": "LibreOffice", "category": "Office", "icon": "libreoffice-startcenter", "summary": "Full document, spreadsheet, and presentation suite"},
    {"pkg": "vlc", "title": "VLC Media Player", "category": "Media", "icon": "vlc", "summary": "Play video and audio formats effortlessly"},
    {"pkg": "gimp", "title": "GIMP", "category": "Design", "icon": "gimp", "summary": "GNU Image Manipulation Program"},
    {"pkg": "okular", "title": "Okular", "category": "Documents", "icon": "okular", "summary": "PDF and universal document viewer"},
    {"pkg": "ark", "title": "Ark File Extractor", "category": "Utilities", "icon": "utilities-file-archiver", "summary": "Extract and create ZIP, TAR.GZ, and 7Z archives in Dolphin"},
    {"pkg": "kate", "title": "Kate Editor", "category": "Developer", "icon": "kate", "summary": "Advanced multi-document text and code editor"},
    {"pkg": "bharat-search", "title": "Bharat Search", "category": "Built-in", "icon": "bharat-search", "summary": "Privacy-respecting, India-focused search engine"},
    {"pkg": "bharat-security", "title": "Bharat Security Center", "category": "Built-in", "icon": "bharat-security", "summary": "AppArmor, UFW firewall, Secure Boot & SBOM"},
]


def query_installed_packages() -> set[str]:
    res = run_cmd(["dpkg-query", "-W", "-f=${Package}\n"], timeout=20)
    installed = set(res.stdout.splitlines()) if res.ok else set()
    for builtin in ("bharat-search", "bharat-security", "bharat-welcome", "bharat-settings"):
        if Path(f"/usr/bin/{builtin}").is_file():
            installed.add(builtin)
    return installed


def build_featured_items(installed: set[str]) -> list[dict[str, object]]:
    return [
        {
            "pkg": entry["pkg"],
            "title": entry["title"],
            "category": entry["category"],
            "summary": entry["summary"],
            "iconUrl": resolve_app_icon_url(entry["icon"], fallback="bharat-appstore"),
            "installed": entry["pkg"] in installed,
            "builtin": entry["pkg"].startswith("bharat-"),
        }
        for entry in FEATURED_APPS
    ]


def query_catalog(query: str) -> tuple[list[dict[str, object]], str]:
    installed = query_installed_packages()
    q = query.strip()
    if not q:
        items = build_featured_items(installed)
        return items, f"Showing {len(items)} featured BHARAT OS & Debian apps."
    res = run_cmd(["apt-cache", "search", q], timeout=20)
    if not res.ok:
        return [], res.stderr or "apt-cache unavailable on this host."
    items: list[dict[str, object]] = []
    for line in res.stdout.splitlines()[:40]:
        pkg, desc = line.split(" - ", 1) if " - " in line else (line, "")
        pkg = pkg.strip()
        items.append(
            {
                "pkg": pkg,
                "title": pkg,
                "category": "APT Package",
                "summary": desc.strip(),
                "iconUrl": resolve_app_icon_url(pkg, fallback="bharat-appstore"),
                "installed": pkg in installed,
                "builtin": False,
            }
        )
    return items, f"Found {len(items)} packages matching '{q}'."


def create_backend_class():
    from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

    class AppStoreBackend(QObject):
        catalogChanged = pyqtSignal()
        statusChanged = pyqtSignal()

        def __init__(self, defer_probe: bool = True) -> None:
            super().__init__()
            self._last_query = ""
            self._busy = False
            self._status = "Loading featured BHARAT OS & Debian apps..."
            self._catalog_items: list[dict[str, object]] = build_featured_items(set())
            if defer_probe:
                QTimer.singleShot(0, lambda: self.searchPackages(""))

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
            self._status = "Searching packages..." if q else "Refreshing featured apps..."
            self.statusChanged.emit()

            def work() -> tuple[list[dict[str, object]], str]:
                return query_catalog(q)

            def done(res: tuple[list[dict[str, object]], str]) -> None:
                self._catalog_items, self._status = res
                self.catalogChanged.emit()
                self.statusChanged.emit()

            def fail(err: str) -> None:
                self._status = f"Search error: {err}"
                self.statusChanged.emit()

            run_in_worker(self, work, done, fail)

        def _run_pkg_op(self, action: str, pkg: str) -> None:
            if self._busy:
                return
            self._busy = True
            self._status = f"{'Installing' if action == 'install' else 'Removing'} {pkg} (authenticating)..."
            self.statusChanged.emit()

            def work() -> tuple[bool, str, list[dict[str, object]]]:
                if action == "install":
                    # Single pkexec prompt using positional arg (no shell interpolation)
                    res = run_cmd(
                        ["pkexec", "sh", "-c", 'apt-get update && apt-get install -y -- "$1"', "bharat-appstore", pkg],
                        timeout=360,
                    )
                else:
                    res = run_cmd(["pkexec", "apt-get", "remove", "-y", "--", pkg], timeout=300)
                items, _ = query_catalog(self._last_query)
                return res.ok, res.stderr, items

            def done(res: tuple[bool, str, list[dict[str, object]]]) -> None:
                ok, err, items = res
                self._catalog_items = items
                self._busy = False
                if ok:
                    self._status = f"{'Installed' if action == 'install' else 'Removed'} {pkg} successfully."
                else:
                    self._status = f"{action.title()} failed for {pkg}: {err or 'cancelled or network unavailable'}"
                self.catalogChanged.emit()
                self.statusChanged.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._status = f"{action.title()} error: {err}"
                self.statusChanged.emit()

            run_in_worker(self, work, done, fail)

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

    return AppStoreBackend


def main() -> int:
    AppStoreBackend = create_backend_class()
    backend = AppStoreBackend()
    return launch_qml_app(
        app_id="bharat-appstore",
        app_name="Bharat App Store",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"storeBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
