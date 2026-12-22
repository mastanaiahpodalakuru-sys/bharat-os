# BHARAT OS 1.0 — General Availability (GA) Readiness Report

**Product:** BHARAT OS 1.0 ("Prarambh")  
**Vendor:** Ganadhipa M.S Softwares Technologies Pvt Ltd  
**Tagline:** Made in India. Designed for Everyone.  
**Release Candidate ISO:** `bharat-os-1.0-sprint6-rc1-amd64.iso`  
**Branch / Commit:** `sprint6-v1-integration` (`0d76bb0` + Sprint 6 reports/manifests)  
**Base OS:** Debian 13 (Trixie) · Linux `6.12.122+deb13-amd64` · KDE Plasma 6 · PyQt6 / Qt 6 QML  
**Date:** 2026-12-22

---

## 1. Final Application Inventory (11/11 Integrated & Verified)

| # | Application | Command | Status in `sprint6-rc1` ISO |
| :- | :--- | :--- | :--- |
| 1 | Bharat Welcome | `bharat-welcome` | **OK — Present & Verified** |
| 2 | Bharat Settings | `bharat-settings` | **OK — Present & Verified** |
| 3 | Bharat App Store | `bharat-appstore` | **OK — Present & Verified** |
| 4 | Bharat Security Center | `bharat-security` | **OK — Present & Verified** |
| 5 | Bharat Update Manager | `bharat-updates` | **OK — Present & Verified** |
| 6 | Bharat System Monitor | `bharat-monitor` | **OK — Present & Verified** |
| 7 | Bharat Backup | `bharat-backup` | **OK — Present & Verified** |
| 8 | Bharat Language Center | `bharat-languages` | **OK — Present & Verified** |
| 9 | Bharat AI Assistant | `bharat-ai` | **OK — Present & Verified** |
| 10 | Bharat Search | `bharat-search` | **OK — Present & Verified** |
| 11 | **Bharat Hardware & Driver Center** | `bharat-hardware` | **OK — Integrated, QML UI Verified & Live Report Export Verified** |

Plus **Bharat File Manager Integration** (`bharat-file-action` + Dolphin ServiceMenu) and **13 Indian UTF-8 locales & fonts** (`en_IN`, `te_IN`, `hi_IN`, `ta_IN`, `kn_IN`, `ml_IN`, `bn_IN`, `mr_IN`, `gu_IN`, `pa_IN`, `or_IN`, `as_IN`, `ur_IN`).

---

## 2. Release Candidate ISO Details

| Field | Value |
| :--- | :--- |
| **ISO File** | `D:\BharatOS-VM\iso\bharat-os-1.0-sprint6-rc1-amd64.iso` |
| **Size** | `2,399,141,888` bytes (`2.23 GiB`) |
| **SHA-256** | `e096f636c4af0f46e1740ee311ec0832dfd8d3d29a0fdfec2e1cbd71b0ccff99` |
| **SBOM** | `releases/bharat-os-1.0-sprint6-rc1-amd64.sbom.json` (`1,845` packages, SPDX-2.3) |
| **Hardware CLI Packages Verified** | `pciutils 1:3.13.0-2`, `usbutils 1:018-2`, `fwupd 2.0.20-1~deb13u1`, `smartmontools 7.4-3`, `mesa-utils 9.0.0-2+b2` |

---

## 3. Hardware Compatibility Matrix

