# First Bootable ISO Guide (Phase 3 Target)

> **Prerequisite:** Phase 1 & Phase 2 must be completed first inside the Debian 13 (`trixie`) build VM, including verifying all package names via `apt-cache policy`.

---

## 1. Objective

Produce our **first real, bootable Debian 13 + minimal KDE Plasma live ISO** (`bharat-os-amd64-dev.iso`) to validate the end-to-end build pipeline before layering custom branding (Phase 4) and custom desktop/apps (Phases 5–6).

---

## 2. Preflight Checks Inside the Debian 13 Build VM

1. Verify at least **15 GB free** inside the VM (`df -h /`).
2. Verify `apt-cacher-ng` is running (optional but strongly recommended to avoid re-downloading `.deb` packages on rebuilds).
3. Run the repository preflight script:
   ```bash
   ./scripts/check-env.sh
   ```

---

## 3. Running the Build

```bash
./scripts/build-iso.sh
```

What `build-iso.sh` executes:
1. Confirms root/`sudo` availability and VM disk headroom.
2. Runs `lb clean` (preserving `cache/` by default for incremental speed).
3. Runs `lb config` (invoking `build/live-build/auto/config`).
4. Runs `lb build` and captures logs to `build/live-build/build.log`.
5. Reports the resulting `.iso` path and SHA-256 checksum.

---

## 4. Verifying the ISO Safely

Boot the generated ISO in an isolated QEMU/Hyper-V session on `D:\BharatOS-VM\`:
* **BIOS boot check:** Confirm GRUB/ISOLINUX menu loads, Linux kernel boots, `systemd` reaches `graphical.target`, and SDDM/KDE Plasma starts.
* **UEFI boot check:** Confirm GRUB EFI bootloader boots cleanly with `OVMF` (QEMU) or Hyper-V Gen 2.
* **Live hardware smoke check:** Confirm `NetworkManager` acquires DHCP in VM, audio (`pipewire`) initializes, and `konsole` / `dolphin` launch.
