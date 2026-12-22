# BHARAT OS 1.0 — Sprint 5 Final Report

**Sprint:** Sprint 5 — BHARAT Hardware & Driver Center  
**Branch:** `sprint5-hardware-driver-center` (branched from Sprint 4 RC1 `80d0e63`)  
**Base OS:** Debian 13 (Trixie) · Linux `6.12.x` LTS · KDE Plasma 6 · PyQt6 / Qt 6 QML  
**Vendor:** Ganadhipa M.S Softwares Technologies Pvt Ltd  
**Date:** 2026-12-22

---

## 1. Architecture & Modules Developed

`applications/bharat-hardware/` implements a modular, read-only-by-default hardware discovery, driver advisory, firmware, diagnostics, and enterprise reporting platform:

| Module | File | Responsibility |
| :--- | :--- | :--- |
| **Module 1: Hardware Detection** | `applications/bharat-hardware/detector.py` | Discovers CPU (`lscpu`), RAM (`/proc/meminfo`), PCI (`lspci -nnk`), USB (`lsusb`), Storage (`lsblk -J` + optional `smartctl -H`), Displays (`/sys/class/drm`), and SMBIOS/DMI with graceful fallbacks when tools are absent or unprivileged. |
| **Module 2: Graphics Driver Manager** | `applications/bharat-hardware/graphics.py` | Classifies Intel, AMD, NVIDIA, VirtIO, and virtual GPUs; checks active driver, loaded kernel module (`lsmod`), module version (`modinfo`), acceleration (`glxinfo`), and Debian APT availability (`nvidia-driver`); enforces explicit user confirmation + explains UEFI Secure Boot MOK signing. |
| **Module 3: Network & Wireless** | `applications/bharat-hardware/network.py` | Detects Wi-Fi, Ethernet, virtual NICs, and USB Bluetooth; checks `dmesg` firmware-load errors and `nmcli` connectivity; provides troubleshooting guidance and redacts credentials (`psk`, `password`, `passphrase`, `secret`, `key`). |
| **Module 4: Audio & Peripherals** | `applications/bharat-hardware/peripherals.py` | Detects PipeWire/PulseAudio server (`pactl`/`pw-cli`), PCI audio controllers, sinks/sources, CUPS printers (`lpstat -p -d`), and SANE scanners (`scanimage -L`). |
| **Module 5: Firmware Center** | `applications/bharat-hardware/firmware.py` | Integrates `fwupdmgr get-devices --json` and offline/cached `get-updates --json`; displays recovery notices and refuses firmware flashing without explicit user confirmation. |
| **Module 6: Hardware Diagnostics** | `applications/bharat-hardware/diagnostics.py` | Collects 1-minute CPU load (`/proc/loadavg`), RAM utilization, thermal sensors (`/sys/class/thermal`), laptop battery health (`/sys/class/power_supply`), and hardware warnings without background polling loops. |
| **Module 7: Hardware Center UI** | `applications/bharat-hardware/main.py`, `ui.qml` | Responsive Qt 6 / QML desktop app using **Midnight Navy (`#0B132B`)**, **Copper (`#D97736`)**, and **Indian Green (`#138808`)** accents with 10 sections: **Overview, Graphics, Network, Audio, Storage, Bluetooth, Printers, Firmware, Diagnostics, System Report**. Non-blocking background refresh via `run_in_worker()`. |
| **Module 8: Enterprise Report** | `applications/bharat-hardware/report.py` | Exports sanitized `bharatos.hardware-report/v1` reports in **JSON** and **dependency-free PDF (`%PDF-1.4`)** with `credentials_included: false`. |

### Packaging & Branding
- Icon: `branding/icons/bharat-icons/scalable/apps/bharat-hardware.svg`
- Desktop entry: `applications/desktop-entries/bharat-hardware.desktop`
- Staging: Added `bharat-hardware` to `scripts/sync-apps-to-livebuild.sh`

---

## 2. Git Commits (`sprint5-hardware-driver-center`)

- `743c3f0` — `Sprint 5: Implement BHARAT Hardware & Driver Center (modules 1-8, UI, tests)`
- `1919c03` — `Sprint 5: Support flat sibling imports for direct /usr/bin/bharat-hardware execution`
- `b43cd50` — `Sprint 5: Fix AMD/ATI substring false positive matching 'Corporation' in Intel GPU names`
- Final commit adds `SPRINT5_FINAL_REPORT.md`.

All Sprint 1–4 ISOs (`dev`, `sprint2`, `sprint2-r2`, `sprint3`, `sprint4-rc1`) and existing VM disks remain preserved untouched.

---

## 3. Automated Test & Live QEMU Verification Results

### A. Debian 13 Build VM Regression Suite
- `python3 -m py_compile applications/bharat-hardware/*.py tests/test_hardware_center.py`: **`PY_COMPILE_OK`**
- `bash -n scripts/sync-apps-to-livebuild.sh`: **PASS**
- `pytest -q`: **`40 passed, 1 skipped in 3.78s`**
  - Verified CPU/RAM/PCI/USB/storage parsing, Intel & NVIDIA classification, proprietary NVIDIA confirmation guard, missing driver & firmware warnings, Wi-Fi PSK redaction (`<REDACTED>`), offline/missing tool (`rc=127`) & permission denied (`rc=126`) handling, audio/CUPS/SANE detection, `fwupd` confirmation guard, JSON & valid PDF (`%PDF-1.4` ... `%%EOF`) export, all 10 UI section formatters, and packaging wiring.
  - Caught & fixed 2 real bugs during testing: relative import failure under flat script execution (`1919c03`) and `"ati" in "Corporation"` matching Intel GPUs as AMD (`b43cd50`).
  - The 1 skipped test is `test_target_fonts_and_locales_present` (expected inside the plain Debian 13 build VM).

