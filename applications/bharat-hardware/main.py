"""BHARAT Hardware & Driver Center — PyQt6/QML backend bridge & entrypoint."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Support both installed (/usr/lib/bharatos/bharat-hardware) and repo execution
_THIS_DIR = Path(__file__).resolve().parent
_PARENT_DIR = _THIS_DIR.parent
if str(_PARENT_DIR) not in sys.path:
    sys.path.insert(0, str(_PARENT_DIR))
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from bharat_common.qt_app import launch_qml_app, run_in_worker  # noqa: E402

import detector  # noqa: E402
import diagnostics  # noqa: E402
import firmware  # noqa: E402
import graphics  # noqa: E402
import network  # noqa: E402
import peripherals  # noqa: E402
import report  # noqa: E402


def collect_full_snapshot() -> dict:
    """Collect a complete, sanitized read-only hardware snapshot."""
    inv = detector.detect_hardware()
    gpus = graphics.detect_graphics(inv.pci_devices)
    net = network.detect_network(inv.pci_devices, inv.usb_devices)
    periph = peripherals.detect_peripherals(inv.pci_devices, inv.usb_devices)
    fw = firmware.detect_firmware()
    diag = diagnostics.collect_diagnostics(inv)
    return report.build_report_payload(
        inventory=inv.to_dict(),
        graphics=[g.to_dict() for g in gpus],
        network=net.to_dict(),
        peripherals=periph.to_dict(),
        firmware=fw.to_dict(),
        diagnostics=diag.to_dict(),
    )


def format_section_text(payload: dict, section: str) -> str:
    """Format a human-readable summary for any of the 10 Hardware Center sections."""
    inv = payload.get("inventory", {})
    cpu = inv.get("cpu", {})
    mem = inv.get("memory", {})
    gpus = payload.get("graphics", [])
    net = payload.get("network", {})
    periph = payload.get("peripherals", {})
    fw = payload.get("firmware", {})
    diag = payload.get("diagnostics", {})
    summary = payload.get("summary", {})

    if section == "Overview":
        tot_gib = round(mem.get("total_bytes", 0) / (1024 ** 3), 2)
        return "\n".join([
            f"System: {inv.get('os_name', 'BHARAT OS 1.0')}  ·  Kernel: {inv.get('kernel', '')}",
            f"Host: {inv.get('hostname', '')}  ·  Vendor: {inv.get('dmi_vendor') or 'Unknown'} {inv.get('dmi_product', '')}",
            f"CPU: {cpu.get('model', 'Unknown')} ({cpu.get('cores', 0)} cores / {cpu.get('threads', 0)} threads)",
            f"Memory: {tot_gib} GiB total ({mem.get('used_percent', 0.0)}% used)",
            f"GPUs: {summary.get('gpu_count', 0)}  ·  Storage: {summary.get('storage_count', 0)}  ·  Network: {summary.get('network_adapter_count', 0)}",
            f"Printers: {summary.get('printer_count', 0)}  ·  Firmware Updates: {summary.get('firmware_updates_available', 0)}  ·  Warnings: {summary.get('warning_count', 0)}",
        ])
    if section == "Graphics":
        if not gpus:
            return "No graphics controllers detected."
        lines = []
        for g in gpus:
            lines.extend([
                f"GPU: {g.get('vendor')} — {g.get('model')}",
                f"  Slot: {g.get('slot')}  |  Active Driver: {g.get('active_driver')}  |  Version: {g.get('driver_version')}",
                f"  Loaded: {g.get('module_loaded')}  |  Acceleration: {g.get('acceleration')}",
                f"  Status: {g.get('status')}",
                f"  Secure Boot: {g.get('secure_boot_note')}",
            ])
            if g.get("warning"):
                lines.append(f"  Warning: {g['warning']}")
            if g.get("install_command"):
                lines.append(f"  Optional Install (requires confirmation): {g['install_command']}")
            lines.append("")
        return "\n".join(lines).strip()
    if section == "Network":
        lines = [f"NetworkManager: {net.get('nm_state')}  |  Connectivity: {net.get('connectivity')}"]
        for a in net.get("adapters", []):
            lines.append(f"[{a.get('kind').upper()}] {a.get('model')} — Driver: {a.get('driver')} | FW: {a.get('firmware_status')} | Status: {a.get('status')}")
            if a.get("troubleshooting"):
                lines.append(f"   Tip: {a['troubleshooting']}")
        lines.append("\n(Wi-Fi passwords and credentials are never read or displayed.)")
        return "\n".join(lines)
    if section == "Audio":
        lines = [f"Audio Server: {periph.get('audio_server')}"]
        for d in periph.get("audio_devices", []):
            lines.append(f"Controller: {d.get('name')} — Driver: {d.get('driver')} ({d.get('status')})")
        lines.append(f"Speakers / Outputs: {len(periph.get('speakers', []))}")
        lines.append(f"Microphones / Inputs: {len(periph.get('microphones', []))}")
        return "\n".join(lines)
    if section == "Storage":
        items = inv.get("storage", [])
        if not items:
            return "No storage devices detected."
        return "\n".join(
            f"/dev/{d.get('name')}  {d.get('size')}  [{d.get('transport') or d.get('device_type')}]  {d.get('model')}  — Health: {d.get('health')}"
            for d in items
        )
    if section == "Bluetooth":
        bts = net.get("bluetooth", [])
        if not bts:
            return "No Bluetooth adapters detected on USB."
        return "\n".join(f"{b.get('name')} ({b.get('source')}) — {b.get('status')} / {b.get('powered')}" for b in bts)
    if section == "Printers":
        lines = [f"CUPS Status: {periph.get('cups_status')}"]
        for p in periph.get("printers", []):
            dmark = " [Default]" if p.get("is_default") else ""
            lines.append(f"Printer: {p.get('name')}{dmark} — {p.get('status')}")
        scanners = periph.get("scanners", [])
        lines.append(f"Scanners detected: {len(scanners)}")
        for s in scanners:
            lines.append(f"  {s}")
        return "\n".join(lines)
    if section == "Firmware":
        lines = [
            f"fwupd Available: {fw.get('fwupd_available')}  |  Updates Available: {fw.get('updates_available', 0)}",
            f"Recovery Notice: {fw.get('recovery_note')}",
        ]
        for d in fw.get("devices", []):
            lines.append(f"- {d.get('name')} ({d.get('vendor')}) v{d.get('current_version')} — {d.get('status')}")
        for w in fw.get("warnings", []):
            lines.append(f"! {w}")
        return "\n".join(lines)
    if section == "Diagnostics":
        lines = [
            f"CPU Load (1m): {diag.get('cpu_load_1m')}",
            f"Memory Used: {diag.get('memory_used_percent')}%",
        ]
        for t in diag.get("thermals", []):
            lines.append(f"Thermal ({t.get('label')}): {t.get('celsius')} °C")
        for b in diag.get("batteries", []):
            lines.append(f"Battery ({b.get('name')}): {b.get('capacity_percent')}% ({b.get('status')}) — {b.get('health')}")
        if diag.get("warnings"):
            lines.append("\nWarnings:")
            for w in diag["warnings"]:
                lines.append(f"  ! {w}")
        return "\n".join(lines)
    if section == "System Report":
        return (
            "Export a sanitized Enterprise Hardware Report (JSON or PDF).\n"
            "No Wi-Fi passwords, tokens, or credentials are included.\n\n"
            f"Schema: {payload.get('schema')}\n"
            f"Generated: {payload.get('generated_at')}\n"
            f"Warnings: {summary.get('warning_count', 0)}"
        )
    return json.dumps(summary, indent=2)


def create_backend_class():
    from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

    class HardwareBackend(QObject):
        updated = pyqtSignal()

        def __init__(self, defer_probe: bool = True) -> None:
            super().__init__()
            self._payload: dict = {}
            self._section = "Overview"
            self._status_text = "Ready"
            self._detail_text = "Scanning hardware..."
            self._refreshing = False
            self._export_msg = ""
            if defer_probe:
                QTimer.singleShot(0, self.refresh)

        @pyqtProperty(str, notify=updated)
        def currentSection(self) -> str:
            return self._section

        @pyqtProperty(str, notify=updated)
        def detailText(self) -> str:
            return self._detail_text

        @pyqtProperty(str, notify=updated)
        def statusText(self) -> str:
            return self._status_text

        @pyqtProperty(str, notify=updated)
        def exportMessage(self) -> str:
            return self._export_msg

        @pyqtSlot(str)
        def selectSection(self, section: str) -> None:
            self._section = section
            if self._payload:
                self._detail_text = format_section_text(self._payload, section)
            self.updated.emit()

        @pyqtSlot()
        def refresh(self) -> None:
            if self._refreshing:
                return
            self._refreshing = True
            self._status_text = "Scanning hardware..."
            self.updated.emit()

            def work() -> dict:
                return collect_full_snapshot()

            def done(res: dict) -> None:
                self._payload = res
                self._detail_text = format_section_text(res, self._section)
                wc = res.get("summary", {}).get("warning_count", 0)
                self._status_text = f"Scan complete · {wc} warning(s)"
                self._refreshing = False
                self.updated.emit()

            def fail(err: str) -> None:
                self._status_text = f"Scan error: {err}"
                self._refreshing = False
                self.updated.emit()

            run_in_worker(self, work, done, fail)

        @pyqtSlot(str)
        def exportReport(self, fmt: str) -> None:
            if not self._payload:
                self._export_msg = "Wait for initial hardware scan to complete."
                self.updated.emit()
                return
            out_dir = Path.home() / "Documents"
            stamp = "bharat-hardware-report"
            if fmt.lower() == "pdf":
                path = report.export_pdf_report(self._payload, out_dir / f"{stamp}.pdf")
            else:
                path = report.export_json_report(self._payload, out_dir / f"{stamp}.json")
            self._export_msg = f"Exported: {path}"
            self.updated.emit()

    return HardwareBackend


def main() -> int:
    HardwareBackend = create_backend_class()
    backend = HardwareBackend()
    return launch_qml_app(
        app_id="bharat-hardware",
        app_name="Bharat Hardware & Driver Center",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"hwBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
