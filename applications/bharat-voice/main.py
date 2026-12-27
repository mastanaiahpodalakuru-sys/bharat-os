"""Bharat Voice Assistant — Offline Voice Commands (PocketSphinx) + Speech Output (eSpeak NG).

Works 100% offline out-of-the-box on BHARAT OS using:
  - Audio capture: pw-record (PipeWire) with ALSA arecord fallback
  - Offline STT:   pocketsphinx_continuous + pocketsphinx-en-us (English commands)
  - Offline TTS:   espeak-ng (English + 10 Indian languages)
  - Volume:        wpctl (WirePlumber) with pactl fallback
  - AI fallback:   optional local Ollama / HTTPS endpoint configured in Bharat AI
"""

from __future__ import annotations

import datetime
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from bharat_common import load_json_config, read_os_release, save_json_config
from bharat_common.qt_app import launch_qml_app, run_in_worker

VOICE_CFG_FILE = "voice.json"
DEFAULT_VOICE_CFG = {
    "tts_enabled": True,
    "voice_lang": "en",
}

VOICE_LANGS = [
    {"code": "en", "label": "English (India)"},
    {"code": "hi", "label": "Hindi (हिन्दी)"},
    {"code": "te", "label": "Telugu (తెలుగు)"},
    {"code": "ta", "label": "Tamil (தமிழ்)"},
    {"code": "kn", "label": "Kannada (ಕನ್ನಡ)"},
    {"code": "ml", "label": "Malayalam (മലയാളം)"},
    {"code": "bn", "label": "Bengali (বাংলা)"},
    {"code": "mr", "label": "Marathi (मराठी)"},
    {"code": "gu", "label": "Gujarati (ગુજરાતી)"},
    {"code": "pa", "label": "Punjabi (ਪੰਜਾਬੀ)"},
    {"code": "ur", "label": "Urdu (اردو)"},
]

PS_MODEL_DIR = Path("/usr/share/pocketsphinx/model/en-us")
PS_HMM = PS_MODEL_DIR / "en-us"
PS_LM = PS_MODEL_DIR / "en-us.lm.bin"
PS_DICT = PS_MODEL_DIR / "cmudict-en-us.dict"

APP_ROUTES: list[tuple[tuple[str, ...], str, list[str]]] = [
    (("bharat pc", "this pc", "my computer", "computer", "drives"), "Bharat PC", ["bharat-pc"]),
    (("wastebin", "trash", "recycle bin"), "Wastebin", ["dolphin", "trash:/"]),
    (("file manager", "open files", "files", "explorer", "folders"), "Files (Dolphin)", ["dolphin"]),
    (("browser", "firefox", "internet", "web"), "Firefox", ["firefox-esr"]),
    (("settings", "control panel", "preferences"), "Bharat Settings", ["bharat-settings"]),
    (("app store", "software", "store"), "Bharat App Store", ["bharat-appstore"]),
    (("terminal", "konsole", "command line", "shell"), "Terminal (Konsole)", ["konsole"]),
    (("security", "firewall", "antivirus"), "Bharat Security", ["bharat-security"]),
    (("monitor", "task manager", "performance", "processes"), "System Monitor", ["bharat-monitor"]),
    (("hardware", "device info", "devices"), "Hardware Info", ["bharat-hardware"]),
    (("search", "find files"), "Bharat Search", ["bharat-search"]),
    (("language", "languages", "keyboard"), "Indian Languages", ["bharat-languages"]),
    (("update", "updates"), "Bharat Updates", ["bharat-updates"]),
    (("backup", "restore"), "Bharat Backup", ["bharat-backup"]),
    (("bharat ai", "ai assistant", "chat"), "Bharat AI Assistant", ["bharat-ai"]),
]


def _fmt_gb(num_bytes: int) -> str:
    return f"{num_bytes / (1024**3):.1f} gigabytes"


def _read_battery_status() -> str:
    ps_dir = Path("/sys/class/power_supply")
    if ps_dir.is_dir():
        for entry in sorted(ps_dir.iterdir()):
            if entry.name.startswith("BAT"):
                cap_file = entry / "capacity"
                stat_file = entry / "status"
                if cap_file.is_file():
                    cap = cap_file.read_text(encoding="utf-8", errors="ignore").strip()
                    status = stat_file.read_text(encoding="utf-8", errors="ignore").strip() if stat_file.is_file() else ""
                    if status:
                        return f"Battery is at {cap} percent, {status.lower()}."
                    return f"Battery is at {cap} percent."
    return "No battery detected. This looks like a desktop or AC-powered system."


