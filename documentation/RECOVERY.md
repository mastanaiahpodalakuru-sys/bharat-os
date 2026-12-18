# BHARAT OS — System Recovery & Security Incident Procedures

## 1. Verify ISO Integrity Before Installation
Always verify the SHA-256 checksum published in `releases/` before writing an ISO to USB or booting:
```bash
sha256sum -c bharat-os-1.0-dev-amd64.sha256
```

---

## 2. GRUB Bootloader Recovery (From Live ISO)
If a dual-boot update or disk change breaks GRUB on an installed BHARAT OS UEFI system:
1. Boot from the BHARAT OS Live ISO and open **Konsole**.
2. Identify your root and EFI partitions (`lsblk -f`).
3. Mount and repair inside a chroot:
   ```bash
   sudo mount /dev/nvme0n1p2 /mnt
   sudo mount /dev/nvme0n1p1 /mnt/boot/efi
   for d in dev proc sys run; do sudo mount --bind "/$d" "/mnt/$d"; done
   sudo chroot /mnt grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=BharatOS
   sudo chroot /mnt update-grub
   ```

---

## 3. Recovering a LUKS2 Encrypted System
If the installed system uses full disk encryption (`LUKS2`) and fails to boot:
1. Boot the BHARAT OS Live ISO.
2. Unlock the encrypted root volume safely:
   ```bash
   sudo cryptsetup luksOpen /dev/nvme0n1p2 bharat_crypt
   sudo mount /dev/mapper/bharat_crypt /mnt
   ```
3. Back up essential files with **Bharat Backup** or repair `/etc/crypttab` and rebuild `initramfs` (`update-initramfs -u`).

---

## 4. AppArmor & Firewall Recovery
* **View denied AppArmor events:** `sudo aa-status` and `sudo journalctl -k | grep apparmor`
* **Temporarily switch a profile to complain mode:** `sudo aa-complain /etc/apparmor.d/<profile>`
* **Check UFW firewall rules:** `sudo ufw status verbose`
* **Reset firewall to BHARAT OS safe defaults:**
  ```bash
  sudo ufw reset
  sudo ufw default deny incoming
  sudo ufw default allow outgoing
  sudo ufw enable
  ```

---

## 5. Security Audit Logs & Package Verification
* **Inspect authentication & privilege escalation audit events:**
  `sudo ausearch -k bharat_priv_esc -ts recent`
* **Verify installed Debian/BHARAT OS file checksums (`debsums` / `dpkg -V`):**
  `sudo dpkg --verify`
* **Inspect Software Bill of Materials (SBOM):**
  See `releases/bharat-os-1.0-dev-amd64.sbom.json`.
