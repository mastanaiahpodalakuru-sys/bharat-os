"""QML / PyQt6 bootstrap helper shared across all BHARAT OS native desktop apps."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from . import PALETTE


def launch_qml_app(
    app_id: str,
    app_name: str,
    qml_file: Path,
    context_objects: Optional[dict[str, object]] = None,
) -> int:
    """Start a Qt 6 / QML application with BHARAT OS palette context."""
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

    icon = QIcon.fromTheme(app_id)
    if not icon.isNull():
        app.setWindowIcon(icon)

    engine = QQmlApplicationEngine()
    root_ctx = engine.rootContext()
    root_ctx.setContextProperty("BharatPalette", PALETTE)
    if context_objects:
        for name, obj in context_objects.items():
            root_ctx.setContextProperty(name, obj)

    engine.load(QUrl.fromLocalFile(str(qml_file.resolve())))
    if not engine.rootObjects():
        return 1
    return app.exec()
