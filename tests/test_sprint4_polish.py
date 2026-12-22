"""Regression tests for Sprint 4 SDDM responsive layout and bootloader branding."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_sddm_responsive_layout_prevents_low_res_overlap() -> None:
    qml = (REPO_ROOT / "branding" / "sddm" / "bharat-sddm" / "Main.qml").read_text(encoding="utf-8")
    assert "readonly property bool isCompact: root.width < 800 || root.height < 600" in qml
    assert "readonly property bool isMedium:" in qml
    assert "id: topBar" in qml
    assert "id: bottomBar" in qml
    assert "id: centerArea" in qml
    assert "anchors.top: topBar.bottom" in qml
    assert "anchors.bottom: bottomBar.top" in qml
    assert "import SddmComponents 2.0" not in qml


def test_bootloader_splash_and_menu_branding_present() -> None:
    for rel in (
        "branding/bootloader/splash.png",
        "build/live-build/config/bootloaders/grub-pc/splash.png",
        "build/live-build/config/bootloaders/isolinux/splash.png",
        "build/live-build/config/bootloaders/syslinux_common/splash.png",
    ):
        p = REPO_ROOT / rel
        assert p.is_file() and p.stat().st_size > 1000, f"Missing or tiny splash asset: {rel}"

    theme_txt = (REPO_ROOT / "build/live-build/config/bootloaders/grub-pc/live-theme/theme.txt").read_text(encoding="utf-8")
    assert "desktop-image: \"../splash.png\"" in theme_txt
    assert "Debian" not in theme_txt

    menu_cfg = (REPO_ROOT / "build/live-build/config/bootloaders/syslinux_common/menu.cfg").read_text(encoding="utf-8")
    assert "BHARAT OS 1.0 Boot Menu" in menu_cfg
    assert "Debian" not in menu_cfg

    live_cfg = (REPO_ROOT / "build/live-build/config/bootloaders/syslinux_common/live.cfg.in").read_text(encoding="utf-8")
    assert "BHARAT OS 1.0 Live" in live_cfg
    assert "@APPEND_LIVE@" in live_cfg
    assert "@APPEND_LIVE_FAILSAFE@" in live_cfg

    std_cfg = (REPO_ROOT / "build/live-build/config/bootloaders/syslinux_common/stdmenu.cfg").read_text(encoding="utf-8")
    assert "Press ENTER to boot BHARAT OS" in std_cfg
