"""Bharat Language Center — 13 Indian languages, fonts, Fcitx5 IME, translations, and locale manager."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from bharat_common import run_cmd
from bharat_common.i18n import load_catalog
from bharat_common.qt_app import launch_qml_app


SUPPORTED_LANGUAGES = [
    {"name": "Telugu", "native": "తెలుగు", "locale": "te_IN.UTF-8", "lang": "te", "ime": "m17n_te_inscript"},
    {"name": "Hindi", "native": "हिन्दी", "locale": "hi_IN.UTF-8", "lang": "hi", "ime": "m17n_hi_inscript"},
    {"name": "Tamil", "native": "தமிழ்", "locale": "ta_IN.UTF-8", "lang": "ta", "ime": "m17n_ta_inscript"},
    {"name": "Kannada", "native": "ಕನ್ನಡ", "locale": "kn_IN.UTF-8", "lang": "kn", "ime": "m17n_kn_inscript"},
    {"name": "Malayalam", "native": "മലയാളം", "locale": "ml_IN.UTF-8", "lang": "ml", "ime": "m17n_ml_inscript"},
    {"name": "Bengali", "native": "বাংলা", "locale": "bn_IN.UTF-8", "lang": "bn", "ime": "m17n_bn_inscript"},
    {"name": "Marathi", "native": "मराठी", "locale": "mr_IN.UTF-8", "lang": "mr", "ime": "m17n_mr_inscript"},
    {"name": "Gujarati", "native": "ગુજરાતી", "locale": "gu_IN.UTF-8", "lang": "gu", "ime": "m17n_gu_inscript"},
    {"name": "Punjabi", "native": "ਪੰਜਾਬੀ", "locale": "pa_IN.UTF-8", "lang": "pa", "ime": "m17n_pa_inscript"},
    {"name": "Odia", "native": "ଓଡ଼ିଆ", "locale": "or_IN.UTF-8", "lang": "or", "ime": "m17n_or_inscript"},
    {"name": "Assamese", "native": "অসমীয়া", "locale": "as_IN.UTF-8", "lang": "as", "ime": "m17n_as_inscript"},
    {"name": "Urdu", "native": "اردو", "locale": "ur_IN.UTF-8", "lang": "ur", "ime": "m17n_ur_phonetic"},
    {"name": "English (India)", "native": "English", "locale": "en_IN.UTF-8", "lang": "en", "ime": "keyboard-us"},
]


class LanguageBackend(QObject):
    updated = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._catalog = load_catalog()
        self._current_locale = self._read_locale()
        self._font_report = ""
        self._preview_text = self._format_preview("en")
        self.checkFonts()

    def _format_preview(self, lang: str) -> str:
        entry = self._catalog.get(lang, self._catalog["en"])
        return (
            f"{entry['lang_center_title']} ({entry['native']})\n"
            f"{entry['welcome_title']}\n"
            f"{entry['tagline']}\n"
            f"Sample: {entry['sample']}"
        )

    @pyqtProperty("QVariantList", constant=True)
    def languages(self) -> list[dict]:
        return SUPPORTED_LANGUAGES

    @pyqtProperty(str, notify=updated)
    def currentLocale(self) -> str:
        return self._current_locale

    @pyqtProperty(str, notify=updated)
    def fontReport(self) -> str:
        return self._font_report

    @pyqtProperty(str, notify=updated)
    def previewText(self) -> str:
        return self._preview_text

    def _read_locale(self) -> str:
        res = run_cmd(["localectl", "status"])
        return res.stdout if res.ok and res.stdout else "en_IN.UTF-8 (localectl unavailable)"

    @pyqtSlot()
    def checkFonts(self) -> None:
        loc_res = run_cmd(["locale", "-a"])
        installed_locales = set(loc_res.stdout.lower().splitlines()) if loc_res.ok else set()
        lines = []
        for entry in SUPPORTED_LANGUAGES:
            fc = run_cmd(["fc-list", f":lang={entry['lang']}", "family"])
            loc_key = entry["locale"].lower().replace("-", "")
            loc_ok = "locale:OK" if any(loc_key in x.replace("-", "") for x in installed_locales) else "locale:pending"
            if fc.ok and fc.stdout:
                families = sorted({line.split(",")[0].strip() for line in fc.stdout.splitlines() if line.strip()})
                lines.append(f"[OK] {entry['name']} ({entry['native']}) [{loc_ok}]: {', '.join(families[:3])}")
            else:
                lines.append(f"[MISSING FONT] {entry['name']} ({entry['native']}) [{loc_ok}]")
        self._font_report = "\n".join(lines)
        self.updated.emit()

    @pyqtSlot(str)
    def previewLanguage(self, lang_code: str) -> None:
        self._preview_text = self._format_preview(lang_code)
        self.updated.emit()

    @pyqtSlot(str, str, result=str)
    def setUserLanguage(self, locale_code: str, ime_name: str) -> str:
        lang_short = locale_code.split("_")[0]
        plasma_locale = Path.home() / ".config" / "plasma-localerc"
        plasma_locale.parent.mkdir(parents=True, exist_ok=True)
        plasma_locale.write_text(
            "[Formats]\n"
            f"LANG={locale_code}\n\n"
            "[Translations]\n"
            f"LANGUAGE={locale_code.split('.')[0]}:en_IN\n",
            encoding="utf-8",
        )
        run_cmd(["fcitx5-remote", "-s", ime_name])
        self._preview_text = self._format_preview(lang_short)
        self._current_locale = f"Active locale set to {locale_code}, IME switched to {ime_name}"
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
