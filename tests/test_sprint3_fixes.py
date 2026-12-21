"""Regression tests for Sprint 3 boot, installer, mirror, branding, and test fixes."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_calamares_luks_fstab_and_shellprocess() -> None:
    fstab_conf = (REPO_ROOT / "installer" / "calamares" / "config" / "modules" / "fstab.conf").read_text(encoding="utf-8")
    assert "crypttabOptions: luks,discard" in fstab_conf
    assert "keyscript=/bin/cat" not in fstab_conf

    shell_conf = (REPO_ROOT / "installer" / "calamares" / "config" / "modules" / "shellprocess-luks.conf").read_text(encoding="utf-8")
    assert 'KEYFILE_PATTERN="/crypto_keyfile.bin"' in shell_conf
    assert "UMASK=0077" in shell_conf
    assert "keyscript=\\/bin\\/cat" in shell_conf

    settings = (REPO_ROOT / "installer" / "calamares" / "config" / "settings.conf").read_text(encoding="utf-8")
    assert "bharat_luks_keyfile" in settings
    assert settings.index("shellprocess@bharat_luks_keyfile") < settings.index("  - initramfs\n")


def test_apparmor_profile_uses_lf_line_endings_and_strict_hook() -> None:
    raw = (REPO_ROOT / "security" / "apparmor" / "usr.bin.bharat-search-api").read_bytes()
    assert b"\r" not in raw, "AppArmor profile must use LF line endings (CRLF breaks apparmor_parser)"

    sec_hook = (REPO_ROOT / "build" / "live-build" / "config" / "hooks" / "live" / "0200-bharatos-security.hook.chroot").read_text(encoding="utf-8")
    assert "apparmor_parser -Q --skip-cache /etc/apparmor.d/usr.bin.bharat-search-api" in sec_hook
    assert "|| true" not in sec_hook.split("apparmor_parser")[1].splitlines()[0]


def test_apt_mirror_config_and_sanitization_hook() -> None:
    auto_cfg = (REPO_ROOT / "build" / "live-build" / "auto" / "config").read_text(encoding="utf-8")
    assert "--parent-mirror-binary" in auto_cfg
    assert "--parent-mirror-binary-security" in auto_cfg

    apt_hook = (REPO_ROOT / "build" / "live-build" / "config" / "hooks" / "live" / "0300-bharatos-apt-mirrors.hook.chroot").read_text(encoding="utf-8")
    assert "127\\.0\\.0\\.1:3142" in apt_hook
    assert "https://deb.debian.org/debian" in apt_hook
    assert "exit 1" in apt_hook


def test_plymouth_defaults_and_sddm_qt6_theme() -> None:
    id_hook = (REPO_ROOT / "build" / "live-build" / "config" / "hooks" / "live" / "0100-bharatos-identity.hook.chroot").read_text(encoding="utf-8")
    assert "/usr/share/plymouth/plymouthd.defaults" in id_hook
    assert "Theme=bharat-splash" in id_hook
    assert "update-alternatives --set default.plymouth" in id_hook

    main_qml = (REPO_ROOT / "branding" / "sddm" / "bharat-sddm" / "Main.qml").read_text(encoding="utf-8")
    assert "import SddmComponents 2.0" not in main_qml

    meta = (REPO_ROOT / "branding" / "sddm" / "bharat-sddm" / "metadata.desktop").read_text(encoding="utf-8")
    assert "Theme-Id=bharat-sddm" in meta
    assert "Theme-API=2.0" in meta
    assert "QtVersion=6" in meta

    sddm_conf = (REPO_ROOT / "build" / "live-build" / "config" / "includes.chroot" / "etc" / "sddm.conf.d" / "10-bharatos.conf").read_text(encoding="utf-8")
    assert "[General]\nInputMethod=" in sddm_conf


def test_fcitx5_wayland_im_config_suppression() -> None:
    id_hook = (REPO_ROOT / "build" / "live-build" / "config" / "hooks" / "live" / "0100-bharatos-identity.hook.chroot").read_text(encoding="utf-8")
    assert "IM_CONFIG_DEFAULT_MODE=none" in id_hook
    assert "ShowInputMethodInformation=False" in id_hook


def test_indian_language_target_detector_checks_os_release() -> None:
    spec = importlib.util.spec_from_file_location(
        "test_indian_languages_mod",
        REPO_ROOT / "tests" / "test_indian_languages.py",
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert hasattr(mod, "_is_bharat_os_target")
    assert callable(mod._is_bharat_os_target)
