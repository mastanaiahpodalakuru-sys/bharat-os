# BHARAT OS 1.0 — Sprint 8 Preflight Report

**Mode:** Read-only preflight inspection (no signing keys modified, no ISO modified, no `v1.0.0` tag created)  
**Date:** 2026-12-22

---

## 1. Git Status & HEAD

- **Current Branch:** `sprint8-final-ga-validation` *(already created from `sprint7-ga-release` `8226b34` in the prior Sprint 8 setup turn)*
- **Current HEAD:** `08e5892` (`Sprint 8: Add external hardware QA & production key-rotation scripts and SPRINT8_FINAL_REPORT.md`)
- **Ancestor `sprint7-ga-release` HEAD:** `8226b34` (intact)
- **Working Tree:** Clean (`## sprint8-final-ga-validation`)
- **Tags:** None (`v1.0.0` tag **not** created)
- **Branches Preserved:** `main`, `sprint4-final-qa`, `sprint5-hardware-driver-center`, `sprint6-v1-integration`, `sprint7-ga-release`, `sprint8-final-ga-validation`

---

## 2. Previous ISOs, VM Disks & Backups Verified

- **ISOs in `D:\BharatOS-VM\iso\` (all intact):**
  - `bharat-os-1.0-dev-amd64.iso` (`2,389,770,240` bytes)
  - `bharat-os-1.0-sprint2-amd64.iso` (`2,389,770,240` bytes)
  - `bharat-os-1.0-sprint2-r2-amd64.iso` (`2,341,928,960` bytes)
  - `bharat-os-1.0-sprint3-amd64.iso` (`2,399,141,888` bytes)
  - `bharat-os-1.0-sprint4-rc1-amd64.iso` (`2,399,141,888` bytes)
  - `bharat-os-1.0-sprint6-rc1-amd64.iso` (`2,399,141,888` bytes)
  - `debian-13.8.0-amd64-netinst.iso` (`794,820,608` bytes)
- **VM Disks in `D:\BharatOS-VM\disks\` (all intact):**
  - `bharat-build.qcow2` (`33,345,306,624` bytes)
  - `bharat-sprint2-install-test.qcow2` (`7,042,105,344` bytes)
  - `bharat-sprint3-install-test.qcow2` (`7,573,209,088` bytes)
  - `bharat-sprint4-rc1-install-test.qcow2` (`7,266,172,928` bytes)
  - `bharat-test-scratch.qcow2` (`6,989,938,688` bytes)
- **Backups in `D:\BharatOS-VM\backups\`:** `sprint4-pre-rc1`, `sprint6-pre-rc1`, `sprint7-pre-ga`, `sprint8-pre-ga`

---

## 3. RC1 ISO Integrity Result

- **File:** `D:\BharatOS-VM\iso\bharat-os-1.0-sprint6-rc1-amd64.iso`
- **Actual SHA-256:** `e096f636c4af0f46e1740ee311ec0832dfd8d3d29a0fdfec2e1cbd71b0ccff99`
- **Recorded SHA-256:** `e096f636c4af0f46e1740ee311ec0832dfd8d3d29a0fdfec2e1cbd71b0ccff99`
- **Result:** **`MATCH=True`**

---

## 4. GPG Signing Status & Key Storage Assessment

- **Public Key:** `releases/bharat-os-release-public.asc` (Ed25519 fingerprint `B453 575A 7A6D 8DA8 9946  B066 1487 962F 5AE5 BAB1`)
- **Detached Signature Verification (clean public-key-only keyring):**
  - `bharat-os-1.0-sprint6-rc1-amd64.sha256.asc`: **`Good signature`**, `SHA_SIG_RC=0`
  - `bharat-os-1.0-sprint6-rc1-amd64.sbom.json.asc`: **`Good signature`**, `SBOM_SIG_RC=0`
- **Private Key Storage Check (no private key material read or exported):**
  - `KEY_DIR_EXISTS=True` (`D:\BharatOS-VM\keys\bharat-release-gnupg`)
  - `KEY_INSIDE_REPO=False` (strictly outside Git repository)
  - Note: Existing RC key was generated unattended for RC signing; rotate to a passphrase-protected, offline production key before public GA distribution.

---

## 5. Existing Release Documentation Verified

All present in repo root:
- `BHARAT_OS_1.0_RELEASE_NOTES.md`
- `BHARAT_OS_1.0_HARDWARE_COMPATIBILITY.md`
- `BHARAT_OS_1.0_SECURITY_AUDIT.md`
- `BHARAT_OS_1.0_INSTALLATION_GUIDE.md`
- `BHARAT_OS_1.0_GA_CHECKLIST.md`
- `SPRINT4_FINAL_REPORT.md`, `SPRINT5_FINAL_REPORT.md`, `SPRINT6_FINAL_REPORT.md`, `SPRINT7_FINAL_REPORT.md`, `SPRINT8_FINAL_REPORT.md`

---

## 6. Available Hardware & Secure Boot Test Environment

- **Host Machine:** `Dell Inc. OptiPlex 3046` (`17,075,838,976` bytes / ~16 GB RAM, Windows 11)
- **Virtualization:** QEMU + WHPX (does **not** support SMM `smm=on`)
- **OVMF Secure Boot Vars (`D:\Tools\QEMU\share\edk2-i386-vars.fd`):** `MS_CA_IN_VARS=False` (empty Setup Mode)
- **External Physical Hardware Lab:** None attached to this session (`Intel`/`AMD`/`NVIDIA`/Wi-Fi/printer testing cannot be executed automatically here)

---

## 7. Outstanding Release Blockers

1. **G12 — Physical hardware validation:** `NOT TESTED` (Intel, AMD, NVIDIA, Wi-Fi, Bluetooth, audio, suspend/resume, printers/scanners).
2. **G13 — Enforced UEFI Secure Boot runtime test:** `UNVERIFIED` (`MS_CA_IN_VARS=False`, WHPX lacks SMM).
3. **G14 — Production GPG key rotation:** `PENDING` (interactive passphrase-protected offline Ed25519 / hardware-backed key).

---

## 8. Recommended Execution Sequence

1. Run `scripts/rotate-release-key.sh` interactively on an offline machine to create a passphrase-protected production key and produce `.prod.asc` signatures (preserving the historical RC key).
2. Flash `bharat-os-1.0-sprint6-rc1-amd64.iso` to a USB drive and test on real Intel/AMD/NVIDIA laptops & desktops with Secure Boot enabled.
3. Inside each booted machine, run `scripts/validate-physical-hardware.sh` to generate sanitized evidence bundles (`mokutil --sb-state`, security services, `bharat-hardware` JSON/PDF).
4. Once G12, G13, and G14 pass with evidence, update `BHARAT_OS_1.0_GA_CHECKLIST.md` and `BHARAT_OS_1.0_HARDWARE_COMPATIBILITY.md`, then create annotated tag **`v1.0.0`**.
