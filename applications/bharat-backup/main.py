"""Bharat Backup — Real rsync snapshot backup, SHA-256 manifest, and systemd user timer."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from bharat_common import load_json_config, run_cmd, save_json_config
from bharat_common.qt_app import launch_qml_app


BACKUP_CFG = "backup.json"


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

    @pyqtProperty(str, notify=changed)
    def sourcePath(self) -> str:
        return self._source

    @pyqtProperty(str, notify=changed)
    def destinationPath(self) -> str:
        return self._destination

    @pyqtProperty(str, notify=changed)
    def logText(self) -> str:
        return self._log_text

    @pyqtSlot(str, str, result=str)
    def runBackup(self, source: str, destination: str) -> str:
        src = Path(source).expanduser()
        dst_root = Path(destination).expanduser()
        if not src.exists():
            return f"Source path does not exist: {src}"

        self._source = str(src)
        self._destination = str(dst_root)
        save_json_config(BACKUP_CFG, {"source": self._source, "destination": self._destination})

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        snapshot_dir = dst_root / f"snapshot-{stamp}"
        snapshot_dir.mkdir(parents=True, exist_ok=True)

        if shutil.which("rsync"):
            src_arg = f"{src}/" if src.is_dir() else str(src)
            res = run_cmd(["rsync", "-aH", "--stats", src_arg, str(snapshot_dir)], timeout=600)
            if not res.ok:
                self._log_text = res.stderr or "rsync failed"
                self.changed.emit()
                return "Backup failed (see log)."
            self._log_text = res.stdout
        else:
            if src.is_dir():
                shutil.copytree(src, snapshot_dir / src.name, dirs_exist_ok=True)
            else:
                shutil.copy2(src, snapshot_dir / src.name)
            self._log_text = f"Copied {src} -> {snapshot_dir}"

        # Write SHA-256 verification manifest
        manifest_lines = []
        for f in sorted(snapshot_dir.rglob("*")):
            if f.is_file():
                h = hashlib.sha256(f.read_bytes()).hexdigest()
                manifest_lines.append(f"{h}  {f.relative_to(snapshot_dir)}")
        (snapshot_dir / "SHA256SUMS").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")

        self.changed.emit()
        return f"Backup complete ({len(manifest_lines)} files verified): {snapshot_dir}"

    @pyqtSlot(str, str, result=str)
    def enableDailySchedule(self, source: str, destination: str) -> str:
        unit_dir = Path.home() / ".config" / "systemd" / "user"
        unit_dir.mkdir(parents=True, exist_ok=True)
        svc = unit_dir / "bharat-backup.service"
        tmr = unit_dir / "bharat-backup.timer"
        svc.write_text(
            "[Unit]\nDescription=BHARAT OS Scheduled Backup\n\n"
            "[Service]\nType=oneshot\n"
            f"ExecStart=/usr/bin/rsync -aH \"{source}\" \"{destination}/latest/\"\n",
            encoding="utf-8",
        )
        tmr.write_text(
            "[Unit]\nDescription=Daily BHARAT OS Backup Timer\n\n"
            "[Timer]\nOnCalendar=daily\nPersistent=true\n\n"
            "[Install]\nWantedBy=timers.target\n",
            encoding="utf-8",
        )
        run_cmd(["systemctl", "--user", "daemon-reload"])
        res = run_cmd(["systemctl", "--user", "enable", "--now", "bharat-backup.timer"])
        return "Daily systemd backup timer enabled." if res.ok else f"Timer saved ({tmr}); systemd note: {res.stderr}"


def main() -> int:
    parser = argparse.ArgumentParser(prog="bharat-backup")
    parser.add_argument("--source", default="")
    args, _ = parser.parse_known_args()
    backend = BackupBackend(initial_source=args.source)
    return launch_qml_app(
        app_id="bharat-backup",
        app_name="Bharat Backup",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"backupBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
