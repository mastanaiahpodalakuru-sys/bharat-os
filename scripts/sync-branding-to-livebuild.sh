#!/usr/bin/env bash
set -euo pipefail

# Sync BHARAT OS branding, desktop themes, icons, and Calamares branding
# from source directories into build/live-build/config/includes.chroot/
# so Git never stores duplicate binary assets.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
CHROOT_INC="${REPO_ROOT}/build/live-build/config/includes.chroot"

echo "[sync-branding] Staging BHARAT OS branding assets into live-build chroot overlay..."

# 1. Logos & Pixmaps + User Face Avatar + Fcitx5 13-language profile
mkdir -p "${CHROOT_INC}/usr/share/pixmaps" "${CHROOT_INC}/etc/skel/.config/fcitx5"
cp -f "${REPO_ROOT}/branding/logo/bharat-os-mark.svg" "${CHROOT_INC}/usr/share/pixmaps/bharat-os-mark.svg"
cp -f "${REPO_ROOT}/branding/logo/png/bharat-os-mark-256.png" "${CHROOT_INC}/usr/share/pixmaps/bharat-os-mark.png"
cp -f "${REPO_ROOT}/branding/logo/png/bharat-os-mark-128.png" "${CHROOT_INC}/etc/skel/.face.icon"
cp -f "${REPO_ROOT}/branding/logo/png/bharat-os-mark-128.png" "${CHROOT_INC}/etc/skel/.face"
cp -f "${REPO_ROOT}/branding/localization/fcitx5-profile" "${CHROOT_INC}/etc/skel/.config/fcitx5/profile"

# 2. Wallpapers
mkdir -p "${CHROOT_INC}/usr/share/wallpapers"
rm -rf "${CHROOT_INC}/usr/share/wallpapers/BharatMidnight" "${CHROOT_INC}/usr/share/wallpapers/BharatDaylight"
cp -r "${REPO_ROOT}/branding/wallpapers/BharatMidnight" "${CHROOT_INC}/usr/share/wallpapers/"
cp -r "${REPO_ROOT}/branding/wallpapers/BharatDaylight" "${CHROOT_INC}/usr/share/wallpapers/"

# 3. Icons
mkdir -p "${CHROOT_INC}/usr/share/icons"
rm -rf "${CHROOT_INC}/usr/share/icons/bharat-icons"
cp -r "${REPO_ROOT}/branding/icons/bharat-icons" "${CHROOT_INC}/usr/share/icons/"

# 4. Plymouth Boot Splash
mkdir -p "${CHROOT_INC}/usr/share/plymouth/themes"
rm -rf "${CHROOT_INC}/usr/share/plymouth/themes/bharat-splash"
cp -r "${REPO_ROOT}/branding/plymouth/bharat-splash" "${CHROOT_INC}/usr/share/plymouth/themes/"

# 5. SDDM Login Theme
mkdir -p "${CHROOT_INC}/usr/share/sddm/themes"
rm -rf "${CHROOT_INC}/usr/share/sddm/themes/bharat-sddm"
cp -r "${REPO_ROOT}/branding/sddm/bharat-sddm" "${CHROOT_INC}/usr/share/sddm/themes/"

# 6. KDE Color Schemes & Plasma Look-and-Feel
mkdir -p "${CHROOT_INC}/usr/share/color-schemes"
cp -f "${REPO_ROOT}/desktop/color-schemes/BharatMidnight.colors" "${CHROOT_INC}/usr/share/color-schemes/"
cp -f "${REPO_ROOT}/desktop/color-schemes/BharatDaylight.colors" "${CHROOT_INC}/usr/share/color-schemes/"

mkdir -p "${CHROOT_INC}/usr/share/plasma/look-and-feel"
rm -rf "${CHROOT_INC}/usr/share/plasma/look-and-feel/org.bharatos.desktop"
cp -r "${REPO_ROOT}/desktop/look-and-feel/org.bharatos.desktop" "${CHROOT_INC}/usr/share/plasma/look-and-feel/"

# 7. Calamares Installer Config, Branding & Indian Leaders Slideshow + Desktop Launcher
mkdir -p "${CHROOT_INC}/etc/calamares/branding" "${CHROOT_INC}/etc/calamares/modules" "${CHROOT_INC}/usr/share/applications" "${CHROOT_INC}/etc/skel/Desktop"
rm -rf "${CHROOT_INC}/etc/calamares/branding/bharatos"
cp -r "${REPO_ROOT}/installer/calamares/branding/bharatos" "${CHROOT_INC}/etc/calamares/branding/"
cp -f "${REPO_ROOT}/installer/calamares/config/settings.conf" "${CHROOT_INC}/etc/calamares/settings.conf"
cp -f "${REPO_ROOT}/installer/calamares/config/modules/"*.conf "${CHROOT_INC}/etc/calamares/modules/"
cp -f "${REPO_ROOT}/installer/calamares/install-bharatos.desktop" "${CHROOT_INC}/usr/share/applications/"
cp -f "${REPO_ROOT}/installer/calamares/install-bharatos.desktop" "${CHROOT_INC}/etc/skel/Desktop/"
chmod 755 "${CHROOT_INC}/etc/skel/Desktop/install-bharatos.desktop"

# 8. Windows-style Desktop icons: Bharat PC ("This PC") & Wastebin (Trash)
cp -f "${REPO_ROOT}/desktop/bharat-pc.desktop" "${CHROOT_INC}/usr/share/applications/"
cp -f "${REPO_ROOT}/desktop/trash.desktop" "${CHROOT_INC}/usr/share/applications/"
cp -f "${REPO_ROOT}/desktop/bharat-pc.desktop" "${CHROOT_INC}/etc/skel/Desktop/"
cp -f "${REPO_ROOT}/desktop/trash.desktop" "${CHROOT_INC}/etc/skel/Desktop/"
chmod 755 "${CHROOT_INC}/etc/skel/Desktop/bharat-pc.desktop" "${CHROOT_INC}/etc/skel/Desktop/trash.desktop"

echo "[sync-branding] Done staging BHARAT OS assets."
