"""Comprehensive unit & offline scenario tests for BHARAT Hardware & Driver Center."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HW_DIR = REPO_ROOT / "applications" / "bharat-hardware"
APPS_DIR = REPO_ROOT / "applications"
for p in (str(APPS_DIR), str(HW_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import detector  # noqa: E402
import diagnostics  # noqa: E402
import firmware  # noqa: E402
import graphics  # noqa: E402
import main as hw_main  # noqa: E402
import network  # noqa: E402
import peripherals  # noqa: E402
import report  # noqa: E402

SAMPLE_LSCPU = """\
Architecture: x86_64
CPU(s): 8
Vendor ID: GenuineIntel
Model name: Intel(R) Core(TM) i7-1255U
Core(s) per socket: 4
Socket(s): 1
Virtualization: VT-x
"""

SAMPLE_MEMINFO = """\
MemTotal:       16384000 kB
MemAvailable:    8192000 kB
SwapTotal:       2097152 kB
SwapFree:        2097152 kB
"""

SAMPLE_LSPCI = """\
00:02.0 VGA compatible controller [0300]: Intel Corporation Alder Lake-UP3 GT2 [8086:46a8]
\tKernel driver in use: i915
\tKernel modules: i915, xe
01:00.0 3D controller [0302]: NVIDIA Corporation GA107M [GeForce RTX 3050 Mobile] [10de:25a2]
\tKernel driver in use: nouveau
\tKernel modules: nouveau
02:00.0 Network controller [0280]: Intel Corporation Wi-Fi 6E AX211 [8086:51f0]
\tKernel driver in use: iwlwifi
\tKernel modules: iwlwifi
03:00.0 Ethernet controller [0200]: Realtek Semiconductor RTL8111/8168 [10ec:8168]
00:1f.3 Audio device [0403]: Intel Corporation Alder Lake Audio [8086:51c8]
\tKernel driver in use: snd_hda_intel
"""

SAMPLE_LSUSB = """\
Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
Bus 001 Device 004: ID 8087:0033 Intel Corp. AX211 Bluetooth
"""

SAMPLE_LSBLK = json.dumps({
    "blockdevices": [
        {"name": "nvme0n1", "size": "512G", "type": "disk", "model": "WD Blue SN580", "tran": "nvme", "rota": False, "mountpoint": None},
        {"name": "nvme0n1p1", "size": "512M", "type": "part", "model": None, "tran": "nvme", "rota": False, "mountpoint": "/boot/efi"},
    ]
})


def _mock_runner(args: list[str]) -> tuple[int, str, str]:
    cmd = " ".join(args)
    if args[0] == "lscpu":
        return (0, SAMPLE_LSCPU, "")
    if args[:2] == ["lspci", "-nnk"]:
        return (0, SAMPLE_LSPCI, "")
    if args[0] == "lsusb":
        return (0, SAMPLE_LSUSB, "")
    if args[0] == "lsblk":
        return (0, SAMPLE_LSBLK, "")
    if args[0] == "smartctl":
        return (0, "SMART overall-health self-assessment test result: PASSED", "")
    if args[0] == "lsmod":
        return (0, "Module Size Used by\ni915 12345 1\nnouveau 12345 1\n", "")
    if args[0] == "modinfo":
        return (0, "6.12.122", "")
    if args[0] == "glxinfo":
        return (0, "direct rendering: Yes\nOpenGL renderer string: Mesa Intel(R) Iris(R) Xe", "")
    if args[:2] == ["apt-cache", "policy"]:
        return (0, "nvidia-driver:\n  Installed: (none)\n  Candidate: 535.216.01-1", "")
    if args[0] == "dmesg":
        return (0, "iwlwifi 0000:02:00.0: firmware: failed to load iwlwifi-so-a0.ucode psk=SuperSecret123", "")
    if args[0] == "nmcli":
        return (0, "connected:full", "")
    if args[:2] == ["pactl", "info"]:
        return (0, "Server Name: PulseAudio (on PipeWire 1.4.2)", "")
    if cmd == "pactl list short sinks":
        return (0, "1\talsa_output.pci-0000_00_1f.3\tPipeWire", "")
    if cmd == "pactl list short sources":
        return (0, "1\talsa_input.pci-0000_00_1f.3\tPipeWire\n2\talsa_output.monitor\tPipeWire", "")
    if args[0] == "lpstat":
        return (0, "system default destination: HP_Laser\nprinter HP_Laser is idle.", "")
    if args[0] == "scanimage":
        return (0, "device `escl:http://127.0.0.1:8080' is a HP MFP", "")
    if args[:2] == ["fwupdmgr", "get-devices"]:
        return (0, json.dumps({"Devices": [{"Name": "System Firmware", "Vendor": "Demo", "Version": "1.0.0", "Flags": ["updatable"], "Guid": ["abc"]}]}), "")
    if args[:2] == ["fwupdmgr", "get-updates"]:
        return (0, json.dumps({"Devices": [{"Name": "System Firmware", "Releases": [{"Version": "1.2.0"}]}]}), "")
    return (127, "", "not found")


def test_parsers_and_detection() -> None:
    inv = detector.detect_hardware(runner=_mock_runner)
    assert inv.cpu.cores == 4
    assert inv.cpu.threads == 8
    assert len(inv.pci_devices) == 5
    assert len(inv.usb_devices) == 2
    assert len(inv.storage) == 1
    assert inv.storage[0].health == "PASSED"

    mem = detector.parse_meminfo(SAMPLE_MEMINFO)
    assert mem.used_percent == 50.0


def test_graphics_intel_and_nvidia_confirmation_guard() -> None:
    inv = detector.detect_hardware(runner=_mock_runner)
    gpus = graphics.detect_graphics(inv.pci_devices, runner=_mock_runner)
    assert len(gpus) == 2
    intel, nvidia = gpus[0], gpus[1]
    assert intel.vendor == "Intel" and intel.module_loaded is True
    assert "Hardware accelerated" in intel.acceleration
    assert nvidia.vendor == "NVIDIA" and nvidia.proprietary_available is True
    assert "MOK" in nvidia.secure_boot_note

    refused = graphics.build_driver_install_plan(nvidia, user_confirmed=False)
    assert refused["allowed"] is False
    allowed = graphics.build_driver_install_plan(nvidia, user_confirmed=True)
    assert allowed["allowed"] is True


def test_network_missing_driver_and_secret_redaction() -> None:
    inv = detector.detect_hardware(runner=_mock_runner)
    net = network.detect_network(inv.pci_devices, inv.usb_devices, runner=_mock_runner)
    assert len(net.adapters) == 2
    assert any(a.status == "Missing driver" for a in net.adapters)
    assert any(a.status == "Firmware warning" for a in net.adapters)
    assert len(net.bluetooth) == 1
    assert "SuperSecret123" not in json.dumps(net.to_dict())
    assert "<REDACTED>" in json.dumps(net.to_dict())


def test_peripherals_and_firmware_confirmation_guard() -> None:
    inv = detector.detect_hardware(runner=_mock_runner)
    periph = peripherals.detect_peripherals(inv.pci_devices, inv.usb_devices, runner=_mock_runner)
    assert "PipeWire" in periph.audio_server
    assert len(periph.speakers) == 1
    assert len(periph.microphones) == 1
    assert len(periph.printers) == 1 and periph.printers[0].is_default is True
    assert len(periph.scanners) == 1

    fw = firmware.detect_firmware(runner=_mock_runner)
    assert fw.fwupd_available is True
    assert fw.updates_available == 1
    assert firmware.build_firmware_update_plan(fw.devices[0], user_confirmed=False)["allowed"] is False
    assert firmware.build_firmware_update_plan(fw.devices[0], user_confirmed=True)["allowed"] is True


def test_offline_missing_tools_and_permission_denied() -> None:
    def broken_runner(args: list[str]) -> tuple[int, str, str]:
        if args[0] == "dmidecode":
            return (126, "", "Permission denied")
        return (127, "", "not installed")

    inv = detector.detect_hardware(runner=broken_runner)
    assert "lspci" in inv.missing_tools
    assert "lsusb" in inv.missing_tools
    assert "lsblk" in inv.missing_tools
    net = network.detect_network([], [], runner=broken_runner)
    assert net.nm_state == "nmcli unavailable"
    fw = firmware.detect_firmware(runner=broken_runner)
    assert fw.fwupd_available is False


def test_enterprise_report_json_and_pdf_export(tmp_path: Path) -> None:
    inv = detector.detect_hardware(runner=_mock_runner)
    gpus = graphics.detect_graphics(inv.pci_devices, runner=_mock_runner)
    net = network.detect_network(inv.pci_devices, inv.usb_devices, runner=_mock_runner)
    periph = peripherals.detect_peripherals(inv.pci_devices, inv.usb_devices, runner=_mock_runner)
    fw = firmware.detect_firmware(runner=_mock_runner)
    diag = diagnostics.collect_diagnostics(inv)

    payload = report.build_report_payload(
        inventory=inv.to_dict(),
        graphics=[g.to_dict() for g in gpus],
        network=net.to_dict(),
        peripherals=periph.to_dict(),
        firmware=fw.to_dict(),
        diagnostics=diag.to_dict(),
    )
    assert payload["summary"]["credentials_included"] is False
    assert "SuperSecret123" not in json.dumps(payload)

    json_path = report.export_json_report(payload, tmp_path / "hw.json")
    pdf_path = report.export_pdf_report(payload, tmp_path / "hw.pdf")
    assert json.loads(json_path.read_text(encoding="utf-8"))["schema"] == "bharatos.hardware-report/v1"
    pdf_bytes = pdf_path.read_bytes()
    assert pdf_bytes.startswith(b"%PDF-1.4") and b"%%EOF" in pdf_bytes

    for sec in ("Overview", "Graphics", "Network", "Audio", "Storage", "Bluetooth", "Printers", "Firmware", "Diagnostics", "System Report"):
        txt = hw_main.format_section_text(payload, sec)
        assert txt.strip(), f"Empty UI section text for {sec}"


def test_packaging_icon_desktop_and_sync_script() -> None:
    assert (REPO_ROOT / "branding/icons/bharat-icons/scalable/apps/bharat-hardware.svg").is_file()
    desktop = (REPO_ROOT / "applications/desktop-entries/bharat-hardware.desktop").read_text(encoding="utf-8")
    assert "Exec=bharat-hardware" in desktop
    sync = (REPO_ROOT / "scripts/sync-apps-to-livebuild.sh").read_text(encoding="utf-8")
    assert "bharat-hardware" in sync
