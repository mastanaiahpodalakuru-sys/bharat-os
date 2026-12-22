# BHARAT OS 1.0 — Hardware Compatibility Matrix

> **Honesty Note:** Only QEMU virtual hardware has been executed live in this environment. All physical Intel, AMD, NVIDIA, and peripheral entries are explicitly marked **`NOT TESTED`** until verified on real machines.

## A. Virtual / QEMU Hardware (Executed Live)

| Component | Model / ID | Detected Driver | Firmware / Tool | Result | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Host / Chipset | QEMU Standard PC (Q35 + ICH9, 2009) | Linux `6.12.122+deb13-amd64` | OVMF UEFI & SeaBIOS | **PASS** | Live + Installed |
| GPU (QEMU) | Bochs / VirtIO (`1234:1111`, `virtio-gpu`) | `bochs-drm` / `virtio-pci` | Built-in | **PASS** | Detected in `bharat-hardware` |
| Network (QEMU) | VirtIO net (`1af4:1000`) | `virtio-pci` | Built-in | **PASS** | DHCP `10.0.2.15/24`, `NetworkManager` active |
| Storage (QEMU) | VirtIO Block (`vda` 30G/40G), DVD (`sr0`) | `virtio_blk`, `sr_mod` | `lsblk`, `smartctl` | **PASS** | LUKS2 auto-unlock verified |
| Firmware (`fwupd`) | Virtual EFI firmware devices | `fwupdmgr 2.0.20` | `fwupd` | **PASS** | `2` devices queried, `0` updates |

## B. Physical Intel Hardware

| Feature | Status | Notes |
| :--- | :--- | :--- |
| CPU detection | **NOT TESTED** | Parser unit-tested with fixture (`lscpu`) |
| Integrated graphics (`i915`/`xe`) | **NOT TESTED** | Driver check unit-tested; in-tree Secure Boot compatible |
| Wi-Fi (`iwlwifi`) / Bluetooth | **NOT TESTED** | `firmware-iwlwifi` bundled in ISO |
| Audio (`snd_hda_intel` / SOF) | **NOT TESTED** | `firmware-sof-signed` & `alsa-ucm-conf` bundled |
| Storage (NVMe/SATA) / Suspend-Resume | **NOT TESTED** | Requires physical laptop QA |

## C. Physical AMD Hardware

| Feature | Status | Notes |
| :--- | :--- | :--- |
| CPU detection | **NOT TESTED** | Parser unit-tested |
| Radeon graphics (`amdgpu`/`radeon`) | **NOT TESTED** | False-positive `ati`/`Corporation` bug fixed in `b43cd50` |
| Wi-Fi (`ath`/`mt7921`/`rtw89`) / Bluetooth / Audio / Storage | **NOT TESTED** | Firmware packages bundled in `bharat-base.list.chroot` |

## D. Physical NVIDIA Hardware

| Feature | Status | Notes |
| :--- | :--- | :--- |
| GPU detection (`nouveau` / `nvidia`) | **NOT TESTED** | Unit-tested with RTX 3050 fixture |
| Proprietary driver availability & confirmation guard | **Unit-tested** | Requires explicit user confirmation; never auto-installed |
| Secure Boot MOK signing | **NOT TESTED** | Documented in `bharat-hardware` UI & Security Audit |

## E. Other Peripherals

| Peripheral | Status | Notes |
| :--- | :--- | :--- |
| Physical Ethernet | **NOT TESTED** | `firmware-realtek` bundled |
| Printers (CUPS) / Scanners (SANE) | **NOT TESTED** | Parser unit-tested with mock `lpstat`/`scanimage` |
| USB peripherals / External monitors | **NOT TESTED** | `usbutils` bundled; multi-monitor via KDE KScreen |

## Driver Installation Guidance
- Open-source Intel (`i915`/`xe`), AMD (`amdgpu`), and NVIDIA (`nouveau`) drivers are included in the Linux `6.12` kernel.
- Proprietary NVIDIA drivers (`nvidia-driver`) are **never installed automatically** and require enabling Debian `non-free` sources plus MOK signing if UEFI Secure Boot is enabled.