def _read_ram_status() -> str:
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return "Memory information is unavailable on this platform."
    vals: dict[str, int] = {}
    for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            vals[parts[0].rstrip(":")] = int(parts[1]) * 1024
    total = vals.get("MemTotal", 0)
    avail = vals.get("MemAvailable", vals.get("MemFree", 0))
    if total <= 0:
        return "Could not read total memory."
    used = max(0, total - avail)
    return f"Using {_fmt_gb(used)} of {_fmt_gb(total)} RAM, with {_fmt_gb(avail)} available."


def _read_disk_status() -> str:
    try:
        usage = shutil.disk_usage("/")
        return f"Root storage has {_fmt_gb(usage.free)} free out of {_fmt_gb(usage.total)}."
    except OSError:
        return "Could not read disk storage."


def _read_network_status() -> str:
    if shutil.which("hostname"):
        proc = subprocess.run(
            ["hostname", "-I"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        ips = (proc.stdout or "").strip()
        if ips:
            return f"Connected to the network. IP address is {ips.split()[0]}."
    return "Not connected to a network right now."


def _adjust_volume(action: str) -> str:
    if shutil.which("wpctl"):
        if action == "up":
            cmd = ["wpctl", "set-volume", "-l", "1.5", "@DEFAULT_AUDIO_SINK@", "10%+"]
            msg = "Volume increased by 10 percent."
        elif action == "down":
            cmd = ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "10%-"]
            msg = "Volume decreased by 10 percent."
        elif action == "mute":
            cmd = ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1"]
            msg = "Audio muted."
        else:
            cmd = ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"]
            msg = "Audio unmuted."
        res = subprocess.run(cmd, capture_output=True, timeout=4, check=False)
        if res.returncode == 0:
            return msg

    if shutil.which("pactl"):
        if action == "up":
            cmd = ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+10%"]
            msg = "Volume increased by 10 percent."
        elif action == "down":
            cmd = ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-10%"]
            msg = "Volume decreased by 10 percent."
        elif action == "mute":
            cmd = ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "1"]
            msg = "Audio muted."
        else:
            cmd = ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "0"]
            msg = "Audio unmuted."
        res = subprocess.run(cmd, capture_output=True, timeout=4, check=False)
        if res.returncode == 0:
            return msg

    return "Audio control tool (wpctl or pactl) is unavailable."


def _launch_app(cmd: list[str], label: str) -> str:
    if not shutil.which(cmd[0]):
        return f"{label} is not installed yet."
    try:
        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"Opening {label}."
    except OSError as exc:
        return f"Could not open {label}: {exc}"


def _try_bharat_ai(query: str) -> str | None:
    """Forward general questions to Bharat AI only if configured and reachable."""
    try:
        import importlib.util

        ai_file = Path(__file__).resolve().parent.parent / "bharat-ai" / "main.py"
        if not ai_file.is_file():
            return None
        spec = importlib.util.spec_from_file_location("bharat_ai_client", ai_file)
        if spec is None or spec.loader is None:
            return None
        bharat_ai_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bharat_ai_mod)

        store = bharat_ai_mod.SecretKeyStore()
        cfg = bharat_ai_mod.load_sanitized_ai_config(store)
        reply = bharat_ai_mod.send_ai_request(
            cfg["endpoint"],
            cfg["mode"],
            cfg["model"],
            query,
            store.get_key(),
        )
        if "[Offline / Endpoint Unreachable]" in reply:
            return None
        return reply.removeprefix("Bharat AI: ").strip()
    except Exception:
        return None


