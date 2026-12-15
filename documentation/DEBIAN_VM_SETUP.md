# Debian 13 ("Trixie") Build & Test VM Setup Guide

**Host Profile Verified During Phase 1:**
* **OS:** Windows 10 Pro (64-bit, Build 19045)
* **CPU:** Intel Core i5-6500 (4 cores / 4 threads)
* **RAM:** 15.9 GB total (~3.5 GB free under normal load)
* **Drive `C:`:** 34.96 GB free (**DO NOT USE for VMs or ISOs**)
* **Drive `D:`:** 151.63 GB free (**USE EXCLUSIVELY** for VM storage and builds)
* **Virtualization:** Windows Hypervisor / WSL 2 is active (`HypervisorPresent: True`)

---

## 1. Safest VM Sizing (16 GB Host / Limited Storage)

| Setting | Recommended Value | Rationale |
| :--- | :--- | :--- |
| **Storage Path** | `D:\BharatOS-VM\` | Protects `C:` (34.96 GB free) from filling up |
| **Virtual Disk** | **40 GB dynamically allocated** (`vhdx` / `qcow2` / `vdi`) | Starts at ~3–4 GB on `D:`, accommodates base Debian + `live-build` chroot + cached `.deb`s + test ISO |
| **RAM (Build Mode)** | **4096 MB (4 GB)** | Safe with Windows open; leaves ~12 GB for Windows host |
| **RAM (Plasma GUI Test)** | **6144 MB (6 GB)** | Close browser/Docker first so Windows does not swap heavily |
| **vCPUs** | **3 vCPUs** (or **4 vCPUs** during heavy ISO compression) | Keeping 1 core free prevents Windows UI stutter on a 4-core CPU |
| **Base ISO** | Debian 13 (`trixie`) **amd64 netinst** (~650 MB) | Minimal download; installs only required packages |

---

## 2. Hypervisor Options

### Option A (Recommended): Hyper-V + QEMU (WHPX)
Because WSL 2 / Windows Hypervisor is already enabled on this Windows 10 Pro machine:
1. **Hyper-V** (native Windows 10 Pro feature) or **QEMU for Windows (`-accel whpx`)** runs at native hardware virtualization speed without conflicting with WSL 2 / Docker Desktop.
2. **Critical Hyper-V Storage Setting:** Before creating any VM in Hyper-V Manager, change:
   * **Virtual Hard Disks default folder** -> `D:\BharatOS-VM\vhdx`
   * **Virtual Machines default folder** -> `D:\BharatOS-VM\config`
3. **Hyper-V Generation:** Use **Generation 2 (UEFI)**. Disable *Secure Boot* temporarily during initial unsigned test ISO prototyping, or use the *Microsoft UEFI Certificate Authority* template once testing Debian `shim-signed` in Phase 8.

### Option B: VirtualBox
* Functional, but while Windows Hypervisor/WSL 2 is active, VirtualBox falls back to slower NEM/WHPX execution.
* If chosen, set **File -> Preferences -> General -> Default Machine Folder** to `D:\BharatOS-VM\VirtualBox` before creating the VM.

---

## 3. Debian 13 Guest Installation Settings (Minimal Build VM)

When installing Debian 13 (`trixie`) netinst inside the VM:
1. **Hostname:** `bharat-build`
2. **Domain:** local / blank
3. **Root password:** Leave blank to automatically configure `sudo` for your standard build user (or set root and add user to `sudo`).
4. **Username:** `bharatdev` (standard non-root user)
5. **Partitioning:** Guided — use entire virtual disk (`40 GB` virtual disk only), single `/` partition (plus swap file or 2 GB swap) so space is never stranded in unused `/home` or `/var` partitions.
6. **Software Selection (`tasksel`):**
   * Uncheck *Debian desktop environment* and *GNOME/KDE* inside the **build VM** itself to keep the build VM lean (~3 GB installed, < 1 GB RAM idle!).
   * Check **SSH server** and **standard system utilities**.
   * *(You will test the full graphical KDE Plasma Bharat OS ISO in a separate lightweight test VM or QEMU window, keeping the build VM fast and clean.)*

---

## 4. Shared Code Access (Host <-> Build VM)

Recommended lightweight workflow:
* Edit code on Windows in `d:\Bharath OS` using Google Antigravity.
* Inside the Debian 13 build VM, either:
  * Sync via Git (local bare remote or SSH/HTTPS), **or**
  * Mount `d:\Bharath OS` over read-only/project share (`9p` / SMB / VirtualBox shared folder), copying or building from a Linux-native workspace (`~/bharat-os-work`) because `live-build` requires Linux POSIX permissions, symlinks, and device nodes inside `chroot/` (never build `live-build` directly on an NTFS/CIFS mount).
