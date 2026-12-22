# BHARAT OS 1.0 — Sprint 4 Final Report

**Sprint:** Sprint 4 — Final QA, Boot Reliability & Branding Polish  
**Branch:** `sprint4-final-qa` (branched from Sprint 3 baseline `42f775e`)  
**Release Candidate ISO:** `bharat-os-1.0-sprint4-rc1-amd64.iso`  
**Base OS:** Debian 13 (Trixie) · Linux `6.12.122+deb13-amd64` · KDE Plasma 6  
**Vendor:** Ganadhipa M.S Softwares Technologies Pvt Ltd  
**Tagline:** Made in India. Designed for Everyone.  
**Date:** 2026-12-22

---

## 1. Executive Summary

Sprint 4 resolved the remaining Sprint 3 UI, branding, and installer QA items and produced a verified **BHARAT OS 1.0 Release Candidate (`bharat-os-1.0-sprint4-rc1-amd64.iso`)**.

Key achievements:
- **Responsive `bharat-sddm` login theme** verified visually at both **`640×480`** (zero overlap between clock, login card, session selector, and power buttons) and **`1920×1080`**.
- **Custom Midnight Navy GRUB and `isolinux` boot menus** with BHARAT OS logo mark, tricolor stripes, `BHARAT OS 1.0 Boot Menu`, and zero Debian swirl/headers.
- **Uninterrupted fresh Calamares LUKS2 installation** completed end-to-end (`All done.`) on a brand new disposable `30G` disk (`bharat-sprint4-rc1-install-test.qcow2`).
- **Automatic LUKS2 initramfs keyfile unlock** verified on cold boot with **zero manual repair, zero `(initramfs)` drop, and zero manual `cryptsetup` commands**, booting straight into `bharat-sddm`, KDE Plasma desktop, and active `NetworkManager` (`10.0.2.15/24`).
- **All security services active** on the freshly installed encrypted OS: `apparmor` (`135` profiles loaded, `13` enforcing), `ufw` (`active`, deny incoming / allow outgoing), `auditd`, `unattended-upgrades`, `sddm`, and `NetworkManager`.
- **Clean APT sources** (`NO_3142`, HTTPS Debian mirrors only), **all 13 Indian locales & fonts**, **all 10 Bharat applications**, and **no Fcitx5 Wayland warning banner**.

---

## 2. Baseline & Sprint 4 Git Commits

- **Sprint 3 Baseline HEAD:** `42f775e`
- **Sprint 4 Pre-RC1 Backup Directory:** `D:\BharatOS-VM\backups\sprint4-pre-rc1` (contains `bharat-os-1.0-sprint3-amd64.{sha256,sbom.json}`, `build-iso.sh.bak`, `live-build-auto-config.bak`, `Main.qml.bak`)
- **Preserved ISOs (untouched):** `bharat-os-1.0-dev-amd64.iso`, `bharat-os-1.0-sprint2-amd64.iso`, `bharat-os-1.0-sprint2-r2-amd64.iso`, `bharat-os-1.0-sprint3-amd64.iso`
- **Sprint 4 Commits on `sprint4-final-qa`:**
  - `d14e203` — `Sprint 4 (Task 1): Make bharat-sddm responsive for 640x480 through 1920x1080`
  - `9f1a47b` — `Sprint 4 (Task 2): Add BHARAT OS Midnight Navy GRUB and isolinux boot menu branding`
  - `ffc4284` — `Sprint 4: Add regression tests for responsive SDDM and bootloader branding`
  - Final commit on `sprint4-final-qa` records `releases/bharat-os-1.0-sprint4-rc1-amd64.{sha256,sbom.json}` and `SPRINT4_FINAL_REPORT.md`.

---

## 3. Issues Identified & Fixes Implemented

