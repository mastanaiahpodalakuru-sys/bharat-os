"""Security baseline & hygiene tests for BHARAT OS Phase 8."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))


FORBIDDEN_KEY_SUFFIXES = {".key", ".pem", ".p12", ".pfx", ".gpg", ".asc", ".sec"}


def test_no_private_keys_or_signing_secrets_in_repo() -> None:
    for path in REPO_ROOT.rglob("*"):
        if ".git" in path.parts or "cache" in path.parts or "chroot" in path.parts:
            continue
        if path.is_file() and path.suffix.lower() in FORBIDDEN_KEY_SUFFIXES:
            raise AssertionError(f"Secret/key extension file found inside repo: {path}")


def test_security_configs_and_hook_exist() -> None:
    required = [
        REPO_ROOT / "security" / "sysctl" / "99-bharatos-hardening.conf",
        REPO_ROOT / "security" / "audit" / "30-bharatos-security.rules",
        REPO_ROOT / "security" / "journald" / "99-bharatos-persistent.conf",
        REPO_ROOT / "security" / "apparmor" / "usr.bin.bharat-search-api",
        REPO_ROOT / "security" / "unattended-upgrades" / "51bharatos-unattended-upgrades",
        REPO_ROOT / "security" / "unattended-upgrades" / "20auto-upgrades",
        REPO_ROOT / "build" / "live-build" / "config" / "hooks" / "live" / "0200-bharatos-security.hook.chroot",
        REPO_ROOT / "documentation" / "RECOVERY.md",
    ]
    for p in required:
        assert p.is_file(), f"Missing Phase 8 file: {p}"


def test_security_hook_enforces_ufw_and_apparmor() -> None:
    hook = (
        REPO_ROOT
        / "build"
        / "live-build"
        / "config"
        / "hooks"
        / "live"
        / "0200-bharatos-security.hook.chroot"
    ).read_text(encoding="utf-8")
    assert "ufw default deny incoming" in hook
    assert "ufw default allow outgoing" in hook
    assert "systemctl enable apparmor.service" in hook
    assert "systemctl enable auditd.service" in hook


def test_sbom_generator_produces_valid_spdx(tmp_path: Path) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("generate_sbom", REPO_ROOT / "scripts" / "generate-sbom.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    manifest = tmp_path / "live-image-amd64.packages"
    manifest.write_text("linux-image-amd64\t6.12.121-1\nufw\t0.36.2-9\n", encoding="utf-8")
    fake_iso = tmp_path / "bharat.iso"
    fake_iso.write_bytes(b"BHARATOS")

    doc = mod.build_spdx_sbom(manifest, fake_iso)
    assert doc["spdxVersion"] == "SPDX-2.3"
    assert doc["packageCount"] == 2
    assert doc["isoArtifact"]["fileName"] == "bharat.iso"
    out = tmp_path / "sbom.json"
    out.write_text(json.dumps(doc), encoding="utf-8")
    assert out.is_file()
