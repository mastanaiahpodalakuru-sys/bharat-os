# BHARAT OS 1.0 — Installation & Recovery Guide

## 1. Verify the Download
```bash
sha256sum -c releases/bharat-os-1.0-sprint6-rc1-amd64.sha256
gpg --import releases/bharat-os-release-public.asc
gpg --verify releases/bharat-os-1.0-sprint6-rc1-amd64.sha256.asc releases/bharat-os-1.0-sprint6-rc1-amd64.sha256
```

## 2. Create Bootable Media
Write `bharat-os-1.0-sprint6-rc1-amd64.iso` to an 8 GB+ USB flash drive using **Rufus** (DD mode), **BalenaEtcher**, or `dd`:
```bash
sudo dd if=bharat-os-1.0-sprint6-rc1-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync
```
*(Double-check `/dev/sdX` before running `dd`.)*

## 3. Install BHARAT OS 1.0
1. Boot from the USB drive (UEFI recommended; Legacy BIOS also supported).
2. On the Midnight Navy boot menu, select **`Live system (amd64)`** (UEFI) or **`BHARAT OS 1.0 Live (amd64)`** (BIOS).
3. Launch **Install BHARAT OS** from the desktop.
4. Choose **Region/Language**, **Keyboard Layout**, and **Disk Partitioning**:
   - Recommended: **Erase disk** + check **Encrypt system** (LUKS2).
5. Create your user account and review the **Summary** page.
6. Click **Install Now**, wait for **`All done.`**, then reboot and remove the USB drive.

## 4. First Boot & Recovery
- If LUKS2 encryption is enabled, enter your passphrase once at the GRUB prompt; initramfs automatically unlocks root and swap via `/crypto_keyfile.bin`.
- **Recovery (Emergency Shell):** Boot the Live ISO, unlock the root partition (`sudo cryptsetup open /dev/sdX2 bharat-root`), mount to `/mnt`, bind `/dev`, `/proc`, `/sys`, `/run`, then run `sudo chroot /mnt update-initramfs -u -k all` or inspect logs via `journalctl`.
- **Graphics Recovery:** Choose **`safe graphics`** from the boot menu if a GPU driver fails to initialize.