### B. Live QEMU Virtual-Hardware Smoke Test
Executed `collect_full_snapshot()`, `export_json_report()`, and `export_pdf_report()` live inside the Debian 13 QEMU VM:
- **JSON Export:** `/tmp/s5_live_hw.json` (`6,031` bytes)
- **PDF Export:** `/tmp/s5_live_hw.pdf` (`1,432` bytes, magic `%PDF-1.4`)
- **Detected Hardware:**
  - Host: `QEMU Standard PC (Q35 + ICH9, 2009)` · Kernel `6.12.121+deb13-amd64` · Memory `5.79 GiB (13.1% used)`
  - GPU: `Device [1234:1111] (rev 02)` · Active driver `bochs-drm`
  - Network: `NetworkManager: connected | Connectivity: full` · `[VIRTUAL] Red Hat, Inc. Virtio network device [1af4:1000]` (`virtio-pci`, Status `OK`)
  - Storage: `/dev/sr0 1024M [sata] QEMU DVD-ROM`, `/dev/vda 40G [virtio]`
  - Firmware: `fwupd Available: True`, 2 devices detected, `0` updates available
  - Diagnostics: CPU Load (1m) `0.33`, Memory Used `13.1%`, Warnings `0`

---

## 4. Hardware Compatibility Matrix

| Hardware Category | Virtual / QEMU Status | Physical Hardware Status | Notes |
| :--- | :--- | :--- | :--- |
| Intel CPU & `i915`/`xe` GPU | Unit-tested (mocked) | **Not yet physically tested** | In-tree kernel drivers compatible with Secure Boot. |
| AMD CPU & `amdgpu` GPU | Unit-tested (mocked) | **Not yet physically tested** | Warns if legacy `radeon` driver is bound. |
| NVIDIA GPU (`nouveau` / `nvidia-driver`) | Unit-tested (mocked) | **Not yet physically tested** | Refuses proprietary install without confirmation; documents MOK signing requirement. |
| VirtIO / Bochs QEMU GPU | **Verified live in QEMU** | N/A | Detected `bochs-drm` cleanly. |
| Wi-Fi / Ethernet / Bluetooth | **Verified live (VirtIO NIC)**; Wi-Fi/BT unit-tested | **Not yet physically tested** | Firmware packages already staged in `bharat-base.list.chroot`. |
| Audio (PipeWire / PulseAudio) | Unit-tested (mocked) | **Not yet physically tested** | Supports `pactl` and `pw-cli` fallback. |
| Storage (`lsblk` + optional SMART) | **Verified live in QEMU** | **Not yet physically tested** | Graceful fallback when `smartctl` is missing/unprivileged. |
| Printers / Scanners (CUPS / SANE) | Unit-tested (mocked) | **Not yet physically tested** | Works offline without CUPS installed. |
| Firmware (`fwupd`) | **Verified live in QEMU** | **Not yet physically tested** | Never forces updates; requires explicit confirmation. |

---

## 5. Security Assessment

- **No automatic driver removal or proprietary install:** `build_driver_install_plan()` blocks unless `user_confirmed=True`.
- **No forced firmware flashing:** `build_firmware_update_plan()` blocks unless `user_confirmed=True`.
- **Credential redaction:** `redact_secrets()` scrubs `psk`, `password`, `passphrase`, `secret`, and `key` values from both live UI warnings and exported JSON/PDF reports (`credentials_included: false`).
- **Safe process execution:** `default_runner()` uses argument lists without `shell=True`, enforces a `6s` timeout, and handles `PermissionError`/`OSError` cleanly.

---

## 6. Known Limitations & Sprint 6 Recommendations

1. **Physical hardware QA not yet executed:** Intel, AMD, NVIDIA, real Wi-Fi/Bluetooth, laptop battery/thermals, and CUPS printers must be tested on physical machines before claiming broad hardware certification.
2. **ISO rebuild not yet performed for Sprint 5:** Rebuild `bharat-os-1.0-sprint5-amd64.iso` when ready to ship `bharat-hardware` inside the live image and visually capture its QML UI inside KDE Plasma.
3. **Interactive install actions in QML:** Currently `graphics.py` and `firmware.py` provide gated plan builders and display advisory commands; interactive `pkexec` confirmation dialogs can be wired in Sprint 6 after physical GPU/firmware testing.
4. **Enforced UEFI Secure Boot testing:** Still pending physical UEFI hardware or a Linux KVM host with enrolled CA keys.

---

## 7. Updated v1.0 Completion Estimate

- **~88%** (up from ~84% after Sprint 4), reflecting the new modular **BHARAT Hardware & Driver Center** (`40 passed, 1 skipped` + live QEMU hardware detection & JSON/PDF export verified).
