# BHARAT OS 1.0 — Security Release Audit

**Baseline ISO:** `bharat-os-1.0-sprint6-rc1-amd64.iso`  
**Audit Date:** 2026-12-22

| Control Area | Status | Evidence / Notes |
| :--- | :--- | :--- |
| **AppArmor** | **PASS** | `apparmor_parser -Q --skip-cache` → `AA_PARSE_OK`; CRLF bug fixed in Sprint 3 (`883770a`). Installed OS: `active (exited)`, `135` profiles loaded, `13` enforcing. |
| **UFW Firewall** | **PASS** | Active on installed OS (`Default: deny incoming, allow outgoing, disabled routed`, logging `low`). |
| **auditd** | **PASS** | Enabled and `active` on installed OS; syntax validated with `augenrules`. |
| **unattended-upgrades** | **PASS** | Enabled and `active` on installed OS (`20auto-upgrades`, `51bharatos-unattended-upgrades`). |
| **LUKS2 Disk Encryption** | **PASS** | Calamares `Erase disk` + `Encrypt system` verified uninterrupted (`Sprint 4 RC1`); automatic initramfs keyfile unlock with `UMASK=0077` & `chmod 600 /crypto_keyfile.bin`. |
| **Secret Service / API Keys** | **PASS** | `gnome-keyring` provides `org.freedesktop.secrets`; Bharat AI removed plaintext API key storage in Sprint 1 and enforces HTTPS for remote endpoints (localhost preserved). |
| **Backup Security** | **PASS** | Unsafe systemd `ExecStart` path interpolation fixed in Sprint 1; chunk-based SHA-256 verification. |
| **Bharat Search XSS** | **PASS** | Unsafe `innerHTML` removed in Sprint 1; safe DOM `textContent` and URL validation applied. |
| **Hardware Center Safety** | **PASS** | Read-only discovery; confirmation guards for proprietary driver installs and `fwupd` updates; credential redaction (`CRED: False` in live JSON/PDF reports). |
| **APT Repository Config** | **PASS** | Clean HTTPS `deb.debian.org` and `security.debian.org` (`NO_3142` verified live & installed). |
| **GPG Release Signing** | **PASS (Dev/RC Key)** | Ed25519 key `B453575A7A6D8DA89946B0661487962F5AE5BAB1` stored outside Git (`D:\BharatOS-VM\keys\bharat-release-gnupg`); detached `.asc` signatures independently verified (`RC=0`). **Recommendation:** Rotate to a passphrase-protected, air-gapped hardware key before public GA. |
| **SBOM Integrity** | **PASS** | SPDX-2.3 SBOM (`1,845` packages) signed and verified with GPG. |
| **UEFI Secure Boot Runtime** | **UNVERIFIED** | ISO EFI binaries match Debian signed packages (`shimx64.efi.signed`, `gcdx64.efi.signed`), but Windows QEMU/WHPX lacks SMM support and ships empty Setup Mode vars (`MS_CA_IN_VARS=False`). Must be verified on physical UEFI hardware or Linux KVM with enrolled CAs. |

## External Secure Boot Validation Procedure (Physical UEFI / KVM)
1. Enable Secure Boot in UEFI firmware settings (Microsoft 3rd Party UEFI CA enabled).
2. Boot `bharat-os-1.0-sprint6-rc1-amd64.iso` (verify SHA-256 + GPG first).
3. Run `mokutil --sb-state` → confirm **`SecureBoot enabled`**.
4. Attempt booting an unsigned EFI test binary → confirm firmware rejects it.
5. Verify installed disk boot via `\EFI\BharatOS\shimx64.efi` with Secure Boot still enabled.
