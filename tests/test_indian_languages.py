"""Automated verification tests for BHARAT OS 13 Indian languages."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "applications"))

from bharat_common.i18n import load_catalog, tr  # noqa: E402


EXPECTED_LANGS = ["te", "hi", "ta", "kn", "ml", "bn", "mr", "gu", "pa", "or", "as", "ur", "en"]


def test_all_13_languages_have_translations() -> None:
    catalog = load_catalog()
    for code in EXPECTED_LANGS:
        assert code in catalog, f"Missing translation catalog for {code}"
        for field in ("name", "native", "welcome_title", "tagline", "lang_center_title", "sample"):
            val = catalog[code].get(field, "").strip()
            assert val, f"Empty {field} for {code}"
        assert tr("welcome_title", code) == catalog[code]["welcome_title"]


def test_fcitx5_profile_contains_all_13_layouts() -> None:
    profile = (REPO_ROOT / "branding" / "localization" / "fcitx5-profile").read_text(encoding="utf-8")
    for expected in (
        "keyboard-us",
        "m17n_te_inscript",
        "m17n_hi_inscript",
        "m17n_ta_inscript",
        "m17n_kn_inscript",
        "m17n_ml_inscript",
        "m17n_bn_inscript",
        "m17n_mr_inscript",
        "m17n_gu_inscript",
        "m17n_pa_inscript",
        "m17n_or_inscript",
        "m17n_as_inscript",
        "m17n_ur_phonetic",
    ):
        assert expected in profile, f"Missing Fcitx5 layout {expected}"


def _is_bharat_os_target() -> bool:
    """Detect whether tests are running inside a BHARAT OS live or installed system."""
    if Path("/etc/bharat-os-release").is_file():
        return True
    for candidate in (Path("/etc/os-release"), Path("/usr/lib/os-release")):
        try:
            text = candidate.read_text(encoding="utf-8").lower()
        except OSError:
            continue
        if 'id=bharatos' in text or 'id="bharatos"' in text:
            return True
    return False


@pytest.mark.skipif(
    not _is_bharat_os_target() and os.environ.get("BHARAT_CHECK_LIVE_FONTS") != "1",
    reason="Full system font/locale check runs inside BHARAT OS target or when BHARAT_CHECK_LIVE_FONTS=1",
)
def test_target_fonts_and_locales_present() -> None:
    assert shutil.which("fc-list"), "fontconfig fc-list missing"
    assert shutil.which("fcitx5"), "fcitx5 missing"

    locales_out = subprocess.check_output(["locale", "-a"], text=True).lower().replace("-", "")
    for code in EXPECTED_LANGS:
        fc = subprocess.check_output(["fc-list", f":lang={code}", "family"], text=True).strip()
        assert fc, f"No font found via fc-list for lang={code}"
        assert f"{code}_in.utf8" in locales_out, f"Locale {code}_IN.UTF-8 missing from locale -a"
