"""QML / PyQt6 bootstrap helper shared across all BHARAT OS native desktop apps."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

from . import PALETTE


def _resolve_icons_dir() -> Path:
    system_dir = Path("/usr/share/icons/bharat-icons/scalable/apps")
    if system_dir.is_dir():
        return system_dir
    repo_dir = Path(__file__).resolve().parent.parent.parent / "branding" / "icons" / "bharat-icons" / "scalable" / "apps"
    return repo_dir


def resolve_app_icon_url(icon_name: str, fallback: str = "bharat-appstore") -> str:
    """Find an SVG/PNG icon URL from bharat-icons or system icon directories."""
    bharat_apps = _resolve_icons_dir()
    for candidate_name in (icon_name, fallback):
        for ext in (".svg", ".png"):
            p = bharat_apps / f"{candidate_name}{ext}"
            if p.is_file():
                return p.as_uri()
    for base in (
        Path("/usr/share/icons/hicolor/scalable/apps"),
        Path("/usr/share/icons/hicolor/48x48/apps"),
        Path("/usr/share/icons/breeze/apps/48"),
        Path("/usr/share/pixmaps"),
    ):
        for ext in (".svg", ".png"):
            p = base / f"{icon_name}{ext}"
            if p.is_file():
                return p.as_uri()
    fb = bharat_apps / f"{fallback}.svg"
    return fb.as_uri() if fb.is_file() else ""


def _build_midnight_palette():
    from PyQt6.QtGui import QColor, QPalette

    pal = QPalette()
    navy = QColor(PALETTE["midnight_navy"])
    indigo = QColor(PALETTE["deep_indigo"])
    slate = QColor(PALETTE["slate_navy"])
    ivory = QColor(PALETTE["ivory"])
    muted = QColor(PALETTE["muted_silver"])
    saffron = QColor(PALETTE["saffron"])

    pal.setColor(QPalette.ColorRole.Window, navy)
    pal.setColor(QPalette.ColorRole.WindowText, ivory)
    pal.setColor(QPalette.ColorRole.Base, indigo)
    pal.setColor(QPalette.ColorRole.AlternateBase, slate)
    pal.setColor(QPalette.ColorRole.Text, ivory)
    pal.setColor(QPalette.ColorRole.PlaceholderText, muted)
    pal.setColor(QPalette.ColorRole.Button, indigo)
    pal.setColor(QPalette.ColorRole.ButtonText, ivory)
    pal.setColor(QPalette.ColorRole.Highlight, saffron)
    pal.setColor(QPalette.ColorRole.HighlightedText, navy)
    pal.setColor(QPalette.ColorRole.ToolTipBase, navy)
    pal.setColor(QPalette.ColorRole.ToolTipText, ivory)
    return pal


def launch_qml_app(
    app_id: str,
    app_name: str,
    qml_file: Path,
    context_objects: Optional[dict[str, object]] = None,
) -> int:
    """Start a Qt 6 / QML application with BHARAT OS dark palette and icon context."""
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    try:
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QGuiApplication, QIcon
        from PyQt6.QtQml import QQmlApplicationEngine
    except ImportError as exc:
        print(
            f"[{app_name}] PyQt6 / Qt 6 is required on Linux target: {exc}",
            file=sys.stderr,
        )
        return 1

    app = QGuiApplication(sys.argv)
    app.setApplicationName(app_name)
    app.setOrganizationName("Ganadhipa M.S Softwares Technologies Pvt Ltd")
    app.setDesktopFileName(app_id)
    app.setPalette(_build_midnight_palette())

    icon_url = resolve_app_icon_url(app_id, fallback="bharat-start")
    if icon_url.startswith("file://"):
        app.setWindowIcon(QIcon(icon_url.removeprefix("file://")))
    else:
        icon = QIcon.fromTheme(app_id)
        if not icon.isNull():
            app.setWindowIcon(icon)

    engine = QQmlApplicationEngine()
    root_ctx = engine.rootContext()
    root_ctx.setContextProperty("BharatPalette", PALETTE)
    root_ctx.setContextProperty("BharatAppIcon", icon_url)
    if context_objects:
        for name, obj in context_objects.items():
            root_ctx.setContextProperty(name, obj)

    engine.load(QUrl.fromLocalFile(str(qml_file.resolve())))
    if not engine.rootObjects():
        return 1
    return app.exec()
