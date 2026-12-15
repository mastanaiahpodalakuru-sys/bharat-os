# BHARAT OS — Development Roadmap

Development proceeds strictly phase by phase. Each phase requires concrete verification before advancing.

| Phase | Milestone | Key Deliverables | Status |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Development Environment Setup | Windows host audit, storage isolation on `D:`, Git repo structure, Debian 13 VM setup, `live-build` scaffolding, package inventory | **In Progress** |
| **Phase 2** | Debian Base Configuration | Verify Debian 13 (`trixie`) repos & packages, configure `apt-cacher-ng`, baseline `debootstrap` / `live-build` config, kernel & `systemd` defaults | Pending |
| **Phase 3** | First Bootable ISO | Build minimal Debian 13 + KDE Plasma live ISO, verify BIOS & UEFI boot in QEMU/Hyper-V | Pending |
| **Phase 4** | Bharat OS Branding | Logo, wallpapers, Plymouth boot splash, SDDM login theme, lock screen, system & app icon themes | Pending |
| **Phase 5** | Custom Desktop | Customized KDE Plasma layout (Start menu, taskbar, tray, notifications, display/multi-monitor, theme settings) | Pending |
| **Phase 6** | Core Applications | Implement all 10 native Qt 6 / QML / C++ / Python applications with real system backends | Pending |
| **Phase 7** | Indian Language Support | Fonts, Fcitx5/IBus input methods, keyboard layouts, and verified translations for all 13 languages | Pending |
| **Phase 8** | Security Integration | Signed APT repo, AppArmor profiles, UFW defaults, Secure Boot shim verification, LUKS option, audit logging, SBOM | Pending |
| **Phase 9** | Installer & Hardware Testing | Calamares installer integration, real VM install tests, Wi-Fi/audio/GPU/printer compatibility matrix | Pending |
| **Phase 10** | Bharat OS 1.0 | Release candidate QA, security audit, reproducible checksums, hardware docs, Bharat OS 1.0 release | Pending |
