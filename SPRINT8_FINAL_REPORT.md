# BHARAT OS 1.0 — Sprint 8 Final Report

**Sprint:** Sprint 8 — External Hardware Validation & Final GA Release  
**Branch:** `sprint8-final-ga-validation` (branched from Sprint 7 `8226b34`)  
**Candidate ISO (retained unchanged):** `bharat-os-1.0-sprint6-rc1-amd64.iso`  
**GA Release Decision:** **HOLD `v1.0.0` annotated tag — Maintain `v1.0.0-rc1` (GA-Candidate)**  
**Date:** 2026-12-22

---

## 1. Preflight & Release Integrity Re-Verification

- **Git Baseline:** Verified `8226b34` (`sprint7-ga-release`), branched to `sprint8-final-ga-validation`, backed up metadata to `D:\BharatOS-VM\backups\sprint8-pre-ga`.
- **RC1 ISO Preserved:** `D:\BharatOS-VM\iso\bharat-os-1.0-sprint6-rc1-amd64.iso` (`2,399,141,888` bytes, `1,845` packages, SHA-256 `e096f636c4af0f46e1740ee311ec0832dfd8d3d29a0fdfec2e1cbd71b0ccff99`).
- **Historical RC Signing Key Preserved:** `B453575A7A6D8DA89946B0661487962F5AE5BAB1` (`ed25519`, stored outside Git at `D:\BharatOS-VM\keys\bharat-release-gnupg`).
- **Independent Signature Re-Verification (clean public-key-only keyring):**
  - `releases/bharat-os-1.0-sprint6-rc1-amd64.sha256.asc`: **`Good signature`** (`SHA_SIG_RC=0`)
  - `releases/bharat-os-1.0-sprint6-rc1-amd64.sbom.json.asc`: **`Good signature`** (`SBOM_SIG_RC=0`)
- **All prior ISOs (`dev`, `sprint2`, `sprint2-r2`, `sprint3`, `sprint4-rc1`, `sprint6-rc1`) & VM disks preserved untouched.**

---

## 2. External Validation & Key-Rotation Tooling Added

Because this session runs exclusively on a single Windows 11 host with QEMU/WHPX (no physical Intel/AMD/NVIDIA test lab and no Linux KVM host with enrolled Secure Boot CAs), two ready-to-run scripts were added to close the remaining external gates cleanly:

1. **`scripts/validate-physical-hardware.sh`** — Runs on real Intel, AMD, or NVIDIA hardware booted into BHARAT OS 1.0 RC1; captures `mokutil --sb-state`, `efibootmgr -v`, `systemctl` security services, `aa-status`, `ufw status verbose`, `NO_3142` APT check, all 11 Bharat apps, 13 Indian locales, and sanitized `bharat-hardware` JSON/PDF reports (`credentials_included=False`) into a tarball.
2. **`scripts/rotate-release-key.sh`** — Interactive passphrase-protected Ed25519 production key rotation helper that refuses any keyring path inside the Git repo, preserves the historical RC key, exports `releases/bharat-os-prod-public.asc`, creates `.prod.asc` detached signatures for SHA-256 & SBOM, and independently verifies them against a clean keyring.

---

## 3. GA Release Gate Summary

| Gate | Requirement | Status | Action Required to Close |
| :--- | :--- | :--- | :--- |
| **G1–G11** | Git tree, ISO SHA-256, SBOM, RC GPG sigs, UEFI/BIOS/LUKS2 VM, 11 apps, 13 locales, `bharat-hardware` UI & reports, AppArmor/UFW/`auditd`/`unattended-upgrades`, `pytest` (`40 passed, 1 skipped`) | **PASS** | Complete |
| **G12** | Physical Intel / AMD / NVIDIA / Wi-Fi / Bluetooth / Audio / Printer testing | **BLOCKED (`NOT TESTED`)** | Boot RC1 USB on real hardware & run `scripts/validate-physical-hardware.sh` |
| **G13** | Enforced UEFI Secure Boot runtime test (`mokutil --sb-state` → `SecureBoot enabled`) | **BLOCKED (`UNVERIFIED`)** | Run on physical UEFI machine or Linux KVM host with enrolled Microsoft/Debian CAs |
| **G14** | Interactive passphrase-protected production GPG key rotation | **PENDING (Operator)** | Run `scripts/rotate-release-key.sh` interactively on an offline machine |

---

## 4. Final GA Decision & Completion Estimate

- **Annotated `v1.0.0` GA Tag:** **Not created** (held honestly until **G12**, **G13**, and **G14** are completed outside this VM-only host).
- **Exact Final GA Tag Command (once G12–G14 pass):**
  ```bash
  git tag -a v1.0.0 -F BHARAT_OS_1.0_RELEASE_NOTES.md
  ```
- **Current Release Status:** **`BHARAT OS 1.0 RC1 (GA-Candidate)`** — **~95% complete** (all software, packaging, branding, installer, security, and automated QA work is complete; only physical hardware execution and interactive offline key rotation remain).
