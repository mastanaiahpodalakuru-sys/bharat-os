# BHARAT OS 1.0 ("Prarambh") — Release Notes

**Vendor:** Ganadhipa M.S Softwares Technologies Pvt Ltd  
**Tagline:** Made in India. Designed for Everyone.  
**Release Status:** **`v1.0.0-rc1` (GA-Candidate — pending physical hardware & enforced Secure Boot gates)**  
**ISO:** `bharat-os-1.0-sprint6-rc1-amd64.iso` (`2,399,141,888` bytes · `1,845` packages)  
**SHA-256:** `e096f636c4af0f46e1740ee311ec0832dfd8d3d29a0fdfec2e1cbd71b0ccff99`  
**GPG Fingerprint:** `B453 575A 7A6D 8DA8 9946  B066 1487 962F 5AE5 BAB1` (Ed25519)

## Highlights
- **Debian 13 (Trixie) & Linux `6.12.122+deb13-amd64`** LTS baseline with **KDE Plasma 6** desktop.
- **Midnight Navy / Saffron / Indian Green** branding across GRUB, `isolinux`, Plymouth (`bharat-splash`), responsive `bharat-sddm` (`640×480`–`1920×1080`), desktop wallpaper, icons, and Calamares installer with Indian leaders slideshow.
- **11 Integrated Bharat OS Applications:** Welcome, Settings, App Store, Security Center, Update Manager, System Monitor, Backup, Language Center, AI Assistant, Bharat Search, and **Bharat Hardware & Driver Center (`bharat-hardware`)** — plus Dolphin file manager integration.
- **13 Indian UTF-8 Locales & Fonts:** Telugu, Hindi, Tamil, Kannada, Malayalam, Bengali, Marathi, Gujarati, Punjabi, Odia, Assamese, Urdu, and English (India), with Fcitx5 configured for clean Wayland startup.
- **Security Hardening:** AppArmor (`135` profiles loaded, `13` enforcing), UFW firewall (`deny incoming`), `auditd`, `unattended-upgrades`, LUKS2 encrypted install with automatic initramfs keyfile unlock, and `org.freedesktop.secrets` Secret Service credential storage.
- **Clean APT Sources:** HTTPS Debian mirrors (`deb.debian.org` and `security.debian.org`) with zero build-host proxy leaks.

## Minimum System Requirements
- **CPU:** 64-bit x86_64 processor (2+ cores recommended)
- **RAM:** 4 GB minimum (6–8 GB recommended)
- **Storage:** 30 GB minimum free disk space
- **Firmware:** UEFI (recommended) or Legacy BIOS
- **Display:** 640×480 minimum (`1280×720` or `1920×1080` recommended)

## Known Issues
- Physical Intel, AMD, NVIDIA, Wi-Fi, Bluetooth, audio, suspend/resume, and printer field testing has not yet been executed in this VM-only environment.
- Enforced UEFI Secure Boot runtime verification has not yet been executed locally (Windows QEMU/WHPX lacks SMM support and ships empty Setup Mode vars).
- Live ISO GRUB default entry label reads `Live system (amd64)` (while `isolinux` reads `BHARAT OS 1.0 Live (amd64)` and installed GRUB reads `BHARAT OS GNU/Linux`).

## Integrity & GPG Verification
```bash
sha256sum -c releases/bharat-os-1.0-sprint6-rc1-amd64.sha256
gpg --import releases/bharat-os-release-public.asc
gpg --verify releases/bharat-os-1.0-sprint6-rc1-amd64.sha256.asc releases/bharat-os-1.0-sprint6-rc1-amd64.sha256
gpg --verify releases/bharat-os-1.0-sprint6-rc1-amd64.sbom.json.asc releases/bharat-os-1.0-sprint6-rc1-amd64.sbom.json
```
