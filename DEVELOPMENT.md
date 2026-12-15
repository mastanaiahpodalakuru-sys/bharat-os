# BHARAT OS — Development Guide

## 1. Host Environment Constraints & Isolation Rules

Verified host constraints on the founder's workstation:
* **OS:** Windows 10 Pro (64-bit, Build 19045)
* **CPU:** Intel Core i5-6500 (4 cores / 4 threads)
* **RAM:** 15.9 GB total (`~3.5 GB` free under typical desktop load)
* **Drive `C:`:** `34.96 GB` free — **STRICTLY OFF-LIMITS** for VMs, ISOs, or build caches.
* **Drive `D:`:** `151.63 GB` free — **ALL** Bharat OS source, VM disks, ISOs, and caches must reside on `D:`.

### VM Resource Allocation Policy
* **RAM:** `4096 MB` (4 GB) for headless ISO builds; `6144 MB` (6 GB) when testing the graphical KDE Plasma desktop (close heavy Windows apps first).
* **CPU:** `3` vCPUs for interactive work (keeps 1 core free for Windows) or `4` vCPUs during `squashfs` compression.
* **Disk:** `40 GB` dynamically allocated virtual disk on `D:\BharatOS-VM\`.
* **Host Safety:** Never format host drives, repartition host disks, or run unreviewed destructive commands on Windows.

---

## 2. Git & Source Control Standards

* **Repository root:** `d:\Bharath OS`
* **Branching model:**
  * `main`: stable, tested phase milestones.
  * `phase/<n>-<topic>` or `feat/<area>`: active feature branches.
* **Never commit:** ISO images, `.qcow2`/`.vhdx`/`.vdi` disk images, `live-build` `cache/`/`chroot/`/`binary/` directories, private signing keys, or credentials.
* **Verification rule:** Never mark a package, script, or ISO feature as working until it has been executed and verified inside the Debian 13 VM or QEMU/Hyper-V test boot.

---

## 3. Coding Standards

* **System Scripts:** POSIX `sh` or `bash` with `set -euo pipefail`, shellcheck-clean where possible.
* **Core Applications:** C++20 / Qt 6 / QML (Kirigami / QtQuick Controls) for performance-sensitive UI & system utilities; Python 3 (PySide6 / PyQt6) for rapid system integration services and tooling.
* **Packaging:** Standard Debian `debhelper` (`debian/control`, `debian/rules`, `debian/changelog`) so every Bharat OS component installs cleanly via `dpkg`/`APT`.
