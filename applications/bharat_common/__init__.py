"""Shared theme tokens, OS metadata, and safe command helpers for BHARAT OS applications."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


PALETTE = {
    "midnight_navy": "#0B132B",
    "deep_indigo": "#1C2541",
    "slate_navy": "#27345A",
    "border_navy": "#33416B",
    "saffron": "#FF9933",
    "saffron_hover": "#FFA84D",
    "indian_green": "#138808",
    "indian_green_bright": "#1EA83C",
    "ivory": "#F4F6F9",
    "muted_silver": "#A9B4C9",
    "warning_amber": "#F59E0B",
    "danger_crimson": "#DC2626",
}


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0


def run_cmd(args: Sequence[str], timeout: int = 15) -> CommandResult:
    """Execute a system command safely without shell=True."""
    if not args:
        return CommandResult(1, "", "Empty command")
    if shutil.which(args[0]) is None and not os.path.isabs(args[0]):
        return CommandResult(127, "", f"Command not found: {args[0]}")
    try:
        proc = subprocess.run(
            list(args),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return CommandResult(proc.returncode, proc.stdout.strip(), proc.stderr.strip())
    except subprocess.TimeoutExpired:
        return CommandResult(124, "", f"Command timed out after {timeout}s")
    except OSError as exc:
        return CommandResult(1, "", str(exc))


def read_os_release() -> dict[str, str]:
    """Read /etc/os-release (or /usr/lib/os-release) into a dict."""
    info: dict[str, str] = {}
    for candidate in (Path("/etc/os-release"), Path("/usr/lib/os-release")):
        if candidate.is_file():
            for line in candidate.read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                info[k] = v.strip().strip('"').strip("'")
            break
    if not info:
        info = {
            "NAME": "BHARAT OS",
            "PRETTY_NAME": f"BHARAT OS ({platform.system()} dev host)",
            "VERSION_ID": "1.0",
        }
    return info


def xdg_config_dir() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    cfg = base / "bharatos"
    cfg.mkdir(parents=True, exist_ok=True)
    return cfg


def load_json_config(filename: str, default: dict) -> dict:
    path = xdg_config_dir() / filename
    if not path.is_file():
        return dict(default)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else dict(default)
    except (OSError, json.JSONDecodeError):
        return dict(default)


def save_json_config(filename: str, data: dict) -> Path:
    path = xdg_config_dir() / filename
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
