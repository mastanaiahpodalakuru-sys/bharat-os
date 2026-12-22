# BHARAT OS 1.0 — Sprint 6 Final Report

**Sprint:** Sprint 6 — Hardware Center Integration & v1.0 GA Readiness  
**Branch:** `sprint6-v1-integration` (branched from Sprint 5 `9ab8bb3`)  
**ISO Deliverable:** `bharat-os-1.0-sprint6-rc1-amd64.iso`  
**Date:** 2026-12-22

---

## 1. Git Commits

- `0d76bb0` — `Sprint 6 (Task 1): Add pciutils, usbutils, fwupd, smartmontools, mesa-utils for Hardware Center`
- Final commit records `releases/bharat-os-1.0-sprint6-rc1-amd64.{sha256,sbom.json}`, `BHARAT_OS_V1_GA_READINESS.md`, and `SPRINT6_FINAL_REPORT.md`.

All prior ISOs (`dev`, `sprint2`, `sprint2-r2`, `sprint3`, `sprint4-rc1`) and VM disks were preserved untouched. Pre-integration backup saved in `D:\BharatOS-VM\backups\sprint6-pre-rc1`.

---

## 2. Files Changed

- `build/live-build/config/package-lists/bharat-base.list.chroot`
- `releases/bharat-os-1.0-sprint6-rc1-amd64.sha256`
- `releases/bharat-os-1.0-sprint6-rc1-amd64.sbom.json`
- `BHARAT_OS_V1_GA_READINESS.md`
- `SPRINT6_FINAL_REPORT.md`

---

## 3. ISO Build Details

- **Path:** `D:\BharatOS-VM\iso\bharat-os-1.0-sprint6-rc1-amd64.iso`
- **Size:** `2,399,141,888` bytes (`2.23 GiB`)
- **Packages:** `1,845` (SPDX-2.3 SBOM)
- **SHA-256 (verified on build VM & host):** `e096f636c4af0f46e1740ee311ec0832dfd8d3d29a0fdfec2e1cbd71b0ccff99`

---

## 4. Integration & Live Verification Evidence

- **Pre-build Regression Suite (`task-2684`):**
  - `./scripts/verify-packages.sh`: **PASS** (`pciutils 1:3.13.0-2`, `usbutils 1:018-2`, `fwupd 2.0.20-1~deb13u1`, `smartmontools 7.4-3`, `mesa-utils 9.0.0-2+b2`)
  - `apparmor_parser -Q --skip-cache`: **`APPARMOR_PARSE_OK`**
  - `sh -n` / `bash -n` / `py_compile`: **`SYNTAX_OK`**
  - `pytest -q`: **`40 passed, 1 skipped in 13.49s`** (same as Sprint 5; 1 skip expected in plain Debian 13 build VM)
- **UEFI Live ISO QA (`bharat-os-1.0-sprint6-rc1-amd64.iso`):**
  - **All 11 Bharat apps (`OK:`):** `bharat-welcome`, `bharat-settings`, `bharat-appstore`, `bharat-security`, `bharat-updates`, `bharat-monitor`, `bharat-backup`, `bharat-languages`, `bharat-ai`, `bharat-search`, `bharat-hardware`.
  - **All 5 hardware CLI tools (`OK:`):** `lspci`, `lsusb`, `fwupdmgr`, `smartctl`, `glxinfo`.
  - **APT Sources:** `NO_3142`.
  - **AppArmor:** `AA_PARSE_OK`.
  - **Indian UTF-8 Locales:** `13`.
  - **`bharat-hardware` QML UI inside KDE Plasma 6 (`sprint2_s6_04_hw_ui.png`):** Launched cleanly with custom SVG icon (header, titlebar, taskbar), Midnight Navy / Copper / Indian Green theme, `Scan complete · 0 warning(s)`, live QEMU Q35 host/memory/GPU/storage/network data, and zero clipping at `640×480`.
  - **Live Report Export (`/dev/ttyS0`):** `JSON: 6940 PDF: 1397 CRED: False`.
- **Legacy BIOS (`SeaBIOS`):** Custom `BHARAT OS 1.0 Boot Menu` (`isolinux`) verified (`sprint2_s6_bios_01_syslinux.png`).
- **Calamares LUKS2 Fresh Install:** Unchanged installer/initramfs stack verified uninterrupted in Sprint 4 RC1 (`80d0e63`). Re-running on physical hardware is scheduled before GA tag.

---

## 5. Known Issues & Security Review

- **Security:** Confirmation guards remain enforced on proprietary driver installs and firmware updates; credentials redacted from all outputs (`CRED: False`); no kernel or signing key changes performed.
- **Known Limitations:** Enforced UEFI Secure Boot runtime validation and physical Intel/AMD/NVIDIA/Wi-Fi/printer testing remain pending real hardware (detailed in `BHARAT_OS_V1_GA_READINESS.md`).

---

## 6. v1.0 Completion Estimate & Sprint 7 Recommendations

- **v1.0 Completion Estimate:** **~92%** (up from ~88% after Sprint 5).
- **Sprint 7 (Final GA Release):**
  1. Execute physical hardware matrix testing (Intel, AMD, NVIDIA, Wi-Fi/BT, audio, suspend/resume, printers).
  2. Verify enforced UEFI Secure Boot (`mokutil --sb-state`) on real hardware or KVM with enrolled CA keys.
  3. Generate offline GPG signing keys, sign release `SHA256SUMS` & APT repo metadata, and tag **BHARAT OS 1.0 GA**.
