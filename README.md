# BHARAT OS

**Made in India. Designed for Everyone.**

**Company:** Ganadhipa M.S Softwares Technologies Pvt Ltd  
**Product:** BHARAT OS  
**Category:** Private Indian Desktop Operating System (Debian-based Linux Distribution)

---

## Overview

BHARAT OS is a real, bootable, and installable desktop Linux distribution built on **Debian 13 (Trixie) Stable** with the **Linux Kernel**, **KDE Plasma**, **Qt 6 / QML**, **C++**, **Python**, **systemd**, **NetworkManager**, **APT / dpkg**, **GRUB**, **Debian Live Build**, and **Calamares**.

It is designed to deliver a fast, secure, Windows-familiar desktop experience with first-class Indian language support (13 languages), native core applications, and a distinctive Indian visual identity (Midnight Navy, Saffron, and Indian Green) without implying government endorsement or using government emblems.

---

## Repository Structure

```text
bharat-os/
├── build/          # Debian Live Build configuration and ISO build definitions
├── debian/         # Debian packaging metadata for Bharat OS metapackages and configs
├── branding/       # Logo, wallpapers, Plymouth boot splash, SDDM, lock screen, icons
├── desktop/        # KDE Plasma desktop defaults, layout, panels, Look-and-Feel
├── applications/   # Native Qt 6 / QML / C++ / Python core Bharat OS applications
├── services/       # systemd units, background daemons, update/security helpers
├── packages/       # Package manifests, APT pinning, and compatibility tracking
├── installer/      # Calamares installer branding, modules, and partitioning configs
├── infrastructure/ # APT repository tooling, mirror/build automation, CI configs
├── security/       # AppArmor profiles, firewall defaults, SBOM, hardening policies
├── hardware/       # Hardware compatibility matrix, firmware notes, driver profiles
├── tests/          # Automated ISO boot, localization, security, and UI test suites
├── documentation/  # VM setup guides, ISO build guides, architecture & operator docs
├── scripts/        # Host/VM helper scripts (preflight checks, incremental ISO builds)
└── releases/       # Release manifests, checksums, and release notes (no ISO binaries in Git)
```

---

## Core Documentation

| Document | Purpose |
| :--- | :--- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System layers, Debian base, KDE Plasma desktop stack, security, and app architecture |
| [ROADMAP.md](ROADMAP.md) | 10-phase roadmap from environment setup to Bharat OS 1.0 |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Hardware constraints, Git workflow, coding standards, and VM isolation rules |
| [SECURITY.md](SECURITY.md) | Signing boundaries, AppArmor, firewall, Secure Boot, LUKS, SBOM, and key hygiene |
| [BUILD.md](BUILD.md) | Debian Live Build workflow, incremental caching, and QEMU/UEFI testing |
| [documentation/DEBIAN_VM_SETUP.md](documentation/DEBIAN_VM_SETUP.md) | Step-by-step Debian 13 build/test VM guide for 16 GB RAM / limited storage |
| [desktop/DESKTOP_PLAN.md](desktop/DESKTOP_PLAN.md) | KDE Plasma layout, branding palette, and native core applications plan |
| [packages/REQUIRED_PACKAGES.md](packages/REQUIRED_PACKAGES.md) | Build host and target OS package inventory (pending Debian 13 verification) |

---

## Current Status

* **Active Phase:** Phase 1 — Development Environment Setup
* **Host Target:** Windows 10 Pro (16 GB RAM, i5-6500 4C/4T, `D:` drive for all VM & build storage)
* **Next Milestone:** Complete Phase 1 Debian 13 build VM setup and verify `live-build` package compatibility before Phase 2.
