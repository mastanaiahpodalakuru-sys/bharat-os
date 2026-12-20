"""Sprint 1 Task 2 performance & UI responsiveness regression tests."""

from __future__ import annotations

import importlib.util
import sys
import threading
import time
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


WORKER_APPS = [
    "applications/bharat-ai/main.py",
    "applications/bharat-updates/main.py",
    "applications/bharat-search/desktop_app/main.py",
    "applications/bharat-appstore/main.py",
    "applications/bharat-settings/main.py",
    "applications/bharat-security/main.py",
    "applications/bharat-languages/main.py",
    "applications/bharat-monitor/main.py",
    "applications/bharat-backup/main.py",
]


def test_all_async_apps_use_qt_worker_helper_and_no_raw_threads() -> None:
    for rel in WORKER_APPS:
        src = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "run_in_worker" in src, f"{rel} must offload blocking work via run_in_worker"
        assert "threading.Thread" not in src, f"{rel} must not use raw threading.Thread for Qt updates"


def test_search_desktop_execute_provider_search() -> None:
    mod = _load_module("applications/bharat-search/desktop_app/main.py", "bharat_search_desktop_mod")
    disclosure, text = mod.execute_provider_search("DigiLocker", "government", "en-IN")
    assert "Curated" in disclosure
    assert "digilocker.gov.in" in text


def test_startup_init_does_not_block_with_subprocess_probes(monkeypatch) -> None:
    pytest.importorskip("PyQt6.QtCore")
    from PyQt6.QtCore import QCoreApplication

    app = QCoreApplication.instance() or QCoreApplication([])
    assert app is not None

    calls: list[list[str]] = []

    def fail_if_called(args, timeout=15):
        calls.append(list(args))
        raise AssertionError(f"Synchronous probe {args} ran during __init__")

    import bharat_common

    monkeypatch.setattr(bharat_common, "run_cmd", fail_if_called)

    for rel, mod_name in (
        ("applications/bharat-updates/main.py", "u_mod"),
        ("applications/bharat-settings/main.py", "s_mod"),
        ("applications/bharat-security/main.py", "sec_mod"),
        ("applications/bharat-languages/main.py", "l_mod"),
        ("applications/bharat-monitor/main.py", "m_mod"),
        ("applications/bharat-appstore/main.py", "a_mod"),
    ):
        mod = _load_module(rel, mod_name)
        backend_cls = mod.create_backend_class()
        t0 = time.monotonic()
        _instance = backend_cls(defer_probe=False)
        elapsed_ms = (time.monotonic() - t0) * 1000.0
        assert elapsed_ms < 200.0, f"{rel} __init__ took {elapsed_ms:.1f}ms"
        assert calls == [], f"{rel} executed subprocesses during __init__: {calls}"


def test_qthread_worker_dispatches_on_owner_thread() -> None:
    pytest.importorskip("PyQt6.QtCore")
    from PyQt6.QtCore import QCoreApplication, QEventLoop, QObject, QTimer

    from bharat_common.qt_app import run_in_worker

    app = QCoreApplication.instance() or QCoreApplication([])
    main_tid = threading.get_ident()
    owner = QObject()
    loop = QEventLoop()
    observed: dict[str, object] = {}

    def work() -> int:
        observed["worker_tid"] = threading.get_ident()
        time.sleep(0.05)
        return 42

    def on_success(val: int) -> None:
        observed["callback_tid"] = threading.get_ident()
        observed["value"] = val
        loop.quit()

    t0 = time.monotonic()
    thread = run_in_worker(owner, work, on_success)
    dispatch_ms = (time.monotonic() - t0) * 1000.0
    QTimer.singleShot(3000, loop.quit)
    loop.exec()
    assert thread.wait(2000), "QThread did not terminate cleanly"
    app.processEvents()

    assert dispatch_ms < 50.0, f"run_in_worker blocked caller thread ({dispatch_ms:.1f}ms)"
    assert observed.get("value") == 42
    assert observed.get("worker_tid") != main_tid
    assert observed.get("callback_tid") == main_tid
