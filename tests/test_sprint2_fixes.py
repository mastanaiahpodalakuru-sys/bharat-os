"""Sprint 2 regression tests for QML palette, live-build mirror hygiene, Plymouth, and Calamares LUKS2."""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "applications"))

from bharat_common.qt_app import build_qml_palette  # noqa: E402


def test_qml_palette_covers_all_tokens_used_in_ui_qml() -> None:
    pal = build_qml_palette()
    referenced: set[str] = set()
    for qml_path in (REPO_ROOT / "applications").rglob("*.qml"):
        text = qml_path.read_text(encoding="utf-8")
        referenced.update(re.findall(r"BharatPalette\.([A-Za-z0-9_]+)", text))
    assert referenced, "Expected BharatPalette references in QML UIs"
    missing = sorted(tok for tok in referenced if tok not in pal)
    assert not missing, f"QML BharatPalette references missing keys: {missing}"


def test_live_build_binary_mirrors_do_not_default_to_localhost_cache() -> None:
    cfg = (REPO_ROOT / "build" / "live-build" / "auto" / "config").read_text(encoding="utf-8")
    assert '--mirror-binary "$BINARY_MIRROR_URL"' in cfg
    assert '--mirror-binary-security "$BINARY_SECURITY_MIRROR_URL"' in cfg
    assert 'BINARY_MIRROR_URL="${BHARAT_BINARY_MIRROR:-https://deb.debian.org/debian}"' in cfg
    assert 'BINARY_SECURITY_MIRROR_URL="${BHARAT_BINARY_SECURITY_MIRROR:-https://security.debian.org/debian-security}"' in cfg


def test_calamares_and_grub_enable_luks2_cryptodisk() -> None:
    settings = (REPO_ROOT / "installer" / "calamares" / "config" / "settings.conf").read_text(encoding="utf-8")
    assert settings.index("- grubcfg") < settings.index("- bootloader")
    grub_cfg = (
        REPO_ROOT
        / "build"
        / "live-build"
        / "config"
        / "includes.chroot"
        / "etc"
        / "default"
        / "grub.d"
        / "10-bharatos.cfg"
    ).read_text(encoding="utf-8")
    assert "GRUB_ENABLE_CRYPTODISK=y" in grub_cfg


def test_identity_hook_sets_plymouth_conf_and_removes_debian_installer_icon() -> None:
    hook = (
        REPO_ROOT
        / "build"
        / "live-build"
        / "config"
        / "hooks"
        / "live"
        / "0100-bharatos-identity.hook.chroot"
    ).read_text(encoding="utf-8")
    assert "Theme=bharat-splash" in hook
    assert "/etc/plymouth/plymouthd.conf" in hook
    assert "calamares-desktop-icon.desktop" in hook
