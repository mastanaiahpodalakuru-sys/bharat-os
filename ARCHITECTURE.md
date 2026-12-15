# BHARAT OS — System Architecture

## 1. Architectural Principles

1. **Real Linux Distribution:** Built directly from Debian 13 (`trixie`) repositories using `debootstrap` and `live-build`, producing hybrid BIOS/UEFI bootable ISOs installed via Calamares.
2. **Native Desktop & Apps:** KDE Plasma desktop customized via native Plasma Look-and-Feel packages, KWin/Plasma configuration, and standalone Qt 6 / QML / C++ / Python applications—never web wrappers or browser simulations.
3. **Strict Isolation:** All ISO builds, chroots, and package installations execute inside an isolated Debian 13 VM on `D:`, never mutating or formatting the Windows host.
4. **Security by Default:** Signed APT repositories, AppArmor enforcement, host firewall (`ufw`/`nftables`), standard non-root user privileges, optional LUKS full-disk encryption, and reproducible SBOM generation.

---

## 2. Layered OS Stack

```text
+------------------------------------------------------------------+
|  Core Bharat OS Applications (Qt 6 / QML / C++ / Python)         |
|  Welcome | Settings | App Store | Security | Updates | Monitor   |
|  Backup  | File Mgr Integration | Language Center | AI Assistant |
+------------------------------------------------------------------+
|  Desktop Environment (KDE Plasma / KWin / SDDM / Kirigami)       |
|  Windows-familiar taskbar, Start menu, tray, Bharat Look & Feel  |
|  13 Indian Language Input (IBus/Fcitx5 + Noto/Indic Fonts)       |
+------------------------------------------------------------------+
|  System Services & Security Layer                                |
|  systemd | NetworkManager | PipeWire | AppArmor | UFW | Polkit   |
|  auditd / journald | unattended-upgrades / Bharat Update Daemon  |
+------------------------------------------------------------------+
|  Base OS & Package Layer (Debian 13 "Trixie" Stable)             |
|  APT / dpkg | Bharat APT Meta-packages | GRUB 2 | Plymouth       |
+------------------------------------------------------------------+
|  Kernel & Firmware                                               |
|  Debian Linux Kernel (amd64) | initramfs-tools | linux-firmware  |
+------------------------------------------------------------------+
```

---

## 3. Core Subsystems

### 3.1 Build & Packaging Pipeline
* **ISO Composition:** `build/live-build/` defines the chroot packages, kernel parameters, live hooks, and bootloader configuration.
* **Custom Packaging:** `debian/` holds `.deb` source definitions for `bharat-desktop`, `bharat-branding`, `bharat-security-defaults`, and individual Bharat applications so updates flow cleanly through `APT / dpkg`.
* **Installer:** `installer/` configures **Calamares** with custom branding, Indian timezone/locale defaults, standard user creation, and optional LUKS2 full-disk encryption.

### 3.2 Brand & Desktop Experience
* **Palette:** Midnight Navy (`#0B132B`), Saffron (`#FF9933`), Indian Green (`#138808`), Clean Slate/Ivory surfaces.
* **Boot & Auth:** Plymouth boot splash -> SDDM login screen -> KDE Plasma 6 session -> KScreenLocker.
* **Familiarity:** Bottom single-row panel with compact Start launcher, pinned apps, task manager, system tray, notification center, and Windows-aligned keyboard shortcuts (`Meta` to open launcher, `Meta+E` for Dolphin, `Meta+L` to lock).

### 3.3 Core Applications & Built-in Search (Phase 6)
All 10 Bharat OS applications in `applications/`—plus **Bharat Search** (`applications/bharat-search/`, detailed in [applications/bharat-search/ARCHITECTURE.md](applications/bharat-search/ARCHITECTURE.md))—will run as native Linux processes interfacing with real backends (`systemd` D-Bus, PackageKit/APT, AppArmor/UFW, `systemd-journald`, `restic`/`rsync`, Fcitx5/localectl, Python/FastAPI + PostgreSQL search backend, and local/configurable AI runtime).

### 3.4 Localization Architecture (Phase 7)
Supports **Telugu, Hindi, Tamil, Kannada, Malayalam, Bengali, Marathi, Gujarati, Punjabi, Odia, Assamese, Urdu, and English** via Unicode (`UTF-8`) locales, `fonts-noto-*` / Lohit / Indic families, Fcitx5/IBus phonetic & InScript input methods, and Qt Linguist (`.ts`/`.qm`) + `gettext` translations.
