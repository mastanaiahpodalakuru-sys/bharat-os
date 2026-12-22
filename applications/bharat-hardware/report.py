"""Module 8: Enterprise Hardware Report generator (JSON & dependency-free PDF).

Security rule: Redacts credentials and excludes Wi-Fi passwords/tokens.
"""

from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path
from typing import Any

try:
    from .network import redact_secrets
except ImportError:
    from network import redact_secrets


def _sanitize_obj(obj: Any) -> Any:
    if isinstance(obj, str):
        return redact_secrets(obj)
    if isinstance(obj, list):
        return [_sanitize_obj(item) for item in obj]
    if isinstance(obj, dict):
        return {k: _sanitize_obj(v) for k, v in obj.items()}
    return obj


def build_report_payload(
    inventory: dict,
    graphics: list[dict],
    network: dict,
    peripherals: dict,
    firmware: dict,
    diagnostics: dict,
) -> dict:
    """Assemble a sanitized enterprise hardware inventory report."""
    warnings: list[str] = []
    for src in (
        inventory.get("warnings", []),
        network.get("warnings", []),
        peripherals.get("warnings", []),
        firmware.get("warnings", []),
        diagnostics.get("warnings", []),
    ):
        warnings.extend(redact_secrets(str(w)) for w in src)
    for g in graphics:
        if g.get("warning"):
            warnings.append(redact_secrets(str(g["warning"])))

    return _sanitize_obj(
        {
            "schema": "bharatos.hardware-report/v1",
            "generated_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            "vendor": "Ganadhipa M.S Softwares Technologies Pvt Ltd",
            "product": "BHARAT OS 1.0",
            "inventory": inventory,
            "graphics": graphics,
            "network": network,
            "peripherals": peripherals,
            "firmware": firmware,
            "diagnostics": diagnostics,
            "summary": {
                "gpu_count": len(graphics),
                "storage_count": len(inventory.get("storage", [])),
                "network_adapter_count": len(network.get("adapters", [])),
                "printer_count": len(peripherals.get("printers", [])),
                "firmware_updates_available": firmware.get("updates_available", 0),
                "warning_count": len(warnings),
                "warnings": warnings,
                "credentials_included": False,
            },
        }
    )


def export_json_report(payload: dict, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output_path


def _pdf_escape(text: str) -> str:
    safe = text.encode("latin-1", "replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def export_pdf_report(payload: dict, output_path: Path) -> Path:
    """Export a clean, valid single-page PDF summary without external dependencies."""
    inv = payload.get("inventory", {})
    cpu = inv.get("cpu", {})
    mem = inv.get("memory", {})
    summary = payload.get("summary", {})
    total_gib = round(mem.get("total_bytes", 0) / (1024 ** 3), 2)

    lines = [
        "BHARAT OS 1.0 — Enterprise Hardware & Driver Report",
        "Ganadhipa M.S Softwares Technologies Pvt Ltd",
        f"Generated: {payload.get('generated_at', '')}",
        f"Host: {inv.get('hostname', '')}  |  OS: {inv.get('os_name', '')}  |  Kernel: {inv.get('kernel', '')}",
        "-" * 74,
        f"CPU: {cpu.get('model', 'Unknown')} ({cpu.get('cores', 0)} cores / {cpu.get('threads', 0)} threads)",
        f"Memory: {total_gib} GiB total ({mem.get('used_percent', 0.0)}% used)",
        f"GPUs detected: {summary.get('gpu_count', 0)}",
    ]
    for g in payload.get("graphics", [])[:5]:
        lines.append(f"  - {g.get('vendor', '')} {g.get('model', '')} [driver: {g.get('active_driver', 'none')}]")
    lines.append(f"Storage devices: {summary.get('storage_count', 0)}")
    for d in inv.get("storage", [])[:5]:
        lines.append(f"  - /dev/{d.get('name', '')} {d.get('size', '')} {d.get('model', '')} ({d.get('health', '')})")
    lines.append(f"Network adapters: {summary.get('network_adapter_count', 0)} (credentials redacted)")
    for n in payload.get("network", {}).get("adapters", [])[:5]:
        lines.append(f"  - [{n.get('kind', '')}] {n.get('model', '')} [driver: {n.get('driver', 'none')}]")
    lines.append(f"Printers: {summary.get('printer_count', 0)}  |  Firmware updates: {summary.get('firmware_updates_available', 0)}")
    lines.append(f"Warnings: {summary.get('warning_count', 0)}")
    for w in summary.get("warnings", [])[:8]:
        lines.append(f"  ! {w[:88]}")

    text_ops = ["BT", "/F1 10 Tf", "40 755 Td", "15 TL"]
    for i, line in enumerate(lines):
        escaped = _pdf_escape(line)
        if i == 0:
            text_ops.append(f"({escaped}) Tj")
        else:
            text_ops.append(f"T* ({escaped}) Tj")
    text_ops.append("ET")
    stream = "\n".join(text_ops).encode("latin-1", "replace")

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        f"5 0 obj << /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream endobj\n",
    ]

    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(bytes(buf))
    return output_path
