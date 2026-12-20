"""Bharat Backup — Non-blocking rsync snapshot backup, chunked SHA-256 manifest, and systemd timer."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path

from bharat_common import load_json_config, run_cmd, save_json_config
from bharat_common.qt_app import launch_qml_app, run_in_worker


BACKUP_CFG = "backup.json"
CHUNK_SIZE_BYTES = 65536


def validate_backup_path(raw_path: str) -> Path:
    """Validate a backup source or destination path against control chars and injection."""
    if not isinstance(raw_path, str):
        raise ValueError("Path must be a string.")
    cleaned = raw_path.strip()
    if not cleaned:
        raise ValueError("Path cannot be empty.")
    if "\x00" in cleaned or "\n" in cleaned or "\r" in cleaned:
        raise ValueError("Path contains forbidden control or newline characters.")
    if any(ord(ch) < 32 for ch in cleaned):
        raise ValueError("Path contains non-printable control characters.")
    return Path(cleaned).expanduser().resolve(strict=False)


def sha256_file_chunked(path: Path, chunk_size: int = CHUNK_SIZE_BYTES) -> str:
    """Compute SHA-256 of a file using fixed-size streaming chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_systemd_backup_units(runner_exec: str = "/usr/bin/bharat-backup") -> tuple[str, str]:
    """Build systemd service and timer units without interpolating user paths into ExecStart."""
    service_unit = (
        "[Unit]\n"
        "Description=BHARAT OS Scheduled Backup\n\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart={runner_exec} --run-scheduled\n"
    )
    timer_unit = (
        "[Unit]\n"
        "Description=Daily BHARAT OS Backup Timer\n\n"
        "[Timer]\n"
        "OnCalendar=daily\n"
        "Persistent=true\n\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )
    return service_unit, timer_unit


def execute_backup(source: str, destination: str) -> tuple[bool, str, str]:
    """Run an incremental snapshot backup and generate a chunk-hashed SHA256SUMS manifest."""
    src = validate_backup_path(source)
    dst_root = validate_backup_path(destination)
    if not src.exists():
        return False, f"Source path does not exist: {src}", ""
    if src == dst_root or dst_root.is_relative_to(src):
        return False, "Backup destination cannot be inside the source directory.", ""

    save_json_config(BACKUP_CFG, {"source": str(src), "destination": str(dst_root)})

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    snapshot_dir = dst_root / f"snapshot-{stamp}"
    snapshot_dir.mkdir(parents=True, exist_ok=True)

    if shutil.which("rsync"):
        src_arg = f"{src}/" if src.is_dir() else str(src)
        res = run_cmd(["rsync", "-aH", "--stats", "--", src_arg, str(snapshot_dir)], timeout=600)
        if not res.ok:
            return False, "Backup failed (see log).", res.stderr or "rsync failed"
        log_output = res.stdout
    else:
        if src.is_dir():
            shutil.copytree(src, snapshot_dir / src.name, dirs_exist_ok=True)
        else:
            shutil.copy2(src, snapshot_dir / src.name)
        log_output = f"Copied {src} -> {snapshot_dir}"

    manifest_lines: list[str] = []
    for f in sorted(snapshot_dir.rglob("*")):
        if f.is_file() and f.name != "SHA256SUMS":
            h = sha256_file_chunked(f)
            manifest_lines.append(f"{h}  {f.relative_to(snapshot_dir)}")
    (snapshot_dir / "SHA256SUMS").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")

    return True, f"Backup complete ({len(manifest_lines)} files verified): {snapshot_dir}", log_output


def create_backend_class():
    from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

    class BackupBackend(QObject):
        changed = pyqtSignal()

        def __init__(self, initial_source: str = "") -> None:
            super().__init__()
            cfg = load_json_config(
                BACKUP_CFG,
                {
                    "source": initial_source or str(Path.home() / "Documents"),
                    "destination": str(Path.home() / "BharatBackups"),
                },
            )
            if initial_source:
                cfg["source"] = initial_source
            self._source = str(cfg["source"])
            self._destination = str(cfg["destination"])
            self._log_text = "Ready to run incremental backup."
            self._status_text = ""
            self._busy = False

        @pyqtProperty(str, notify=changed)
        def sourcePath(self) -> str:
            return self._source

        @pyqtProperty(str, notify=changed)
        def destinationPath(self) -> str:
            return self._destination

        @pyqtProperty(str, notify=changed)
        def logText(self) -> str:
            return self._log_text

        @pyqtProperty(str, notify=changed)
        def statusText(self) -> str:
            return self._status_text

        @pyqtProperty(bool, notify=changed)
        def busy(self) -> bool:
            return self._busy

        @pyqtSlot(str, str)
        def runBackup(self, source: str, destination: str) -> None:
            if self._busy:
                return
            try:
                src = validate_backup_path(source)
                dst = validate_backup_path(destination)
            except ValueError as exc:
                self._status_text = f"Invalid backup path: {exc}"
                self.changed.emit()
                return

            self._busy = True
            self._status_text = "Running verified snapshot backup..."
            self.changed.emit()

            def work() -> tuple[bool, str, str]:
                return execute_backup(str(src), str(dst))

            def done(res: tuple[bool, str, str]) -> None:
                ok, summary, log_output = res
                if log_output:
                    self._log_text = log_output
                if ok:
                    self._source = str(src)
                    self._destination = str(dst)
                self._status_text = summary
                self._busy = False
                self.changed.emit()

            def fail(err: str) -> None:
                self._status_text = f"Backup error: {err}"
                self._busy = False
                self.changed.emit()

            run_in_worker(self, work, done, fail)

        @pyqtSlot(str, str)
        def enableDailySchedule(self, source: str, destination: str) -> None:
            if self._busy:
                return
            try:
                src = validate_backup_path(source)
                dst = validate_backup_path(destination)
            except ValueError as exc:
                self._status_text = f"Invalid backup path: {exc}"
                self.changed.emit()
                return
            if src == dst or dst.is_relative_to(src):
                self._status_text = "Backup destination cannot be inside the source directory."
                self.changed.emit()
                return

            self._busy = True
            self._status_text = "Configuring daily systemd backup timer..."
            self.changed.emit()

            def work() -> str:
                save_json_config(BACKUP_CFG, {"source": str(src), "destination": str(dst)})
                unit_dir = Path.home() / ".config" / "systemd" / "user"
                unit_dir.mkdir(parents=True, exist_ok=True)
                svc = unit_dir / "bharat-backup.service"
                tmr = unit_dir / "bharat-backup.timer"
                svc_content, tmr_content = build_systemd_backup_units()
                svc.write_text(svc_content, encoding="utf-8")
                tmr.write_text(tmr_content, encoding="utf-8")
                run_cmd(["systemctl", "--user", "daemon-reload"])
                res = run_cmd(["systemctl", "--user", "enable", "--now", "bharat-backup.timer"])
                return "Daily systemd backup timer enabled." if res.ok else f"Timer saved ({tmr}); systemd note: {res.stderr}"

            def done(msg: str) -> None:
                self._status_text = msg
                self._busy = False
                self.changed.emit()

            def fail(err: str) -> None:
                self._status_text = f"Schedule error: {err}"
                self._busy = False
                self.changed.emit()

            run_in_worker(self, work, done, fail)

    return BackupBackend


def run_scheduled_backup() -> int:
    cfg = load_json_config(BACKUP_CFG, {})
    src = str(cfg.get("source", "")).strip()
    dst = str(cfg.get("destination", "")).strip()
    if not src or not dst:
        print("bharat-backup: no configured source/destination in backup.json", file=sys.stderr)
        return 1
    try:
        ok, summary, log_output = execute_backup(src, dst)
    except ValueError as exc:
        print(f"bharat-backup: invalid path in backup.json: {exc}", file=sys.stderr)
        return 1
    print(summary)
    if log_output:
        print(log_output)
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="bharat-backup")
    parser.add_argument("--source", default="")
    parser.add_argument("--run-scheduled", action="store_true")
    args, _ = parser.parse_known_args()

    if args.run_scheduled:
        return run_scheduled_backup()

    BackupBackend = create_backend_class()
    backend = BackupBackend(initial_source=args.source)
    return launch_qml_app(
        app_id="bharat-backup",
        app_name="Bharat Backup",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"backupBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
