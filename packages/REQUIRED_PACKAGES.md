# BHARAT OS — Required Packages Inventory

> **Verification Policy:** All package names below target **Debian 13 (`trixie`)** and **MUST be verified** with `apt-cache policy <package>` inside the Debian 13 build VM in Phase 1 Step 4 / Phase 2 before installation or inclusion in `live-build`.

---

## 1. Debian 13 Build VM Host Packages

| Package | Role | Verification Status |
| :--- | :--- | :--- |
| `live-build` | Debian Live ISO construction framework | Verified `1:20250505+deb13u1` (`trixie/main`) |
| `debootstrap` | Base Debian rootfs bootstrapper | Verified `1.0.141` (`trixie/main`) |
| `squashfs-tools` | Compressed live filesystem (`filesystem.squashfs`) | Verified `1:4.6.1-1` (`trixie/main`) |
| `xorriso` | Hybrid ISO 9660 + El Torito BIOS/UEFI image creation | Pending Debian 13 check |
| `isolinux` | BIOS live bootloader support | Pending Debian 13 check |
| `syslinux-common` | Syslinux/ISOLINUX boot modules | Pending Debian 13 check |
| `grub-pc-bin` | GRUB BIOS boot modules | Pending Debian 13 check |
| `grub-efi-amd64-bin` | GRUB UEFI 64-bit boot modules | Verified `2.12-9+deb13u4` (Installed) |
| `mtools` | FAT image manipulation for EFI system partition | Pending Debian 13 check |
| `dosfstools` | `mkfs.vfat` for EFI boot image | Pending Debian 13 check |
| `apt-cacher-ng` | Local `.deb` proxy cache for incremental builds | Pending Debian 13 check |
| `git` | Source control inside VM | Pending Debian 13 check |

---

## 2. Target BHARAT OS Base Packages (Phase 2–3)

| Package | Role | Verification Status |
| :--- | :--- | :--- |
| `linux-image-amd64` | Debian 13 64-bit Linux kernel | Pending Debian 13 check |
| `live-boot` | Live initramfs boot scripts | Pending Debian 13 check |
| `live-config` | Live session configuration | Pending Debian 13 check |
| `live-config-systemd` | systemd integration for live boot | Pending Debian 13 check |
| `systemd-sysv` | Core init & service manager | Pending Debian 13 check |
| `network-manager` | NetworkManager daemon & CLI | Pending Debian 13 check |
| `sudo` | Privilege elevation for standard users | Pending Debian 13 check |
| `locales` | UTF-8 & Indian locale generation | Pending Debian 13 check |
| `plymouth` | Graphical boot splash framework | Pending Debian 13 check |
| `plymouth-themes` | Base Plymouth theme plugins | Pending Debian 13 check |
| `firmware-linux-free` | Open-source hardware firmware | Pending Debian 13 check |

---

## 3. Target KDE Plasma Desktop Packages (Phase 3 & Phase 5)

| Package | Role | Verification Status |
| :--- | :--- | :--- |
| `plasma-desktop` | Core KDE Plasma desktop shell | Verified `4:6.3.6-1` (`trixie/main`) |
| `plasma-workspace` | Plasma session, KRunner, lock screen | Pending Debian 13 check |
| `kwin-wayland` / `kwin-x11` | Window manager & compositor (verify Trixie defaults) | Pending Debian 13 check |
| `sddm` | Display / login manager | Verified `0.21.0+git20250502.4fe234b-2` (`trixie/main`) |
| `plasma-nm` | NetworkManager Plasma applet | Pending Debian 13 check |
| `plasma-pa` | PipeWire/PulseAudio volume applet | Pending Debian 13 check |
| `pipewire-audio` | Modern Linux audio stack | Pending Debian 13 check |
| `dolphin` | Native KDE file manager | Pending Debian 13 check |
| `konsole` | Terminal emulator | Pending Debian 13 check |
| `kscreen` | Display & multi-monitor configuration | Pending Debian 13 check |
| `systemsettings` | KDE System Settings base | Pending Debian 13 check |
| `xdg-desktop-portal-kde` | Desktop portal for apps | Pending Debian 13 check |

---

## 4. Development Stack for Core Applications (Phase 6)

| Package | Role | Verification Status |
| :--- | :--- | :--- |
| `g++` / `cmake` / `ninja-build` | C++20 native build toolchain | Pending Debian 13 check |
| `qt6-base-dev` | Qt 6 Core/Widgets/Network/DBus headers | Pending Debian 13 check |
| `qt6-declarative-dev` | Qt 6 QML / QtQuick development | Pending Debian 13 check |
| `qml6-module-qtquick-controls` | QtQuick Controls 2 runtime | Verified `6.8.2+dfsg-7` (`trixie/main`) |
| `python3` / `python3-pyqt6` (or `pyside6`) | Python native Qt 6 bindings | `python3-pyqt6` verified `6.9.0-2` (`trixie/main`) |
| `debhelper` / `dpkg-dev` | Building `.deb` packages for Bharat apps | Pending Debian 13 check |

---

## 5. Security, Installer & Indian Language Packages (Phases 7–9)

* **Installer:** `calamares` (verified `3.3.14-1` in `trixie/main`), `calamares-settings-debian` (customized under `installer/`), `cryptsetup` (LUKS2)
* **Security:** `apparmor`, `apparmor-utils`, `ufw`, `auditd`, `shim-signed`, `grub-efi-amd64-signed`, `unattended-upgrades`
* **Localization (13 Languages):** `fcitx5` (or `ibus`), `fcitx5-m17n`, `m17n-db`, `fonts-noto-core`, `fonts-noto-ui-core`, `fonts-lohit-*` / Indic font packages (exact Debian 13 package names to be verified in Phase 2/7).
