"""Sprint 1 Task 1 security regression tests (Bharat Search XSS, Bharat Backup, Bharat AI)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "applications"))


def _load_module(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# 1. Bharat Search DOM-XSS & URL Validation Tests
def test_bharat_search_web_ui_avoids_innerhtml_and_validates_urls() -> None:
    html = (REPO_ROOT / "applications" / "bharat-search" / "web" / "index.html").read_text(encoding="utf-8")
    assert ".innerHTML" not in html, "Unsafe innerHTML usage must not be present in Bharat Search UI"
    assert "textContent" in html
    assert "sanitizeHttpUrl" in html
    assert 'parsed.protocol === "https:" || parsed.protocol === "http:"' in html


# 2. Bharat Backup Path Validation, Safe Systemd Units & Chunked SHA-256 Tests
def test_bharat_backup_path_validation() -> None:
    backup = _load_module("applications/bharat-backup/main.py", "bharat_backup_mod")

    # Valid paths with spaces, quotes, and Indian scripts must work
    p_space = backup.validate_backup_path("/tmp/My Documents/భారత్ Backup")
    assert str(p_space).endswith("Backup")
    p_quote = backup.validate_backup_path('/tmp/Folder "A"')
    assert '"' in str(p_quote)

    # Control / injection characters must be rejected
    for bad in ("", "   ", "/tmp/bad\nExecStart=/bin/sh", "/tmp/bad\rpath", "/tmp/bad\x00null"):
        with pytest.raises(ValueError):
            backup.validate_backup_path(bad)


def test_bharat_backup_systemd_unit_never_interpolates_user_paths() -> None:
    backup = _load_module("applications/bharat-backup/main.py", "bharat_backup_mod")
    svc, tmr = backup.build_systemd_backup_units()
    assert "ExecStart=/usr/bin/bharat-backup --run-scheduled" in svc
    assert "{source}" not in svc
    assert "{destination}" not in svc
    assert "OnCalendar=daily" in tmr


def test_bharat_backup_chunked_sha256_matches_multi_chunk_file(tmp_path: Path) -> None:
    backup = _load_module("applications/bharat-backup/main.py", "bharat_backup_mod")
    payload = b"BHARATOS-CHUNK-" * 20000  # ~300 KB (> 4 * 64 KB chunks)
    target = tmp_path / "large.bin"
    target.write_bytes(payload)

    expected = hashlib.sha256(payload).hexdigest()
    assert backup.sha256_file_chunked(target, chunk_size=65536) == expected


def test_bharat_backup_execute_with_spaces_quotes_and_self_nesting_guard(tmp_path: Path, monkeypatch) -> None:
    backup = _load_module("applications/bharat-backup/main.py", "bharat_backup_mod")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))

    src = tmp_path / 'My "భారత్" Docs'
    src.mkdir(parents=True, exist_ok=True)
    sample = src / "report 2026.bin"
    payload = b"BHARATOS-E2E-" * 6000
    sample.write_bytes(payload)

    dst = tmp_path / "Bharat Backups"
    ok, summary, _ = backup.execute_backup(str(src), str(dst))
    assert ok, f"Backup failed: {summary}"

    snapshots = list(dst.glob("snapshot-*"))
    assert len(snapshots) == 1
    manifest = (snapshots[0] / "SHA256SUMS").read_text(encoding="utf-8")
    expected_hash = hashlib.sha256(payload).hexdigest()
    assert expected_hash in manifest
    assert "SHA256SUMS" not in manifest

    # Self-nesting must be rejected
    nested_ok, nested_msg, _ = backup.execute_backup(str(src), str(src / "nested"))
    assert not nested_ok
    assert "inside the source" in nested_msg


# 3. Bharat AI Endpoint HTTPS Enforcement & Plaintext Key Elimination Tests
def test_bharat_ai_endpoint_https_and_localhost_policy() -> None:
    ai = _load_module("applications/bharat-ai/main.py", "bharat_ai_mod")

    # Allowed endpoints
    assert ai.validate_ai_endpoint("http://127.0.0.1:11434/api/generate").startswith("http://127.0.0.1")
    assert ai.validate_ai_endpoint("http://localhost:11434/api/generate").startswith("http://localhost")
    assert ai.validate_ai_endpoint("https://api.example.in/v1/chat/completions").startswith("https://")

    # Rejected insecure/invalid endpoints
    for bad in (
        "",
        "http://api.example.com/v1/chat",
        "http://192.168.1.50:11434/api/generate",
        "ftp://example.com/model",
        "file:///etc/passwd",
        "https://user:pass@api.example.com/v1",
    ):
        with pytest.raises(ValueError):
            ai.validate_ai_endpoint(bad)


def test_bharat_ai_never_writes_plaintext_api_key_and_migrates_legacy(tmp_path: Path, monkeypatch) -> None:
    ai = _load_module("applications/bharat-ai/main.py", "bharat_ai_mod")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))

    cfg_dir = tmp_path / "bharatos"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg_file = cfg_dir / "ai.json"
    cfg_file.write_text(
        json.dumps(
            {
                "mode": "openai_compat",
                "endpoint": "https://api.example.in/v1/chat/completions",
                "model": "llama3.2",
                "api_key": "sk-legacy-plaintext-secret",
            }
        ),
        encoding="utf-8",
    )

    class DummySecretStore(ai.SecretKeyStore):
        def __init__(self) -> None:
            super().__init__()
            self.stored: dict[str, str] = {}

        def set_key(self, api_key: str) -> tuple[bool, str]:
            self.stored["key"] = api_key
            return True, "stored"

        def get_key(self) -> str:
            return self.stored.get("key", "")

    store = DummySecretStore()
    sanitized = ai.load_sanitized_ai_config(store)
    assert "api_key" not in sanitized
    assert store.get_key() == "sk-legacy-plaintext-secret"

    on_disk = json.loads(cfg_file.read_text(encoding="utf-8"))
    assert "api_key" not in on_disk
    assert "sk-legacy-plaintext-secret" not in cfg_file.read_text(encoding="utf-8")
