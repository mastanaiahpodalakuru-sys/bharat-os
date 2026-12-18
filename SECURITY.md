# BHARAT OS — Security Policy & Architecture

## 1. Key & Secret Management (Zero-Trust Source Policy)

* **NO private signing keys, GPG secret keys, Secure Boot MOK private keys, TLS keys, or passwords may ever be stored in Git or source directories.**
* `.gitignore` explicitly blocks `*.key`, `*.pem`, `*.gpg`, `*.asc`, `*.p12`, `security/keys/`, and `security/private/`.
* Release signing keys must remain offline or inside isolated hardware/protected key storage outside the repository.

---

## 2. Distribution Security Baseline (Phase 8 Implemented)

| Control | Implementation Target |
| :--- | :--- |
| **Signed Repositories** | GPG-signed `Release` / `InRelease` APT metadata via `reprepro` (`infrastructure/apt-repo/` + `scripts/sign-apt-repo.sh` using offline `BHARAT_GPG_KEY_ID`) |
| **Mandatory Access Control** | **AppArmor** enabled in kernel (`apparmor=1 security=apparmor`) with `apparmor-profiles`, `apparmor-profiles-extra`, and custom profile `security/apparmor/usr.bin.bharat-search-api` |
| **Firewall** | **UFW** enabled in `0200-bharatos-security.hook.chroot`: deny incoming, allow outgoing |
| **Secure Boot** | Bundled Debian `shim-signed`, `grub-efi-amd64-signed`, and `mokutil` |
| **Full Disk Encryption** | **LUKS2** encryption enabled in Calamares (`partition.conf` + `cryptsetup` + Plymouth LUKS prompt) |
| **Privilege Separation** | Standard non-root user account created at install; `sudo` / Polkit authentication required; `libpam-pwquality` + `DIR_MODE=0750` + kernel `sysctl` hardening (`99-bharatos-hardening.conf`) |
| **Security Updates** | Automatic security updates via `unattended-upgrades` (`51bharatos-unattended-upgrades`, `20auto-upgrades`), surfaced in **Bharat Update Manager** |
| **Logging & Auditing** | Persistent `systemd-journald` (`99-bharatos-persistent.conf`) + `auditd` rules (`30-bharatos-security.rules`) surfaced in **Bharat Security Center** |
| **Recovery** | Documented GRUB rescue, LUKS unlock, firewall/AppArmor reset, and `dpkg --verify` workflows in [documentation/RECOVERY.md](documentation/RECOVERY.md) |
| **SBOM** | Automated SPDX-2.3 JSON Software Bill of Materials generated per ISO build via `scripts/generate-sbom.py` |

---

## 3. Vulnerability & Incident Reporting

For security issues affecting Bharat OS packages or infrastructure during development, track findings in `security/` (without committing exploit payloads or secrets) and verify fixes with reproducible package version bumps.
