#!/usr/bin/env python3
"""Generate an SPDX-2.3 JSON Software Bill of Materials (SBOM) for BHARAT OS."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def parse_dpkg_manifest(manifest_path: Path) -> list[dict[str, str]]:
    """Parse Debian live-build .packages manifest (<pkg>\t<ver> or <pkg> <ver>)."""
    packages: list[dict[str, str]] = []
    if not manifest_path.is_file():
        return packages
    for raw_line in manifest_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) >= 2:
            packages.append(
                {
                    "SPDXID": f"SPDXRef-Package-{len(packages) + 1}",
                    "name": parts[0],
                    "versionInfo": parts[1],
                    "downloadLocation": "NOASSERTION",
                    "filesAnalyzed": False,
                }
            )
    return packages


def build_spdx_sbom(manifest_path: Path, iso_path: Path | None = None) -> dict[str, object]:
    packages = parse_dpkg_manifest(manifest_path)
    doc: dict[str, object] = {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": "BHARAT OS 1.0 Software Bill of Materials",
        "documentNamespace": "https://bharatos.local/spdx/bharat-os-1.0",
        "creationInfo": {
            "created": datetime.now(timezone.utc).isoformat(),
            "creators": [
                "Organization: Ganadhipa M.S Softwares Technologies Pvt Ltd",
                "Tool: bharat-generate-sbom-1.0",
            ],
        },
        "packageCount": len(packages),
        "packages": packages,
    }
    if iso_path and iso_path.is_file():
        h = hashlib.sha256()
        with iso_path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1048576), b""):
                h.update(chunk)
        doc["isoArtifact"] = {
            "fileName": iso_path.name,
            "sha256": h.hexdigest(),
            "sizeBytes": iso_path.stat().st_size,
        }
    return doc


def main() -> int:
    parser = argparse.ArgumentParser(prog="generate-sbom")
    parser.add_argument("--manifest", type=Path, required=True, help="Path to live-image .packages file")
    parser.add_argument("--iso", type=Path, default=None, help="Optional path to built .iso file")
    parser.add_argument("--output", type=Path, required=True, help="Output SPDX JSON path")
    args = parser.parse_args()

    sbom = build_spdx_sbom(args.manifest, args.iso)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(sbom, indent=2) + "\n", encoding="utf-8")
    print(f"[sbom] Generated SPDX-2.3 SBOM ({sbom['packageCount']} packages): {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
