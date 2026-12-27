"""Lightweight background listener for opt-in experimental 'Hey Bharat' wake word.

Defaults to OFF (`wake_enabled: false`) so room/fan noise never randomly auto-opens
the assistant. Uses true PocketSphinx KWS acoustic scoring + strict RMS gate +
clean mic lockfile handoff so the foreground Siri-style orb gets exclusive mic access.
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
    time.sleep(6)
    ve.ensure_assets()

    while not stop.is_set():
        # Default OFF to prevent false auto-opens from background noise
        cfg = load_json_config(VOICE_CFG_FILE, {"wake_enabled": False, "mic_permission": True})
        if (
            not cfg.get("wake_enabled", False)
            or not cfg.get("mic_permission", True)
            or _gui_running()
            or ve.MIC_LOCK_PATH.is_file()
        ):
            time.sleep(2.0)
            continue

        mic_ok, _ = ve.detect_microphone()
        if not mic_ok or not ve.has_offline_stt() or not ve.has_recorder():
            time.sleep(10.0)
            continue

        with tempfile.TemporaryDirectory(prefix="bharat-bgwake-") as tmp:
            wav = Path(tmp) / "bg.wav"
            ok, _ = ve.record_wav(wav, stop, max_seconds=2.2)
            if not ok or _gui_running():
                time.sleep(1.5)
                continue
            # Require solid speech energy (10%+ RMS) before running KWS
            if ve.compute_wav_rms_percent(wav) < 10.0:
                continue
            ok_s, heard = ve.transcribe_wav(wav, mode="wake")
            if not ok_s:
                continue
            # True KWS outputs ONLY the keyphrase when confidence exceeds threshold
            if "hey bharat" in heard and not _gui_running():
                # Ensure mic is completely released before launching foreground orb
                time.sleep(0.25)
                subprocess.Popen(
                    ["bharat-voice", "--auto-listen"],
                    start_new_session=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                time.sleep(5.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
