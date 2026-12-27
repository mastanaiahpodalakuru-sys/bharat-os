"""Per-account user identity profile for BHARAT OS (never hardcoded).

Reads each OS user account's real name and language from:
  1. ~/.config/bharatos/profile.json (created with 0600 permissions per account)
  2. /etc/passwd GECOS field (populated by Calamares installer `fullName`)
  3. Fallback to login username (title-cased)

Supports multiple OS accounts simultaneously with complete per-user isolation.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from . import xdg_config_dir

PROFILE_FILENAME = "profile.json"

GREETINGS = {
    "en": "Hi {name}! How can I help you?",
    "te": "నమస్తే {name}! నేను మీకు ఎలా సహాయం చేయగలను?",
    "hi": "नमस्ते {name}! मैं आपकी क्या मदद कर सकता हूँ?",
}

LOCALE_LANG_PREFIXES = ("te", "hi", "ta", "kn", "ml", "bn", "mr", "gu", "pa", "ur", "en")


@dataclass
class UserProfile:
    user_id: int
    username: str
    full_name: str
    preferred_name: str
    preferred_language: str = "en"


def _detect_os_account() -> tuple[int, str, str]:
    """Return (uid, username, gecos_full_name) for the current OS account."""
    uid = os.getuid() if hasattr(os, "getuid") else 0
    username = os.environ.get("USER") or os.environ.get("USERNAME") or "user"
    gecos_name = ""
    try:
        import pwd  # Unix/Linux only

        entry = pwd.getpwuid(uid)
        username = entry.pw_name or username
        raw_gecos = (entry.pw_gecos or "").split(",", 1)[0].strip()
        gecos_name = raw_gecos
    except (ImportError, KeyError, OSError):
        pass
    return uid, username, gecos_name


def _detect_system_lang() -> str:
    for env_key in ("LC_MESSAGES", "LANG", "LANGUAGE"):
        val = (os.environ.get(env_key) or "").strip().lower()
        if not val:
            continue
        code = val.split(".", 1)[0].split("_", 1)[0].split(":", 1)[0]
        if code in LOCALE_LANG_PREFIXES:
            return code
    return "en"


def derive_preferred_name(full_name: str, username: str) -> str:
    cleaned = re.sub(r"\s+", " ", (full_name or "").strip())
    if cleaned:
        first = cleaned.split(" ", 1)[0]
        return first.capitalize() if first.islower() else first
    uname = (username or "").strip()
    return uname.capitalize() if uname else "Friend"


def _profile_path(config_dir: Path | None = None) -> Path:
    base = config_dir if config_dir is not None else xdg_config_dir()
    base.mkdir(parents=True, exist_ok=True)
    return base / PROFILE_FILENAME


def _write_secure_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def load_or_init_profile(
    config_dir: Path | None = None,
    account_override: tuple[int, str, str] | None = None,
) -> UserProfile:
    """Load the active user's profile, creating it securely from OS GECOS if missing."""
    uid, username, gecos = account_override if account_override is not None else _detect_os_account()
    path = _profile_path(config_dir)

    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                saved_uid = raw.get("user_id")
                # Only reuse if it matches this OS account (protects copied/shared dotfiles)
                if saved_uid is None or int(saved_uid) == uid:
                    full = str(raw.get("full_name") or gecos or username.capitalize()).strip()
                    pref = str(raw.get("preferred_name") or derive_preferred_name(full, username)).strip()
                    if pref.islower():
                        pref = pref.capitalize()
                    lang = str(raw.get("preferred_language") or _detect_system_lang()).strip().lower()
                    if lang not in LOCALE_LANG_PREFIXES:
                        lang = "en"
                    return UserProfile(
                        user_id=uid,
                        username=username,
                        full_name=full,
                        preferred_name=pref,
                        preferred_language=lang,
                    )
        except (OSError, ValueError, json.JSONDecodeError):
            pass

    full_name = gecos if gecos else username.capitalize()
    preferred = derive_preferred_name(full_name, username)
    lang = _detect_system_lang()
    profile = UserProfile(
        user_id=uid,
        username=username,
        full_name=full_name,
        preferred_name=preferred,
        preferred_language=lang,
    )
    _write_secure_json(path, asdict(profile))
    return profile


def save_user_profile(
    full_name: str,
    preferred_name: str,
    preferred_language: str,
    config_dir: Path | None = None,
    account_override: tuple[int, str, str] | None = None,
) -> UserProfile:
    """Persist user-edited profile securely (0600) for the active OS account."""
    uid, username, gecos = account_override if account_override is not None else _detect_os_account()
    clean_full = re.sub(r"\s+", " ", (full_name or "").strip()) or gecos or username.capitalize()
    clean_pref = re.sub(r"\s+", " ", (preferred_name or "").strip()) or derive_preferred_name(clean_full, username)
    clean_lang = (preferred_language or "en").strip().lower()
    if clean_lang not in LOCALE_LANG_PREFIXES:
        clean_lang = "en"
    profile = UserProfile(
        user_id=uid,
        username=username,
        full_name=clean_full,
        preferred_name=clean_pref,
        preferred_language=clean_lang,
    )
    _write_secure_json(_profile_path(config_dir), asdict(profile))
    return profile


def format_greeting(profile: UserProfile, lang: str | None = None) -> str:
    """Return personalized wake-word greeting in the selected language."""
    code = (lang or profile.preferred_language or "en").strip().lower()
    template = GREETINGS.get(code, GREETINGS["en"])
    name = profile.preferred_name or derive_preferred_name(profile.full_name, profile.username)
    return template.format(name=name)
