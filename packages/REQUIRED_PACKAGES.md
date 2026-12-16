# BHARAT OS — Required Packages Inventory

> **Verification Policy:** All package names below target **Debian 13 (`trixie`)** and **MUST be verified** with `apt-cache policy <package>` inside the Debian 13 build VM in Phase 1 Step 4 / Phase 2 before installation or inclusion in `live-build`.

---

## 1. Debian 13 Build VM Host Packages

| Package | Role | Verification Status |
| :--- | :--- | :--- |
| `live-build` | Debian Live ISO construction framework | Verified `1:20250505+deb13u1` (`trixie/main`) |
| `debootstrap` | Base Debian rootfs bootstrapper | Verified `1.0.141` (`trixie/main`) |
| `squashfs-tools` | Compressed live filesystem (`filesystem.squashfs`) | Verified `1:4.6.1-1` (`trixie/main`) |
| `xorriso` | Hybrid ISO 9660 + El Torito BIOS/UEFI image creation | Verified `1.5.6-1.2+b1` (`trixie/main`) |
| `isolinux` | BIOS live bootloader support | Verified `3:6.04~git20190206.bf6db5b4+dfsg1-3.1` (`trixie/main`) |
| `syslinux-common` | Syslinux/ISOLINUX boot modules | Verified `3:6.04~git20190206.bf6db5b4+dfsg1-3.1` (`trixie/main`) |
| `grub-pc-bin` | GRUB BIOS boot modules | Verified `2.12-9+deb13u4` (`trixie/main`) |
| `grub-efi-amd64-bin` | GRUB UEFI 64-bit boot modules | Verified `2.12-9+deb13u4` (Installed) |
| `mtools` | FAT image manipulation for EFI system partition | Verified `4.0.48-1` (`trixie/main`) |
| `dosfstools` | `mkfs.vfat` for EFI boot image | Verified `4.2-1.2` (`trixie/main`) |
| `apt-cacher-ng` | Local `.deb` proxy cache for incremental builds | Verified `3.7.5-1` (`trixie/main`) |
| `git` | Source control inside VM | Verified `1:2.47.3-0+deb13u1` (`trixie/main`) |

---

## 2. Target BHARAT OS Base Packages (Phase 2–3)

| Package | Role | Verification Status |
| :--- | :--- | :--- |
| `linux-image-amd64` | Debian 13 64-bit Linux kernel | Verified `6.12.121-1` (`trixie/main`) |
| `live-boot` | Live initramfs boot scripts | Verified `1:20250815~deb13u1` (`trixie/main`) |
| `live-config` | Live session configuration | Verified `11.0.5` (`trixie/main`) |
| `live-config-systemd` | systemd integration for live boot | Verified `11.0.5` (`trixie/main`) |
| `systemd-sysv` | Core init & service manager | Verified `257.13-1~deb13u1` (`trixie/main`) |
| `network-manager` | NetworkManager daemon & CLI | Verified `1.52.1-1` (`trixie/main`) |
| `sudo` | Privilege elevation for standard users | Base Debian 13 (Installed) |
| `locales` | UTF-8 & Indian locale generation | Verified `2.41-12+deb13u6` (`trixie/main`) |
| `plymouth` | Graphical boot splash framework | Verified `24.004.60-5` (`trixie/main`) |
| `plymouth-themes` | Base Plymouth theme plugins | Verified `24.004.60-5` (`trixie/main`) |
| `firmware-linux-free` | Open-source hardware firmware | Verified `20241210-2` (`trixie/main`) |

---

## 3. Target KDE Plasma Desktop Packages (Phase 3 & Phase 5)

| Package | Role | Verification Status |
| :--- | :--- | :--- |
| `plasma-desktop` | Core KDE Plasma desktop shell | Verified `4:6.3.6-1` (`trixie/main`) |
| `plasma-workspace` | Plasma session, KRunner, lock screen | Verified `4:6.3.6-2` (`trixie/main`) |
| `kwin-wayland` / `kwin-x11` | Window manager & compositor | Verified `4:6.3.6-1+deb13u1` (`trixie/main`) |
| `sddm` | Display / login manager | Verified `0.21.0+git20250502.4fe234b-2` (`trixie/main`) |
| `plasma-nm` | NetworkManager Plasma applet | Verified `4:6.3.4-2` (`trixie/main`) |
| `plasma-pa` | PipeWire/PulseAudio volume applet | Verified `4:6.3.4-1` (`trixie/main`) |
| `pipewire-audio` | Modern Linux audio stack | Verified `1.4.2-1` (`trixie/main`) |
| `dolphin` | Native KDE file manager | Verified `4:25.04.3-1+deb13u1` (`trixie/main`) |
| `konsole` | Terminal emulator | Verified `4:25.04.2-1` (`trixie/main`) |
| `kscreen` | Display & multi-monitor configuration | Verified `4:6.3.6-1` (`trixie/main`) |
| `systemsettings` | KDE System Settings base | Verified `4:6.3.4-2` (`trixie/main`) |
| `xdg-desktop-portal-kde` | Desktop portal for apps | Verified `6.3.5-1` (`trixie/main`) |

---

## 4. Development Stack for Core Applications (Phase 6)

| Package | Role | Verification Status |
| :--- | :--- | :--- |
| `g++` / `cmake` / `ninja-build` | C++20 native build toolchain | Pending Debian 13 check |
| `qt6-base-dev` | Qt 6 Core/Widgets/Network/DBus headers | Pending Debian 13 check |
| `qt6-declarative-dev` | Qt 6 QML / QtQuick development | Pending Debian 13 check |
| `qml6-module-qtquick-controls` | QtQuick Controls 2 runtime | Verified `6.8.2+dfsg-7` (`trixie/main`) |
| `python3` / `python3-pyqt6` (or `pyside6`) | Python native Qt 6 bindings | `python3-pyqt6` (`6.9.0-2`), `.qtqml`, `.qtquick` verified (`trixie/main`) |
| `debhelper` / `dpkg-dev` | Building `.deb` packages for Bharat apps | Pending Debian 13 check |

---

## 5. Security, Installer & Indian Language Packages (Phases 7–9)

* **Installer:** `calamares` (verified `3.3.14-1` in `trixie/main`), `calamares-settings-debian` (customized under `installer/`), `cryptsetup` (LUKS2)
* **Security:** `apparmor`, `apparmor-utils`, `ufw`, `auditd`, `shim-signed`, `grub-efi-amd64-signed`, `unattended-upgrades`
* **Localization (13 Languages):** `fcitx5` (or `ibus`), `fcitx5-m17n`, `m17n-db`, `fonts-noto-core`, `fonts-noto-ui-core`, `fonts-lohit-*` / Indic font packages (exact Debian 13 package names to be verified in Phase 2/7).
