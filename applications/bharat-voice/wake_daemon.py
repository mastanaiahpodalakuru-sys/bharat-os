"""Lightweight background daemon listening for 'Hey Bharat' wake word.

Launches Bharat Voice Assistant GUI when triggered (and idles/skips if GUI is already open
or no microphone hardware is attached).
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from bharat_common import load_json_config  # noqa: E402
import voice_engine as ve  # noqa: E402

VOICE_CFG_FILE = "voice.json"


def _gui_running() -> bool:
    try:
        res = subprocess.run(
            ["pgrep", "-f", "/usr/lib/bharatos/bharat-voice/main.py"],
            capture_output=True,
            timeout=2,
            check=False,
        )
        return res.returncode == 0
    except Exception:
        return False


def main() -> int:
    stop = threading.Event()
    # Give PipeWire/WirePlumber a moment to finish starting after login
    time.sleep(5)
    ve.ensure_assets()

    while not stop.is_set():
        cfg = load_json_config(VOICE_CFG_FILE, {"wake_enabled": True, "mic_permission": True})
        if not cfg.get("wake_enabled", True) or not cfg.get("mic_permission", True) or _gui_running():
            time.sleep(2.0)
            continue

        mic_ok, _ = ve.detect_microphone()
        if not mic_ok or not ve.has_offline_stt() or not ve.has_recorder():
            time.sleep(10.0)
            continue

        with tempfile.TemporaryDirectory(prefix="bharat-bgwake-") as tmp:
            wav = Path(tmp) / "bg.wav"
            ok, _ = ve.record_wav(wav, stop, max_seconds=2.4)
            if not ok:
                time.sleep(2.0)
                continue
            if ve.compute_wav_rms_percent(wav) < 3.0:
                continue
            ok_s, heard = ve.transcribe_wav(wav, mode="wake")
            if not ok_s:
                continue
            matched, trailing = ve.is_wake_phrase(heard)
            if matched and not _gui_running():
                ve.play_chime()
                cmd = ["bharat-voice", "--command", trailing] if trailing else ["bharat-voice", "--auto-listen"]
                subprocess.Popen(
                    cmd,
                    start_new_session=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                time.sleep(4.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