| # | Issue (from Sprint 3) | Fix Implemented | Status |
| :--- | :--- | :--- | :--- |
| **1** | `bharat-sddm` clock and power buttons overlapped login card at `640×480` | Reserved dedicated `topBar` (`48px` compact / `76px` medium / `104px` standard), `bottomBar` (`46px` / `64px`), and strictly bounded `centerArea` in `branding/sddm/bharat-sddm/Main.qml`. Added dark-themed `ComboBox` controls and compact inline date/clock below `800×600`. | **Fixed & Verified** |
| **2** | Live ISO GRUB / `isolinux` boot menus displayed Debian yellow swirl & headers | Generated custom `640×480` Midnight Navy `splash.png` (`14,249` bytes) with BHARAT OS logo mark and tricolor stripes; added custom `grub-pc/live-theme/theme.txt`, `syslinux_common/{menu.cfg,stdmenu.cfg,live.cfg.in}`, and `isolinux/splash.png`. | **Fixed & Verified** |
| **3** | Uninterrupted Calamares LUKS2 install + zero-intervention first boot needed re-confirmation | Executed fresh Calamares install on new disposable disk `bharat-sprint4-rc1-install-test.qcow2` (`All done.`) and cold-booted straight through automatic initramfs keyfile unlock into `bharat-sddm` and KDE Plasma desktop. | **Verified PASS** |
| **4** | Secure Boot signing chain audit & runtime verification | Verified ISO EFI binaries match Debian signed binaries byte-for-byte (`bootx64.efi` = `shimx64.efi.signed`, `grubx64.efi` = `gcdx64.efi.signed`). Host OVMF vars file remains in empty Setup Mode (`MS_CA_IN_VARS=False`) and WHPX lacks SMM support, so enforced runtime verification is honestly marked **UNVERIFIED**. | **Documented (Unverified Runtime)** |
| **5** | Legacy BIOS branding & boot confirmation | Verified `bharat-os-1.0-sprint4-rc1-amd64.iso` in SeaBIOS: custom `BHARAT OS 1.0 Boot Menu` (`isolinux`), Indian Green highlight, kernel boot, and Bharat OS Plymouth splash. | **Verified (through Plymouth)** |

---

## 4. Files Changed

- `branding/sddm/bharat-sddm/Main.qml`
- `branding/bootloader/splash.png`
- `build/live-build/config/bootloaders/grub-pc/splash.png`
- `build/live-build/config/bootloaders/grub-pc/live-theme/theme.txt`
- `build/live-build/config/bootloaders/isolinux/splash.png`
- `build/live-build/config/bootloaders/syslinux_common/splash.png`
- `build/live-build/config/bootloaders/syslinux_common/menu.cfg`
- `build/live-build/config/bootloaders/syslinux_common/stdmenu.cfg`
- `build/live-build/config/bootloaders/syslinux_common/live.cfg.in`
- `.gitattributes`
- `tests/test_sprint4_polish.py`
- `releases/bharat-os-1.0-sprint4-rc1-amd64.sha256`
- `releases/bharat-os-1.0-sprint4-rc1-amd64.sbom.json`
- `SPRINT4_FINAL_REPORT.md`

---

## 5. Verification Evidence

### A. UEFI Live ISO (`bharat-os-1.0-sprint4-rc1-amd64.iso`)
- **GRUB Live Menu:** Midnight Navy splash with BHARAT OS logo mark, tricolor top/bottom bars, tagline, and clean boot entries (screenshot: `sprint2_s4_01_grub.png`).
- **Plymouth Splash:** `bharat-splash` rendered cleanly on boot (screenshot: `sprint2_s4_02_plymouth.png`).
- **Live Desktop (`1920×1080`):** Midnight Navy desktop, single `Install BHARAT OS` shortcut, dark `Bharat Welcome`, clean system tray with no Fcitx5 warning (screenshot: `sprint2_s4_05_konsole.png`).
- **Live `/dev/ttyS0` QA Output:**
  - `/etc/apt/sources.list`: `NO_3142`, HTTPS `deb.debian.org` and `security.debian.org`
  - `apparmor_parser -Q --skip-cache /etc/apparmor.d/usr.bin.bharat-search-api`: `AA_PARSE_OK`
  - `/etc/default/im-config`: `IM_CONFIG_DEFAULT_MODE=none`
  - `/etc/os-release`: `ID=bharatos`
  - Indian UTF-8 locales (`*_IN.utf8`): `13`
  - Responsive SDDM markers (`isCompact`): `40`
  - All 10 Bharat apps present (`OK:`): `bharat-welcome`, `bharat-settings`, `bharat-appstore`, `bharat-security`, `bharat-updates`, `bharat-monitor`, `bharat-backup`, `bharat-languages`, `bharat-ai`, `bharat-search`.
- **`bharat-sddm` Preview (`1920×1080`):** Clean Midnight Navy theme via `sddm-greeter-qt6 --test-mode` (screenshot: `sprint2_s4_08_sddm_640x480.png`).

