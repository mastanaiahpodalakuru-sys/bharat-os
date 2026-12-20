"""Bharat Search Desktop App — Non-blocking Qt 6 / QML desktop search client."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# Allow running both standalone and via /usr/lib/bharatos
SEARCH_ROOT = Path(__file__).resolve().parent.parent
if str(SEARCH_ROOT) not in sys.path:
    sys.path.insert(0, str(SEARCH_ROOT))

from backend.providers import CATEGORIES, select_provider  # noqa: E402
from bharat_common.qt_app import launch_qml_app, run_in_worker  # noqa: E402


def execute_provider_search(query: str, category: str, language: str) -> tuple[str, str]:
    """Run async SearchProvider query inside an isolated worker event loop."""
    provider = select_provider()
    resp = asyncio.run(
        provider.search(
            query=query,
            category=category or "all",
            language=language or "en-IN",
            region="IN",
            safe_search="moderate",
        )
    )
    disclosure = f"Provider: {resp.provider_used} — {resp.disclosure}"
    if not resp.results:
        return disclosure, "No matching results."
    formatted = "\n\n".join(
        f"{i+1}. {r['title']}\n   {r['url']}\n   {r['snippet']}"
        for i, r in enumerate(resp.results)
    )
    return disclosure, formatted


def create_backend_class():
    from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

    class SearchDesktopBackend(QObject):
        resultsUpdated = pyqtSignal()

        def __init__(self) -> None:
            super().__init__()
            self._disclosure = "Configure Brave or Google Search API keys for full web search, or search India public portals now."
            self._results_text = ""
            self._busy = False

        @pyqtProperty("QStringList", constant=True)
        def categories(self) -> list[str]:
            return CATEGORIES

        @pyqtProperty(str, notify=resultsUpdated)
        def disclosure(self) -> str:
            return self._disclosure

        @pyqtProperty(str, notify=resultsUpdated)
        def resultsText(self) -> str:
            return self._results_text

        @pyqtProperty(bool, notify=resultsUpdated)
        def busy(self) -> bool:
            return self._busy

        @pyqtSlot(str, str, str)
        def search(self, query: str, category: str, language: str) -> None:
            q = query.strip()
            if not q or self._busy:
                return
            self._busy = True
            self._disclosure = f"Searching '{q}'..."
            self.resultsUpdated.emit()

            def work() -> tuple[str, str]:
                return execute_provider_search(q, category, language)

            def done(res: tuple[str, str]) -> None:
                self._disclosure, self._results_text = res
                self._busy = False
                self.resultsUpdated.emit()

            def fail(err: str) -> None:
                self._results_text = f"Search error: {err}"
                self._busy = False
                self.resultsUpdated.emit()

            run_in_worker(self, work, done, fail)

    return SearchDesktopBackend


def main() -> int:
    SearchDesktopBackend = create_backend_class()
    backend = SearchDesktopBackend()
    return launch_qml_app(
        app_id="bharat-search",
        app_name="Bharat Search",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"searchBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
