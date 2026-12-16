"""Bharat Language Center — 13 Indian languages, fonts, Fcitx5 IME, and locale manager."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from bharat_common import run_cmd
from bharat_common.qt_app import launch_qml_app


SUPPORTED_LANGUAGES = [
    {"name": "Telugu", "native": "తెలుగు", "locale": "te_IN.UTF-8", "lang": "te", "ime": "m17n:te:inscript"},
    {"name": "Hindi", "native": "हिन्दी", "locale": "hi_IN.UTF-8", "lang": "hi", "ime": "m17n:hi:inscript"},
    {"name": "Tamil", "native": "தமிழ்", "locale": "ta_IN.UTF-8", "lang": "ta", "ime": "m17n:ta:inscript"},
    {"name": "Kannada", "native": "ಕನ್ನಡ", "locale": "kn_IN.UTF-8", "lang": "kn", "ime": "m17n:kn:inscript"},
    {"name": "Malayalam", "native": "മലയാളം", "locale": "ml_IN.UTF-8", "lang": "ml", "ime": "m17n:ml:inscript"},
    {"name": "Bengali", "native": "বাংলা", "locale": "bn_IN.UTF-8", "lang": "bn", "ime": "m17n:bn:inscript"},
    {"name": "Marathi", "native": "मराठी", "locale": "mr_IN.UTF-8", "lang": "mr", "ime": "m17n:mr:inscript"},
    {"name": "Gujarati", "native": "ગુજરાતી", "locale": "gu_IN.UTF-8", "lang": "gu", "ime": "m17n:gu:inscript"},
    {"name": "Punjabi", "native": "ਪੰਜਾਬੀ", "locale": "pa_IN.UTF-8", "lang": "pa", "ime": "m17n:pa:inscript"},
    {"name": "Odia", "native": "ଓଡ଼ିଆ", "locale": "or_IN.UTF-8", "lang": "or", "ime": "m17n:or:inscript"},
    {"name": "Assamese", "native": "অসমীয়া", "locale": "as_IN.UTF-8", "lang": "as", "ime": "m17n:as:inscript"},
    {"name": "Urdu", "native": "اردو", "locale": "ur_IN.UTF-8", "lang": "ur", "ime": "m17n:ur:phonetic"},
    {"name": "English (India)", "native": "English", "locale": "en_IN.UTF-8", "lang": "en", "ime": "keyboard-us"},
]


class LanguageBackend(QObject):
    updated = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._current_locale = self._read_locale()
        self._font_report = ""
        self.checkFonts()

    @pyqtProperty("QVariantList", constant=True)
    def languages(self) -> list[dict]:
        return SUPPORTED_LANGUAGES

    @pyqtProperty(str, notify=updated)
    def currentLocale(self) -> str:
        return self._current_locale

    @pyqtProperty(str, notify=updated)
    def fontReport(self) -> str:
        return self._font_report

    def _read_locale(self) -> str:
        res = run_cmd(["localectl", "status"])
        return res.stdout if res.ok and res.stdout else "en_IN.UTF-8 (localectl unavailable)"

    @pyqtSlot()
    def checkFonts(self) -> None:
        lines = []
        for entry in SUPPORTED_LANGUAGES:
            fc = run_cmd(["fc-list", f":lang={entry['lang']}", "family"])
            if fc.ok and fc.stdout:
                families = sorted({line.split(",")[0].strip() for line in fc.stdout.splitlines() if line.strip()})
                lines.append(f"[OK] {entry['name']} ({entry['native']}): {', '.join(families[:3])}")
            else:
                lines.append(f"[PENDING] {entry['name']} ({entry['native']}): verify Noto/Indic fonts in Phase 7")
        self._font_report = "\n".join(lines)
        self.updated.emit()

    @pyqtSlot(str, result=str)
    def setUserLanguage(self, locale_code: str) -> str:
        plasma_locale = Path.home() / ".config" / "plasma-localerc"
        plasma_locale.parent.mkdir(parents=True, exist_ok=True)
        plasma_locale.write_text(
            "[Formats]\n"
            f"LANG={locale_code}\n\n"
            "[Translations]\n"
            f"LANGUAGE={locale_code.split('.')[0]}:en_IN\n",
            encoding="utf-8",
        )
        self._current_locale = f"User locale set to {locale_code} (re-login to apply across Plasma)"
        self.updated.emit()
        return self._current_locale

    @pyqtSlot()
    def openInputConfig(self) -> None:
        try:
            subprocess.Popen(["fcitx5-configtool"], start_new_session=True)
        except OSError:
            pass


def main() -> int:
    backend = LanguageBackend()
    return launch_qml_app(
        app_id="bharat-languages",
        app_name="Bharat Language Center",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"languageBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