### B. Fresh Uninterrupted Calamares LUKS2 Install & Cold Boot
- **Target Disk:** `D:\BharatOS-VM\disks\bharat-sprint4-rc1-install-test.qcow2` (`30G` virtual, `7,249,788,928` bytes written)
- **Installer Steps:** `Erase disk` → `Encrypt system` (LUKS2) → Users (`bharat`) → Summary → Indian Leaders Slideshow (`Dr. B. R. Ambedkar`) → **`All done.`** with zero interruptions or errors (screenshots: `sprint2_s4_14_installing.png`, `sprint2_s4_16_progress.png`).
- **Cold Boot (ISO detached):**
  - `\EFI\BharatOS\shimx64.efi` prompted for passphrase on `hd0,gpt2` (`b5107693-009d-479b-89e6-67252b341922`), opened Slot 0.
  - **Automatic LUKS2 initramfs keyfile unlock succeeded** with zero `(initramfs)` drop and zero manual intervention.
  - **Responsive `bharat-sddm` at `640×480`:** Compact top-right clock (`Tue, 22 Dec 2026 05:40 AM`), centered login card, dark user/session dropdowns, and bottom power buttons (`Sleep`, `Restart`, `Shut Down`) with **zero overlap** (screenshot: `sprint2_s4_inst_02_sddm.png`).
  - Logged into installed KDE Plasma desktop cleanly (screenshot: `sprint2_s4_inst_03_desktop.png`).
- **Installed OS `/dev/ttyS0` QA Output:**
  - `systemctl is-active apparmor auditd unattended-upgrades ufw sddm NetworkManager`: **all 6 `active`**.
  - `aa-status`: `apparmor module is loaded. 135 profiles are loaded. 13 profiles are in enforce mode.`
  - `ufw status verbose`: `Status: active`, `Logging: on (low)`, `Default: deny (incoming), allow (outgoing), disabled (routed)`.
  - `/etc/apt/sources.list`: `NO_3142`, HTTPS `deb.debian.org` and `security.debian.org`.
  - `/etc/crypttab`: Both root and swap configured with `/crypto_keyfile.bin luks,discard`.
  - Plymouth: `/etc/plymouth/plymouthd.conf` and `/usr/share/plymouth/plymouthd.defaults` both set `Theme=bharat-splash`.
  - Network: `enp0s4` `UP`, IPv4 `10.0.2.15/24` (DHCP via `NetworkManager`).
  - Identity: `ID=bharatos`; Indian UTF-8 locales: `13`.

### C. Legacy BIOS (`SeaBIOS` + `isolinux`)
- Booted `bharat-os-1.0-sprint4-rc1-amd64.iso` under `qemu-system-x86_64 -machine pc,accel=whpx`.
- Verified custom `isolinux` boot menu: `BHARAT OS 1.0 Boot Menu`, Indian Green highlight on `BHARAT OS 1.0 Live (amd64)`, `BHARAT OS 1.0 Live (amd64 safe graphics)`, `Utilities`, and `Press ENTER to boot BHARAT OS or TAB to edit options` (screenshot: `sprint2_s4_bios_01_syslinux.png`).
- Booted kernel cleanly into the **BHARAT OS Plymouth splash** (screenshot: `sprint2_s4_bios_03_desktop.png`; note: capture window ended mid-Plymouth before full BIOS desktop rendered).

### D. Secure Boot Audit
- **ISO EFI Binaries Verified:**
  - `EFI/boot/bootx64.efi` (`1,036,152` bytes) matches `/usr/lib/shim/shimx64.efi.signed` (Microsoft-signed Debian shim).
  - `EFI/boot/grubx64.efi` (`2,328,000` bytes) matches `/usr/lib/grub/x86_64-efi-signed/gcdx64.efi.signed` (Debian-signed GRUB EFI).
- **SBOM Security Packages:** `shim-signed:amd64` (`1.51~1+deb13u1+16.1-2~deb13u1`), `grub-efi-amd64-signed` (`1+2.12+9+deb13u4`), `linux-image-6.12.122+deb13-amd64`, `mokutil` (`0.7.2-1`).
- **Host QEMU Runtime Status:** **UNVERIFIED (Enforced)** — `D:\Tools\QEMU\share\edk2-i386-vars.fd` is in empty Setup Mode (`MS_CA_IN_VARS=False`, `PK_STR_IN_VARS=False`, `VARS_NONZERO_BYTES=71`), and WHPX rejects `smm=on`.
- **Enrollment / Hardware Test Steps:** On a physical x86_64 UEFI machine (or a KVM/TCG host with Microsoft UEFI CA + Debian CA enrolled in `db`), enable Secure Boot in firmware settings, boot `bharat-os-1.0-sprint4-rc1-amd64.iso`, and verify with `mokutil --sb-state` returning `SecureBoot enabled`.

