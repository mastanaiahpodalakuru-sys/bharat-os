# BHARAT OS 1.0 — Sprint 7 Final Report

**Sprint:** Sprint 7 — Physical Hardware Validation, Secure Boot & GA Release  
**Branch:** `sprint7-ga-release` (branched from Sprint 6 `870079b`)  
**Candidate ISO:** `bharat-os-1.0-sprint6-rc1-amd64.iso` (retained — no code changes required, no RC2 rebuilt)  
**GA Decision:** **HOLD `v1.0.0` annotated tag — Marked as `v1.0.0-rc1` / GA-Candidate**  
**Date:** 2026-12-22

---

## 1. Release Integrity & Offline GPG Signing

- **ISO File:** `D:\BharatOS-VM\iso\bharat-os-1.0-sprint6-rc1-amd64.iso` (`2,399,141,888` bytes · `1,845` packages)
- **ISO SHA-256 (re-verified on Windows host):** `e096f636c4af0f46e1740ee311ec0832dfd8d3d29a0fdfec2e1cbd71b0ccff99`
- **GPG Key Algorithm:** `EDDSA` / `ed25519` (sign-only, expires `2y`)
- **GPG Key Fingerprint:** `B453575A7A6D8DA89946B0661487962F5AE5BAB1`
- **Private Keyring & Revocation Cert:** Stored strictly outside Git at `D:\BharatOS-VM\keys\bharat-release-gnupg` (revocation cert in `openpgp-revocs.d\B453575A7A6D8DA89946B0661487962F5AE5BAB1.rev`). Never committed and never placed in the ISO.
- **Public Key:** `releases/bharat-os-release-public.asc`
- **Independent Verification (clean public-key-only keyring):**
  - `bharat-os-1.0-sprint6-rc1-amd64.sha256.asc`: **`Good signature`** (`SHA_SIG_RC=0`)
  - `bharat-os-1.0-sprint6-rc1-amd64.sbom.json.asc`: **`Good signature`** (`SBOM_SIG_RC=0`)
- **Production Key Note:** Because the RC signing key was generated unattended (`%no-protection`) for reproducible verification, rotate to a passphrase-protected, air-gapped hardware key before public GA distribution.

---

## 2. Physical Hardware & Secure Boot Gate Results

| Gate | Status | Honest Assessment |
| :--- | :--- | :--- |
| **Physical Intel / AMD / NVIDIA / Wi-Fi / Audio / Printers** | **`NOT TESTED`** | Only QEMU virtual hardware is available in this environment. QEMU results are **not** claimed as physical hardware validation. |
| **Enforced UEFI Secure Boot Runtime** | **`UNVERIFIED`** | ISO EFI binaries match Debian signed packages (`shimx64.efi.signed`, `gcdx64.efi.signed`), but Windows QEMU/WHPX lacks SMM support and ships empty Setup Mode vars (`MS_CA_IN_VARS=False`). External hardware validation steps are documented in `BHARAT_OS_1.0_SECURITY_AUDIT.md`. |
| **VM UEFI / BIOS / LUKS2 / 11 Apps / 13 Locales / Security** | **`PASS`** | Verified across Sprints 4–6 (`40 passed, 1 skipped`, `JSON: 6940 PDF: 1397 CRED: False`, `NO_3142`, `135` AppArmor profiles / `13` enforcing). |

---

## 3. Deliverables Created

- `BHARAT_OS_1.0_RELEASE_NOTES.md`
- `BHARAT_OS_1.0_HARDWARE_COMPATIBILITY.md`
- `BHARAT_OS_1.0_SECURITY_AUDIT.md`
- `BHARAT_OS_1.0_INSTALLATION_GUIDE.md`
- `BHARAT_OS_1.0_GA_CHECKLIST.md`
- `SPRINT7_FINAL_REPORT.md`
- `releases/bharat-os-release-public.asc`
- `releases/bharat-os-1.0-sprint6-rc1-amd64.sha256.asc`
- `releases/bharat-os-1.0-sprint6-rc1-amd64.sbom.json.asc`

All prior ISOs (`dev`, `sprint2`, `sprint2-r2`, `sprint3`, `sprint4-rc1`, `sprint6-rc1`) and VM disks were preserved untouched. Backups saved in `D:\BharatOS-VM\backups\sprint7-pre-ga`.

---

## 4. GA Tag Decision & Final Completion Estimate

- **Annotated `v1.0.0` GA Tag:** **Not created yet** (mandatory gates **G12** physical hardware validation and **G13** enforced Secure Boot runtime verification remain incomplete in this VM-only environment).
- **Release Classification:** **`BHARAT OS 1.0 RC1 (GA-Candidate)`**
- **Final v1.0 Completion Estimate:** **~95%** (remaining ~5% is strictly physical hardware QA, enforced Secure Boot test on real UEFI/KVM, and rotating to a passphrase-protected production GPG key prior to tagging `v1.0.0`).
