"""QML / PyQt6 bootstrap and safe background worker helpers for BHARAT OS."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Callable, Optional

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


def build_qml_palette() -> dict[str, str]:
    """Return both camelCase (QML) and snake_case color tokens for BharatPalette."""
    qml_map = dict(PALETTE)
    for k, v in PALETTE.items():
        parts = k.split("_")
        camel = parts[0] + "".join(p.capitalize() for p in parts[1:])
        qml_map[camel] = v
    return qml_map


def run_in_worker(
    owner: Any,
    fn: Callable[[], Any],
    on_success: Callable[[Any], None],
    on_error: Optional[Callable[[str], None]] = None,
) -> Any:
    """Execute a blocking callable in a QThread and deliver results on the owner's Qt thread."""
    from PyQt6.QtCore import QObject, QThread, pyqtSignal, pyqtSlot

    class _Worker(QObject):
        finished = pyqtSignal(object)
        failed = pyqtSignal(str)
        done = pyqtSignal()

        def __init__(self, target: Callable[[], Any]) -> None:
            super().__init__()
            self._target = target

        @pyqtSlot()
        def run(self) -> None:
            try:
                result = self._target()
                self.finished.emit(result)
            except Exception as exc:  # noqa: BLE001
                self.failed.emit(str(exc))
            finally:
                self.done.emit()

    if not hasattr(owner, "_active_workers"):
        owner._active_workers = set()

    thread = QThread()
    worker = _Worker(fn)
    worker.moveToThread(thread)
    pair = (thread, worker)
    owner._active_workers.add(pair)

    def _cleanup() -> None:
        owner._active_workers.discard(pair)
        worker.deleteLater()
        thread.deleteLater()

    thread.started.connect(worker.run)
    worker.finished.connect(on_success)
    if on_error is not None:
        worker.failed.connect(on_error)
    worker.done.connect(thread.quit)
    thread.finished.connect(_cleanup)
    thread.start()
    return thread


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
    root_ctx.setContextProperty("BharatPalette", build_qml_palette())
    root_ctx.setContextProperty("BharatAppIcon", icon_url)
    if context_objects:
        for name, obj in context_objects.items():
            root_ctx.setContextProperty(name, obj)

    engine.load(QUrl.fromLocalFile(str(qml_file.resolve())))
    if not engine.rootObjects():
        return 1
    return app.exec()
