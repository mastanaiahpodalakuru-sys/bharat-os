# BHARAT OS 1.0 — General Availability (GA) Release Checklist

**Current Release Candidate:** `bharat-os-1.0-sprint6-rc1-amd64.iso` (`v1.0.0-rc1`)  
**Decision:** **HOLD `v1.0.0` GA tag** until mandatory physical hardware & enforced Secure Boot gates pass.

| Gate | Requirement | Status | Evidence |
| :--- | :--- | :--- | :--- |
| **G1** | Clean Git working tree & branch history preserved | **PASS** | `sprint7-ga-release` branched from `870079b` |
| **G2** | Reproducible ISO built & SHA-256 verified | **PASS** | `e096f636...ccff99` (`2,399,141,888` bytes) |
| **G3** | SPDX-2.3 SBOM generated (`1,845` packages) | **PASS** | `releases/bharat-os-1.0-sprint6-rc1-amd64.sbom.json` |
| **G4** | Offline GPG signing & independent verification | **PASS** | Ed25519 `B453...BAB1`, `.sha256.asc` & `.sbom.json.asc` verified (`RC=0`) |
| **G5** | UEFI live boot, Plymouth, SDDM, KDE Plasma | **PASS** | Verified in QEMU + OVMF |
| **G6** | Legacy BIOS boot (`isolinux` menu) | **PASS** | Verified in QEMU + SeaBIOS |
| **G7** | Uninterrupted Calamares LUKS2 install + cold boot | **PASS (VM)** | Verified in Sprint 4 RC1 (identical installer stack) |
| **G8** | All 11 Bharat apps & 13 Indian locales present | **PASS** | Verified live on `sprint6-rc1` ISO |
| **G9** | Hardware Center QML UI & JSON/PDF export | **PASS** | `JSON: 6940 PDF: 1397 CRED: False` |
| **G10** | AppArmor, UFW, `auditd`, `unattended-upgrades`, clean APT | **PASS** | `NO_3142`, `135` profiles (`13` enforcing) |
| **G11** | Automated test suite (`pytest`) | **PASS** | `40 passed, 1 skipped` |
| **G12** | **Physical Intel/AMD/NVIDIA/Wi-Fi/printer testing** | **BLOCKED (NOT TESTED)** | Requires physical laptops/desktops |
| **G13** | **Enforced UEFI Secure Boot runtime test** | **BLOCKED (UNVERIFIED)** | Requires physical UEFI hardware or KVM with enrolled CAs |
| **G14** | Production passphrase-protected hardware GPG key rotation | **RECOMMENDED** | Current key generated unattended for RC signing |

**Next Step to Tag `v1.0.0`:** Complete **G12** and **G13** on physical hardware (or Linux KVM for G13), rotate to a passphrase-protected production GPG key (**G14**), then create annotated tag `v1.0.0`.
