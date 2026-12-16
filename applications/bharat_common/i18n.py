"""Multilingual translation loader for BHARAT OS (13 Indian languages)."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path


STRINGS_FILE = Path(__file__).parent / "translations" / "strings.json"


@lru_cache(maxsize=1)
def load_catalog() -> dict[str, dict[str, str]]:
    return json.loads(STRINGS_FILE.read_text(encoding="utf-8"))


def active_lang_code() -> str:
    env_lang = os.environ.get("LANG", "en_IN.UTF-8")
    short = env_lang.split("_")[0].split(".")[0].lower()
    catalog = load_catalog()
    return short if short in catalog else "en"


def tr(key: str, lang: str | None = None) -> str:
    catalog = load_catalog()
    code = (lang or active_lang_code()).split("_")[0].split(".")[0].lower()
    if code in catalog and key in catalog[code]:
        return catalog[code][key]
    return catalog.get("en", {}).get(key, key)