def handle_voice_command(raw_text: str) -> str:
    """Execute a local offline voice command, or fall back to Bharat AI."""
    text = re.sub(r"\s+", " ", (raw_text or "").strip())
    low = text.lower().strip(".,!?")
    if not low:
        return "I did not catch that. Please try again."

    # Greetings & help
    if low in {"hi", "hello", "hey", "namaste", "hey bharat", "hello bharat", "hi bharat"}:
        return "Namaste! I am Bharat Voice Assistant. Ask me to open apps, check time, battery, RAM, storage, or control volume."
    if "help" in low or "what can you do" in low or "commands" in low:
        return (
            "Try saying: Open Bharat PC, Open Files, Open Browser, Open Settings, Open Terminal, "
            "What time is it, Today's date, Battery status, RAM usage, Storage status, Network status, "
            "Volume up, Volume down, Mute, Unmute, or Lock screen."
        )

    # Time & Date
    if "time" in low:
        now = datetime.datetime.now().strftime("%I:%M %p").lstrip("0")
        return f"The time is {now}."
    if "date" in low or "today" in low:
        today = datetime.datetime.now().strftime("%A, %d %B %Y")
        return f"Today is {today}."

    # System status
    if "battery" in low or "charge" in low:
        return _read_battery_status()
    if "ram" in low or "memory" in low:
        return _read_ram_status()
    if "disk" in low or "storage" in low or "space" in low:
        return _read_disk_status()
    if "network" in low or "wifi" in low or "wi-fi" in low or "ip address" in low or low == "ip":
        return _read_network_status()
    if "version" in low or "which os" in low or "operating system" in low:
        os_name = read_os_release().get("PRETTY_NAME", "BHARAT OS 1.0")
        return f"You are running {os_name}."

    # Audio & lock
    if "unmute" in low:
        return _adjust_volume("unmute")
    if "mute" in low:
        return _adjust_volume("mute")
    if "volume up" in low or "louder" in low or "increase volume" in low:
        return _adjust_volume("up")
    if "volume down" in low or "quieter" in low or "decrease volume" in low or "lower volume" in low:
        return _adjust_volume("down")
    if "lock screen" in low or low == "lock":
        if shutil.which("loginctl"):
            subprocess.Popen(["loginctl", "lock-session"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "Locking your screen."
        return "Screen lock tool (loginctl) is unavailable."

    # App launching
    for keywords, label, cmd in APP_ROUTES:
        for kw in keywords:
            if kw in low:
                return _launch_app(cmd, label)

    # Optional Bharat AI backend for general Q&A
    ai_reply = _try_bharat_ai(text)
    if ai_reply:
        return ai_reply

    return (
        f"I heard: \"{text}\". "
        "Offline mode handles commands like Open Bharat PC, Open Browser, Open Settings, "
        "Time, Battery, Storage, and Volume. Start local Ollama or configure Bharat AI for general questions."
    )


def speak_text(text: str, lang: str = "en") -> tuple[bool, str]:
    """Speak text offline using espeak-ng (or spd-say fallback)."""
    clean = (text or "").strip()
    if not clean:
        return False, "Nothing to speak."
    if shutil.which("espeak-ng"):
        res = subprocess.run(
            ["espeak-ng", "-v", lang, "-s", "160", clean],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if res.returncode == 0:
            return True, "Spoken via eSpeak NG."
        # Retry default English voice if selected language voice had an issue
        if lang != "en":
            res2 = subprocess.run(
                ["espeak-ng", "-v", "en", "-s", "160", clean],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if res2.returncode == 0:
                return True, "Spoken via eSpeak NG (en fallback)."
        return False, (res.stderr or "eSpeak NG failed.").strip()
    if shutil.which("spd-say"):
        res = subprocess.run(["spd-say", "-w", clean], capture_output=True, timeout=30, check=False)
        return (res.returncode == 0), ("Spoken via speech-dispatcher." if res.returncode == 0 else "spd-say failed.")
    return False, "Offline speech engine (espeak-ng) is not installed."


def has_offline_stt() -> bool:
    return bool(
        shutil.which("pocketsphinx_continuous")
        and PS_HMM.is_dir()
        and PS_LM.is_file()
        and PS_DICT.is_file()
    )


def has_recorder() -> str:
    if shutil.which("pw-record"):
        return "pw-record"
    if shutil.which("arecord"):
        return "arecord"
    return ""


def record_and_transcribe(stop_event: threading.Event, max_seconds: int = 5) -> tuple[bool, str]:
    """Record 16 kHz mono WAV via PipeWire/ALSA and transcribe offline with PocketSphinx."""
    recorder = has_recorder()
    if not recorder:
        return False, "No microphone recorder (pw-record or arecord) found. Type your command below."
    if not has_offline_stt():
        return False, "Offline speech model (pocketsphinx + pocketsphinx-en-us) is not installed."

    with tempfile.TemporaryDirectory(prefix="bharat-voice-") as tmp:
        wav_path = Path(tmp) / "input.wav"
        if recorder == "pw-record":
            cmd = [
                "pw-record",
                "--rate=16000",
                "--channels=1",
                "--format=s16",
                str(wav_path),
            ]
        else:
            cmd = [
                "arecord",
                "-q",
                "-f",
                "S16_LE",
                "-r",
                "16000",
                "-c",
                "1",
                "-t",
                "wav",
                str(wav_path),
            ]

        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except OSError as exc:
            return False, f"Could not start microphone: {exc}"

        elapsed = 0.0
        step = 0.1
        while elapsed < max_seconds and not stop_event.is_set():
            if proc.poll() is not None:
                break
            stop_event.wait(step)
            elapsed += step

        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)

        if not wav_path.is_file() or wav_path.stat().st_size < 1024:
            err = ""
            if proc.stderr:
                try:
                    err = proc.stderr.read().decode("utf-8", errors="ignore").strip()
                except Exception:
                    pass
            detail = f" ({err[:160]})" if err else ""
            return False, f"No microphone audio captured{detail}. Check your mic or type a command below."

        ps_cmd = [
            "pocketsphinx_continuous",
            "-infile",
            str(wav_path),
            "-hmm",
            str(PS_HMM),
            "-lm",
            str(PS_LM),
            "-dict",
            str(PS_DICT),
            "-logfn",
            "/dev/null",
        ]
        try:
            ps = subprocess.run(
                ps_cmd,
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return False, "Speech recognition timed out."

        if ps.returncode != 0:
            return False, "Offline speech recognition failed. Please try again."

        transcript = re.sub(r"\s+", " ", (ps.stdout or "").strip())
        if not transcript:
            return False, "No speech detected. Speak clearly close to the microphone and try again."
        return True, transcript


def create_backend_class():
    from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

    class VoiceBackend(QObject):
        changed = pyqtSignal()

        def __init__(self) -> None:
            super().__init__()
            cfg = load_json_config(VOICE_CFG_FILE, DEFAULT_VOICE_CFG)
            self._tts_enabled = bool(cfg.get("tts_enabled", True))
            self._voice_lang = str(cfg.get("voice_lang", "en"))
            self._listening = False
            self._busy = False
            self._stop_event = threading.Event()
            self._tts_ok = bool(shutil.which("espeak-ng") or shutil.which("spd-say"))
            self._stt_ok = has_offline_stt() and bool(has_recorder())
            self._status = self._ready_status()
            self._transcript = (
                "Namaste! Bharat Voice Assistant is ready.\n"
                f"• Offline Speech Input (STT): {'READY (English, PocketSphinx)' if self._stt_ok else 'Unavailable — type commands below'}\n"
                f"• Offline Voice Reply (TTS):  {'READY (eSpeak NG, 11 languages)' if self._tts_ok else 'Unavailable (install espeak-ng)'}\n\n"
                "Try saying or typing: \"Open Bharat PC\", \"Open Browser\", \"What time is it\", "
                "\"Battery status\", \"Storage status\", or \"Mute\"."
            )

        def _ready_status(self) -> str:
            if self._stt_ok and self._tts_ok:
                return "Ready — click Listen or type a command"
            if self._tts_ok:
                return "Voice reply ready — type a command below"
            return "Ready — type a command below"

        @pyqtProperty(bool, notify=changed)
        def listening(self) -> bool:
            return self._listening

        @pyqtProperty(bool, notify=changed)
        def busy(self) -> bool:
            return self._busy

        @pyqtProperty(bool, notify=changed)
        def sttAvailable(self) -> bool:
            return self._stt_ok

        @pyqtProperty(bool, notify=changed)
        def ttsAvailable(self) -> bool:
            return self._tts_ok

        @pyqtProperty(bool, notify=changed)
        def ttsEnabled(self) -> bool:
            return self._tts_enabled

        @pyqtProperty(str, notify=changed)
        def voiceLang(self) -> str:
            return self._voice_lang

        @pyqtProperty("QVariantList", constant=True)
        def languages(self) -> list[dict[str, str]]:
            return VOICE_LANGS

        @pyqtProperty(str, notify=changed)
        def status(self) -> str:
            return self._status

        @pyqtProperty(str, notify=changed)
        def transcript(self) -> str:
            return self._transcript

        @pyqtSlot(bool)
        def setTtsEnabled(self, enabled: bool) -> None:
            self._tts_enabled = bool(enabled)
            save_json_config(VOICE_CFG_FILE, {"tts_enabled": self._tts_enabled, "voice_lang": self._voice_lang})
            self.changed.emit()

        @pyqtSlot(str)
        def setVoiceLang(self, lang: str) -> None:
            valid = {item["code"] for item in VOICE_LANGS}
            self._voice_lang = lang if lang in valid else "en"
            save_json_config(VOICE_CFG_FILE, {"tts_enabled": self._tts_enabled, "voice_lang": self._voice_lang})
            self.changed.emit()

        @pyqtSlot()
        def testVoice(self) -> None:
            if self._busy:
                return
            self._status = "Speaking..."
            self.changed.emit()
            lang = self._voice_lang

            def work() -> tuple[bool, str]:
                return speak_text("Namaste! Bharat Voice Assistant is working.", lang)

            def done(res: tuple[bool, str]) -> None:
                ok, msg = res
                self._status = self._ready_status() if ok else msg
                self.changed.emit()

            run_in_worker(self, work, done)

        @pyqtSlot()
        def stopListening(self) -> None:
            if self._listening:
                self._stop_event.set()
                self._status = "Recognizing speech..."
                self.changed.emit()

        @pyqtSlot()
        def listenOnce(self) -> None:
            if self._listening or self._busy:
                return
            if not self._stt_ok:
                self._status = "Offline mic STT unavailable — type your command below."
                self.changed.emit()
                return

            self._stop_event.clear()
            self._listening = True
            self._busy = True
            self._status = "Listening (up to 5 seconds)... speak now"
            self.changed.emit()

            def work() -> tuple[bool, str, str]:
                ok, heard = record_and_transcribe(self._stop_event, max_seconds=5)
                if not ok:
                    return False, heard, ""
                reply = handle_voice_command(heard)
                if self._tts_enabled:
                    speak_text(reply, self._voice_lang)
                return True, heard, reply

            def done(res: tuple[bool, str, str]) -> None:
                self._listening = False
                self._busy = False
                ok, heard_or_err, reply = res
                if ok:
                    self._transcript += f"\n\nYou (voice): {heard_or_err}\nBharat Voice: {reply}"
                    self._status = self._ready_status()
                else:
                    self._transcript += f"\n\n[Mic]: {heard_or_err}"
                    self._status = heard_or_err
                self.changed.emit()

            def fail(err: str) -> None:
                self._listening = False
                self._busy = False
                self._status = f"Voice error: {err}"
                self.changed.emit()

            run_in_worker(self, work, done, fail)

        @pyqtSlot(str)
        def runCommand(self, text: str) -> None:
            q = (text or "").strip()
            if not q or self._busy:
                return
            self._busy = True
            self._status = "Processing..."
            self._transcript += f"\n\nYou: {q}"
            self.changed.emit()
            speak_flag = self._tts_enabled
            lang = self._voice_lang

            def work() -> str:
                reply = handle_voice_command(q)
                if speak_flag:
                    speak_text(reply, lang)
                return reply

            def done(reply: str) -> None:
                self._busy = False
                self._transcript += f"\nBharat Voice: {reply}"
                self._status = self._ready_status()
                self.changed.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._transcript += f"\nBharat Voice Error: {err}"
                self._status = f"Error: {err}"
                self.changed.emit()

            run_in_worker(self, work, done, fail)

        @pyqtSlot()
        def clearTranscript(self) -> None:
            self._transcript = "Transcript cleared. Ready for your next command."
            self.changed.emit()

    return VoiceBackend


def main() -> int:
    VoiceBackend = create_backend_class()
    backend = VoiceBackend()
    return launch_qml_app(
        app_id="bharat-voice",
        app_name="Bharat Voice Assistant",
        qml_file=Path(__file__).parent / "main.qml",
        context_objects={"voiceBackend": backend},
    )


if __name__ == "__main__":
    raise SystemExit(main())