| Category | QEMU / Virtual Status | Physical Hardware Status | Notes |
| :--- | :--- | :--- | :--- |
| Intel CPU & `i915`/`xe` GPU | Unit-tested (mocked) | **Not yet physically tested** | In-tree kernel drivers compatible with Secure Boot. |
| AMD CPU & `amdgpu` GPU | Unit-tested (mocked) | **Not yet physically tested** | Fixed `ati`/`Corporation` false positive in `b43cd50`. |
| NVIDIA GPU (`nouveau` / `nvidia-driver`) | Unit-tested (mocked) | **Not yet physically tested** | Confirmation-gated; documents MOK signing requirement. |
| QEMU Q35 / VirtIO GPU / Bochs GPU | **Verified live in QEMU** | N/A | `bochs-drm` & `virtio-pci` detected cleanly. |
| VirtIO Network | **Verified live (`10.0.2.15/24`)** | N/A | `NetworkManager` active & connected. |
| Physical Wi-Fi / Bluetooth / Audio | Unit-tested; firmware packages bundled | **Not yet physically tested** | Requires laptop/desktop field QA. |
| Storage (`lsblk` + optional `smartctl`) | **Verified live in QEMU** | **Not yet physically tested** | Graceful fallback when unprivileged/missing. |
| Printers / Scanners (CUPS / SANE) | Unit-tested (mocked) | **Not yet physically tested** | Works offline gracefully. |
| Firmware (`fwupd`) | **Verified live in QEMU** | **Not yet physically tested** | Confirmation-gated; never forces flashing. |

---

## 4. Security & Secure Boot Status

- **AppArmor:** `apparmor_parser -Q --skip-cache` → `AA_PARSE_OK`; active on installed encrypted OS (`135` profiles loaded, `13` enforcing).
- **UFW Firewall:** `active` (`deny incoming`, `allow outgoing`, `disabled routed`).
- **Auditing & Auto-Updates:** `auditd` and `unattended-upgrades` enabled & active on installed OS.
- **APT Mirrors:** Clean HTTPS (`NO_3142`, zero localhost proxy leak).
- **Hardware Center Safety:** No automatic driver removal/install, no forced firmware flashing, and full credential redaction (`CRED: False` in live JSON/PDF report export).
- **UEFI Secure Boot Runtime Status:** **UNVERIFIED (Enforced)** — ISO EFI binaries match Debian signed packages (`shimx64.efi.signed` and `gcdx64.efi.signed`), but Windows QEMU's `edk2-i386-vars.fd` is in empty Setup Mode (`MS_CA_IN_VARS=False`) and WHPX does not support `smm=on`.

---

## 5. Boot & Installation Results

- **UEFI Live Boot (`sprint6-rc1`):** **PASS** — Branded GRUB menu → Bharat Plymouth splash → KDE Plasma desktop → `bharat-hardware` QML UI launched cleanly with zero clipping (`sprint2_s6_04_hw_ui.png`).
- **Legacy BIOS Live Boot (`sprint6-rc1`):** **PASS** — Custom `BHARAT OS 1.0 Boot Menu` (`isolinux`) booted cleanly (`sprint2_s6_bios_01_syslinux.png`).
- **Calamares LUKS2 Fresh Install & Cold Boot:** **PASS (inherited from unchanged installer/initramfs stack verified in Sprint 4 RC1 `80d0e63`)** — Zero Calamares, GRUB, cryptsetup, or kernel changes occurred in Sprints 5–6. A final install pass on physical hardware is recommended prior to GA tag.

---

## 6. Release Checklist & Remaining Blockers

- [x] All 11 Bharat OS applications integrated and executable
- [x] Responsive `bharat-sddm` (`640×480`–`1920×1080`) & branded GRUB/`isolinux`/Plymouth
- [x] Clean APT sources (`NO_3142`), AppArmor, UFW, `auditd`, `unattended-upgrades`
- [x] All 13 Indian UTF-8 locales & fonts
- [x] Enterprise Hardware Report export (`JSON` & `PDF`, `CRED: False`)
- [x] SHA-256 & SPDX-2.3 SBOM generated and verified
- [ ] **Blocker 1 (Hardware QA):** Physical Intel/AMD/NVIDIA laptop & desktop testing (Wi-Fi, audio, battery, suspend/resume, CUPS printers)
- [ ] **Blocker 2 (Secure Boot):** Enforced Secure Boot verification on physical UEFI hardware or KVM host with enrolled CA keys (`mokutil --sb-state`)
- [ ] **Blocker 3 (Release Signing):** Generate offline GPG signing keys (outside Git) and sign GA `SHA256SUMS` & APT repo metadata
