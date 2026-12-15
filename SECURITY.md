# BHARAT OS — Security Policy & Architecture

## 1. Key & Secret Management (Zero-Trust Source Policy)

* **NO private signing keys, GPG secret keys, Secure Boot MOK private keys, TLS keys, or passwords may ever be stored in Git or source directories.**
* `.gitignore` explicitly blocks `*.key`, `*.pem`, `*.gpg`, `*.asc`, `*.p12`, `security/keys/`, and `security/private/`.
* Release signing keys must remain offline or inside isolated hardware/protected key storage outside the repository.

---

## 2. Distribution Security Baseline (Planned for Phase 8)

| Control | Implementation Target |
| :--- | :--- |
| **Signed Repositories** | GPG-signed `Release` / `InRelease` APT metadata; `apt-secure` verification enforced |
| **Mandatory Access Control** | **AppArmor** enabled in kernel (`apparmor=1 security=apparmor`) with profiles for core apps & network services |
| **Firewall** | **UFW** (backed by `nftables`) enabled by default: deny incoming, allow outgoing |
| **Secure Boot** | Compatible with Debian `shim-signed` + `grub-efi-amd64-signed` UEFI boot chain |
| **Full Disk Encryption** | **LUKS2** encryption offered as a first-class option during Calamares installation |
| **Privilege Separation** | Standard non-root user account created at install; `sudo` / Polkit authentication required for administrative tasks |
| **Security Updates** | Signed security updates via Debian security repo + Bharat OS signed repo, surfaced in Bharat Update Manager |
| **Logging & Auditing** | Persistent `systemd-journald` + `auditd` security event rules surfaced in Bharat Security Center |
| **Recovery** | GRUB recovery entry, live ISO rescue mode, and documented restore workflow via Bharat Backup |
| **SBOM** | Software Bill of Materials generated per ISO release (SPDX / CycloneDX from `dpkg-query` manifest) |

---

## 3. Vulnerability & Incident Reporting

For security issues affecting Bharat OS packages or infrastructure during development, track findings in `security/` (without committing exploit payloads or secrets) and verify fixes with reproducible package version bumps.
