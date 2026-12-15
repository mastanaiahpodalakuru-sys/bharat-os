# BHARAT OS — Build & Verification Guide

> **Note:** Phase 1 prepares the build configuration and documentation. Actual Debian 13 (`trixie`) package compatibility and ISO builds are executed **inside the isolated Debian 13 VM** starting in Phase 1 Step 4 / Phase 2.

---

## 1. Prerequisites (Inside the Debian 13 Build VM)

All ISO builds run inside the Debian 13 (`trixie`) VM (`amd64`), **never directly on Windows**.

Required VM build tools (to be verified with `apt-cache policy` before installation):
* `live-build`
* `debootstrap`
* `squashfs-tools`
* `xorriso`
* `isolinux` / `syslinux-common`
* `grub-pc-bin` and `grub-efi-amd64-bin`
* `mtools` and `dosfstools`
* `apt-cacher-ng` (recommended to cache downloaded `.deb` packages across incremental ISO builds)
* `git`

---

## 2. Incremental Build Strategy (Saving Bandwidth & Disk)

Because storage and download bandwidth are constrained:
1. **Cache `.deb` packages locally** using `apt-cacher-ng` inside the VM (`http://127.0.0.1:3142/deb.debian.org/debian`).
2. **Preserve `build/live-build/cache/`** between builds when only configuration or branding changes (`lb clean --binary` or `lb clean` without `--purge`), avoiding re-downloading hundreds of megabytes of base Debian packages.
3. **Prune old ISOs:** Keep only the current test ISO and latest milestone ISO inside the VM; copy verified milestone artifacts to `D:\BharatOS-Releases\` on the host if needed.

---

## 3. First Minimal ISO Build Instructions (Preview for Phase 3)

Once the Debian 13 VM is provisioned (see [documentation/DEBIAN_VM_SETUP.md](documentation/DEBIAN_VM_SETUP.md)):

```bash
# 1. Verify VM environment & free disk space (at least 15 GB free inside VM)
./scripts/check-env.sh

# 2. Enter the live-build working directory
cd build/live-build

# 3. Initialize live-build configuration (uses auto/config)
sudo lb config

# 4. Build the ISO (logs saved to build.log)
sudo lb build 2>&1 | tee build.log
```

---

## 4. Testing the Built ISO Safely

Never write test ISOs to host disks. Boot the generated `.iso` strictly inside a virtual machine:
* **QEMU (BIOS/UEFI):** Test inside QEMU using `-m 4096` (or `6144` for Plasma GUI) with a separate virtual test disk—never host physical drives.
* **Hyper-V / VirtualBox:** Mount the ISO as a virtual DVD drive in an isolated test VM with a `20–30 GB` dynamic virtual disk on `D:\BharatOS-VM\`.
