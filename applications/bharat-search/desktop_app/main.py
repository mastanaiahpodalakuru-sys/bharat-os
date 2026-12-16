"""Bharat Search Desktop App — Native Qt 6 / QML desktop search client."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

# Allow running both standalone and via /usr/lib/bharatos
SEARCH_ROOT = Path(__file__).resolve().parent.parent
if str(SEARCH_ROOT) not in sys.path:
    sys.path.insert(0, str(SEARCH_ROOT))

from backend.providers import CATEGORIES, select_provider  # noqa: E402
from bharat_common.qt_app import launch_qml_app  # noqa: E402


class SearchDesktopBackend(QObject):
    resultsUpdated = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._disclosure = "Configure Brave or Google Search API keys for full web search, or search India public portals now."
        self._results_text = ""

    @pyqtProperty("QStringList", constant=True)
    def categories(self) -> list[str]:
        return CATEGORIES

    @pyqtProperty(str, notify=resultsUpdated)
    def disclosure(self) -> str:
        return self._disclosure

    @pyqtProperty(str, notify=resultsUpdated)
    def resultsText(self) -> str:
        return self._results_text

    @pyqtSlot(str, str, str)
    def search(self, query: str, category: str, language: str) -> None:
        q = query.strip()
        if not q:
            return
        provider = select_provider()
        try:
            resp = asyncio.run(
                provider.search(
                    query=q,
                    category=category or "all",
                    language=language or "en-IN",
                    region="IN",
                    safe_search="moderate",
                )
            )
            self._disclosure = f"Provider: {resp.provider_used} — {resp.disclosure}"
            if not resp.results:
                self._results_text = "No matching results."
            else:
                self._results_text = "\n\n".join(
                    f"{i+1}. {r['title']}\n   {r['url']}\n   {r['snippet']}"
                    for i, r in enumerate(resp.results)
                )
        except Exception as exc:  # noqa: BLE001
            self._results_text = f"Search error: {exc}"
        self.resultsUpdated.emit()


def main() -> int:
    backend = SearchDesktopBackend()
    return launch_qml_app(
        app_id="bharat-search",
        app_name="Bharat Search",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"searchBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