---

## 6. Regression Test Results (Comparison with Sprint 3)

| Check | Sprint 3 | Sprint 4 |
| :--- | :--- | :--- |
| `./scripts/verify-packages.sh` | PASS | **PASS** |
| `apparmor_parser -Q --skip-cache` | PASS (`APPARMOR_PARSE_OK`) | **PASS (`APPARMOR_PARSE_OK`)** |
| `sh -n` / `bash -n` syntax checks | PASS | **PASS** |
| `py_compile` | PASS | **PASS** |
| `pytest -q` | `31 passed, 1 skipped` | **`32 passed, 1 skipped` pre-copy; `33 passed, 1 skipped` after staging `config/bootloaders` for build** (1 skip expected in plain Debian 13 build VM) |
| Live ISO 13 Indian locales & fonts | `13/13` | **`13/13`** |
| All 10 Bharat apps present | `10/10` | **`10/10`** |
| Installed LUKS2 auto-unlock | Required manual `initrd` completion in test | **100% uninterrupted install & cold boot PASS** |
| Installed `apparmor` / `ufw` / `auditd` / `unattended-upgrades` / `sddm` / `NetworkManager` | `5/5` active (`135` profiles, `13` enforcing) | **`6/6` active (`135` profiles, `13` enforcing)** |

---

## 7. Release Candidate ISO Details

| Field | Value |
| :--- | :--- |
| **File** | `D:\BharatOS-VM\iso\bharat-os-1.0-sprint4-rc1-amd64.iso` |
| **Size** | `2,399,141,888` bytes (`2.23 GiB`) |
| **SHA-256** | `3d19356981d1caff627f7532dd4d939da8be168e411ea7cbb6be4e80beaa6ca5` |
| **SBOM** | `releases/bharat-os-1.0-sprint4-rc1-amd64.sbom.json` (`1,845` packages, SPDX-2.3) |
| **Source Commit** | `ffc4284` (`sprint4-final-qa` branch) |
| **Build Date** | `2026-12-22` |

---

## 8. Remaining Known Issues

1. **Enforced UEFI Secure Boot runtime validation:** Cannot be completed inside Windows QEMU/WHPX because `edk2-i386-vars.fd` lacks enrolled PK/KEK/db keys (`Setup Mode`) and WHPX lacks SMM support. Requires testing on physical UEFI hardware or a Linux KVM host with enrolled Microsoft/Debian CAs.
2. **Live ISO GRUB entry label text:** While the GRUB theme/splash is fully BHARAT OS branded, the `live-build`-generated default menu entry string still reads `Live system (amd64)` (whereas `isolinux` reads `BHARAT OS 1.0 Live (amd64)` and the installed GRUB reads `BHARAT OS GNU/Linux`).
3. **Legacy BIOS desktop screenshot:** SeaBIOS boot was verified through `isolinux` → kernel → Bharat Plymouth splash; a longer boot capture (~120s) is optional to screenshot the full BIOS desktop.
4. **Live `bharat-backup.timer` user symlink:** Not pre-enabled in `/etc/systemd/user/timers.target.wants/` on the live ISO (intended to be enabled by the user inside `Bharat Backup`).

---

## 9. Updated v1.0 Completion Estimate

- **~84%** (up from ~74% after Sprint 3), reflecting a clean, reproducible, **BHARAT OS 1.0 Release Candidate (`rc1`)** with branded GRUB/`isolinux`/Plymouth/SDDM, responsive `640×480`–`1920×1080` login UI, verified uninterrupted fresh Calamares LUKS2 install with automatic keyfile unlock, verified networking and security baselines, and preserved Sprint 1–3 history.

---

## 10. Sprint 5 Recommendations

1. **Physical hardware & Secure Boot QA:** Test `bharat-os-1.0-sprint4-rc1-amd64.iso` on real Intel/AMD/NVIDIA laptops/desktops (Wi-Fi, audio, sleep/resume, multi-monitor, battery, and `mokutil --sb-state` under enforced Secure Boot).
2. **Cosmetic polish:** Customize `live-build` GRUB `@LINUX_LIVE@` entry label to `BHARAT OS 1.0 Live (amd64)` to match `isolinux`.
3. **Release signing & hosting:** Generate offline GPG repository/ISO signing keys (never committed to Git), sign `SHA256SUMS`, and publish the final **BHARAT OS 1.0 GA** release.
