"""Bharat File Manager Integration — Real Dolphin ServiceMenu CLI actions."""

from __future__ import annotations

import argparse
import hashlib
import os
import stat
import subprocess
import sys
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_file(path: Path) -> str:
    st = path.stat()
    mode = stat.filemode(st.st_mode)
    lines = [
        f"Path: {path}",
        f"Size: {st.st_size} bytes",
        f"Permissions: {mode} ({oct(stat.S_IMODE(st.st_mode))})",
        f"UID/GID: {st.st_uid}:{st.st_gid}",
    ]
    if path.is_file():
        lines.append(f"SHA-256: {sha256_file(path)}")
    return "\n".join(lines)


def notify_desktop(title: str, body: str) -> None:
    try:
        subprocess.run(["notify-send", "-i", "bharat-security", title, body], check=False)
    except OSError:
        pass
    print(f"{title}\n{body}")


def main() -> int:
    parser = argparse.ArgumentParser(prog="bharat-file-action")
    parser.add_argument("action", choices=["sha256", "inspect", "backup"])
    parser.add_argument("target", type=Path)
    args = parser.parse_args()

    if not args.target.exists():
        print(f"Error: target not found: {args.target}", file=sys.stderr)
        return 1

    if args.action == "sha256":
        if not args.target.is_file():
            notify_desktop("Bharat File Check", "SHA-256 requires a regular file.")
            return 1
        digest = sha256_file(args.target)
        out_file = Path(f"{args.target}.sha256")
        out_file.write_text(f"{digest}  {args.target.name}\n", encoding="utf-8")
        notify_desktop("SHA-256 Verified & Saved", f"{args.target.name}\n{digest}")
        return 0

    if args.action == "inspect":
        report = inspect_file(args.target)
        notify_desktop("Bharat File Security Inspection", report)
        return 0

    if args.action == "backup":
        try:
            subprocess.Popen(["bharat-backup", "--source", str(args.target)], start_new_session=True)
            return 0
        except OSError as exc:
            print(f"Could not launch bharat-backup: {exc}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
