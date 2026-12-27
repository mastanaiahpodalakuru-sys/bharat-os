"""Bharat Voice Assistant — Always-on 'Hey Bharat' Wake Word + Clear Natural Speech.

Features:
  - Wake Word ("Hey Bharat"): lightweight RMS-gated background loop using PocketSphinx JSGF grammar
  - Command Recognition: custom dictionary (with Indian-English BHARAT pronunciations + missing words)
  - Clear Speech Output:
      1) Natural Cloud Voice (gTTS, Indian English + 10 Indian languages) when online
      2) Offline Diphone Voice (Festival, English) when offline
      3) Tuned eSpeak NG fallback (all 11 languages offline)
  - Real Mic Diagnostics: detects missing microphone devices & digital silence with live RMS level bar
"""

from __future__ import annotations

import datetime
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from bharat_common import load_json_config, read_os_release, save_json_config
from bharat_common.qt_app import launch_qml_app, run_in_worker

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import voice_engine as ve  # noqa: E402

VOICE_CFG_FILE = "voice.json"
DEFAULT_VOICE_CFG = {
    "tts_enabled": True,
    "natural_tts": True,
    "wake_enabled": True,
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

APP_ROUTES: list[tuple[tuple[str, ...], str, list[str]]] = [
    (("bharat pc", "this pc", "my computer", "computer", "drives", "pc"), "Bharat PC", ["bharat-pc"]),
    (("wastebin", "trash", "recycle bin"), "Wastebin", ["dolphin", "trash:/"]),
    (("file manager", "open files", "files", "explorer", "folders", "dolphin"), "Files (Dolphin)", ["dolphin"]),
    (("browser", "firefox", "internet", "web"), "Firefox", ["firefox-esr"]),
    (("settings", "control panel", "preferences"), "Bharat Settings", ["bharat-settings"]),
    (("app store", "software", "store"), "Bharat App Store", ["bharat-appstore"]),
    (("terminal", "konsole", "command line", "shell", "console"), "Terminal (Konsole)", ["konsole"]),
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
        return "Memory information is unavailable."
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
        proc = subprocess.run(["hostname", "-I"], capture_output=True, text=True, timeout=3, check=False)
        ips = (proc.stdout or "").strip()
        if ips:
            return f"Connected to the network. Your IP address is {ips.split()[0]}."
    return "You are not connected to a network right now."


def _adjust_volume(action: str) -> str:
    if shutil.which("wpctl"):
        table = {
            "up": (["wpctl", "set-volume", "-l", "1.5", "@DEFAULT_AUDIO_SINK@", "10%+"], "Volume increased by 10 percent."),
            "down": (["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "10%-"], "Volume decreased by 10 percent."),
            "mute": (["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1"], "Audio muted."),
            "unmute": (["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"], "Audio unmuted."),
        }
        cmd, msg = table[action]
        if subprocess.run(cmd, capture_output=True, timeout=4, check=False).returncode == 0:
            return msg
    if shutil.which("pactl"):
        table2 = {
            "up": (["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+10%"], "Volume increased by 10 percent."),
            "down": (["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-10%"], "Volume decreased by 10 percent."),
            "mute": (["pactl", "set-sink-mute", "@DEFAULT_SINK@", "1"], "Audio muted."),
            "unmute": (["pactl", "set-sink-mute", "@DEFAULT_SINK@", "0"], "Audio unmuted."),
        }
        cmd, msg = table2[action]
        if subprocess.run(cmd, capture_output=True, timeout=4, check=False).returncode == 0:
            return msg
    return "Audio control tool is unavailable."


def _launch_app(cmd: list[str], label: str) -> str:
    if not shutil.which(cmd[0]):
        return f"{label} is not installed yet."
    try:
        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"Opening {label}."
    except OSError as exc:
        return f"Could not open {label}: {exc}"


def _try_bharat_ai(query: str) -> str | None:
    try:
        ai_file = _THIS_DIR.parent / "bharat-ai" / "main.py"
        if not ai_file.is_file():
            return None
        spec = importlib.util.spec_from_file_location("bharat_ai_client", ai_file)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        store = mod.SecretKeyStore()
        cfg = mod.load_sanitized_ai_config(store)
        reply = mod.send_ai_request(cfg["endpoint"], cfg["mode"], cfg["model"], query, store.get_key())
        if "[Offline / Endpoint Unreachable]" in reply:
            return None
        return reply.removeprefix("Bharat AI: ").strip()
    except Exception:
        return None


def handle_voice_command(raw_text: str) -> str:
    """Strip wake phrase if present, execute local command, or ask Bharat AI."""
    text = re.sub(r"\s+", " ", (raw_text or "").strip())
    low = text.lower().strip(".,!?")
    if not low:
        return "I did not catch that. Please try again."

    # Strip leading wake phrase ("hey bharat open browser" -> "open browser")
    matched_wake, trailing = ve.is_wake_phrase(low)
    if matched_wake and trailing:
        low = trailing
    elif matched_wake and not trailing:
        return "Yes, I am listening! Ask me to open apps, check time, battery, RAM, storage, or control volume."

    if low in {"hi", "hello", "hey", "namaste"}:
        return "Namaste! I am Bharat Voice Assistant. Say Hey Bharat followed by any command."
    if "help" in low or "what can you do" in low or "commands" in low:
        return (
            "Say Hey Bharat, then: Open Bharat PC, Open Files, Open Browser, Open Settings, Open Terminal, "
            "Time, Date, Battery status, RAM usage, Storage status, Network status, Volume up, Volume down, Mute, Unmute, or Lock screen."
        )

    if "time" in low:
        now = datetime.datetime.now().strftime("%I:%M %p").lstrip("0")
        return f"The time is {now}."
    if "date" in low or "today" in low:
        today = datetime.datetime.now().strftime("%A, %d %B %Y")
        return f"Today is {today}."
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
        return "Screen lock tool is unavailable."

    for keywords, label, cmd in APP_ROUTES:
        for kw in keywords:
            if kw in low:
                return _launch_app(cmd, label)

    ai_reply = _try_bharat_ai(text)
    if ai_reply:
        return ai_reply

    return (
        f'I heard "{text}". Try commands like Open Bharat PC, Open Browser, '
        "Open Settings, Time, Battery, Storage, or Volume up."
    )


def create_backend_class():
    from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

    class VoiceBackend(QObject):
        changed = pyqtSignal()
        wakeActivated = pyqtSignal()

        def __init__(self, auto_listen: bool = False, initial_command: str = "") -> None:
            super().__init__()
            ve.ensure_assets()
            cfg = load_json_config(VOICE_CFG_FILE, DEFAULT_VOICE_CFG)
            self._tts_enabled = bool(cfg.get("tts_enabled", True))
            self._natural_tts = bool(cfg.get("natural_tts", True))
            self._wake_enabled = bool(cfg.get("wake_enabled", True))
            self._voice_lang = str(cfg.get("voice_lang", "en"))
            self._freeform_mode = False
            self._listening = False
            self._busy = False
            self._mic_level = 0.0
            self._last_engine = "Ready"
            self._stop_event = threading.Event()
            self._wake_stop = threading.Event()
            self._wake_thread: threading.Thread | None = None
            self._app_closing = False

            self._tts_ok = ve.has_any_tts()
            self._stt_ok = ve.has_offline_stt() and bool(ve.has_recorder())
            self._mic_ok, self._mic_msg = ve.detect_microphone()
            self._status = self._ready_status()
            self._transcript = (
                "Namaste! Bharat Voice Assistant is ready.\n"
                f"• Microphone:   {self._mic_msg}\n"
                f"• Wake Word:    {'ENABLED — say \"Hey Bharat\"' if self._wake_enabled else 'OFF (click toggle to enable)'}\n"
                f"• Speech Input: {'READY (PocketSphinx JSGF grammar + Indian-EN BHARAT dict)' if self._stt_ok else 'Unavailable'}\n"
                f"• Voice Reply:  {'Natural (gTTS online) -> Festival / eSpeak NG offline' if self._tts_ok else 'Unavailable'}\n\n"
                "Tip: Say \"Hey Bharat, open Bharat PC\" or click the mic button below."
            )
            if initial_command.strip():
                QTimer.singleShot(350, lambda: self.runCommand(initial_command))
            elif auto_listen and self._stt_ok and self._mic_ok:
                QTimer.singleShot(350, self._wake_listen_after_chime)
            if self._wake_enabled and self._stt_ok and self._mic_ok:
                QTimer.singleShot(1200, self._start_wake_loop)

        def _wake_listen_after_chime(self) -> None:
            threading.Thread(target=lambda: self._handle_wake_trigger(""), daemon=True).start()

        def _save_cfg(self) -> None:
            save_json_config(
                VOICE_CFG_FILE,
                {
                    "tts_enabled": self._tts_enabled,
                    "natural_tts": self._natural_tts,
                    "wake_enabled": self._wake_enabled,
                    "voice_lang": self._voice_lang,
                },
            )

        def _ready_status(self) -> str:
            if not self._mic_ok:
                return f"{self._mic_msg} You can still click commands or type below."
            if self._wake_enabled and self._stt_ok:
                return 'Listening passively for "Hey Bharat"...'
            return "Ready — click the mic or type a command"

        @pyqtProperty(bool, notify=changed)
        def listening(self) -> bool:
            return self._listening

        @pyqtProperty(bool, notify=changed)
        def busy(self) -> bool:
            return self._busy

        @pyqtProperty(bool, notify=changed)
        def micAvailable(self) -> bool:
            return self._mic_ok

        @pyqtProperty(float, notify=changed)
        def micLevel(self) -> float:
            return self._mic_level

        @pyqtProperty(bool, notify=changed)
        def sttAvailable(self) -> bool:
            return self._stt_ok

        @pyqtProperty(bool, notify=changed)
        def ttsAvailable(self) -> bool:
            return self._tts_ok

        @pyqtProperty(bool, notify=changed)
        def ttsEnabled(self) -> bool:
            return self._tts_enabled

        @pyqtProperty(bool, notify=changed)
        def naturalTts(self) -> bool:
            return self._natural_tts

        @pyqtProperty(bool, notify=changed)
        def wakeEnabled(self) -> bool:
            return self._wake_enabled

        @pyqtProperty(bool, notify=changed)
        def freeformMode(self) -> bool:
            return self._freeform_mode

        @pyqtProperty(str, notify=changed)
        def lastEngine(self) -> str:
            return self._last_engine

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

        def _start_wake_loop(self) -> None:
            if self._wake_thread and self._wake_thread.is_alive():
                return
            if not (self._wake_enabled and self._stt_ok and self._mic_ok and not self._app_closing):
                return
            self._wake_stop.clear()
            self._wake_thread = threading.Thread(target=self._wake_worker, daemon=True)
            self._wake_thread.start()

        def _stop_wake_loop(self) -> None:
            self._wake_stop.set()

        def _wake_worker(self) -> None:
            """Lightweight RMS-gated background loop listening for 'Hey Bharat'."""
            while not self._wake_stop.is_set() and not self._app_closing:
                if self._listening or self._busy:
                    self._wake_stop.wait(0.25)
                    continue
                with tempfile.TemporaryDirectory(prefix="bharat-wake-") as tmp:
                    wav = Path(tmp) / "wake.wav"
                    ok, _ = ve.record_wav(wav, self._wake_stop, max_seconds=2.4)
                    if not ok or self._wake_stop.is_set() or self._listening or self._busy:
                        self._wake_stop.wait(0.3)
                        continue
                    rms = ve.compute_wav_rms_percent(wav)
                    self._mic_level = rms
                    # Skip PocketSphinx completely during silence (keeps CPU ~0%)
                    if rms < 3.0:
                        self.changed.emit()
                        continue
                    ok_s, heard = ve.transcribe_wav(wav, mode="wake")
                    if not ok_s:
                        continue
                    matched, trailing = ve.is_wake_phrase(heard)
                    if matched:
                        self._handle_wake_trigger(trailing)
                        self._wake_stop.wait(1.0)

        def _handle_wake_trigger(self, trailing: str) -> None:
            """Fired when user says 'Hey Bharat' (optionally followed by a command)."""
            ve.play_chime()
            self.wakeActivated.emit()
            if trailing:
                # Single-breath command: "Hey Bharat open browser"
                self._busy = True
                self._status = f'Heard "Hey Bharat, {trailing}"'
                self.changed.emit()
                reply = handle_voice_command(trailing)
                engine = ""
                if self._tts_enabled:
                    _, engine = ve.speak_natural(reply, self._voice_lang, self._natural_tts)
                self._transcript += f"\n\nYou (Hey Bharat): {trailing}\nBharat Voice: {reply}"
                if engine:
                    self._last_engine = engine
                self._busy = False
                self._status = self._ready_status()
                self.changed.emit()
            else:
                # Two-step: chime + speak "Yes, I'm listening" -> record full 5s command
                self._busy = True
                self._listening = True
                self._status = 'Wake word detected! Listening for your command (5s)...'
                self.changed.emit()
                if self._tts_enabled:
                    ve.speak_natural("Yes, I am listening.", self._voice_lang, self._natural_tts)
                self._run_capture_blocking()

        def _run_capture_blocking(self) -> None:
            self._stop_event.clear()
            try:
                with tempfile.TemporaryDirectory(prefix="bharat-cmd-") as tmp:
                    wav = Path(tmp) / "cmd.wav"
                    ok, err = ve.record_wav(wav, self._stop_event, max_seconds=5.0)
                    if not ok:
                        self._transcript += f"\n\n[Mic]: {err}"
                        self._status = err
                        return
                    rms = ve.compute_wav_rms_percent(wav)
                    self._mic_level = rms
                    if rms < 1.5:
                        msg = (
                            f"Microphone captured silence (level {rms:.1f}%). "
                            "Check mic mute/volume on your PC (or enable hda-duplex in QEMU)."
                        )
                        self._transcript += f"\n\n[Mic]: {msg}"
                        self._status = msg
                        return
                    self._status = "Recognizing speech..."
                    self.changed.emit()
                    mode = "freeform" if self._freeform_mode else "command"
                    ok_s, heard = ve.transcribe_wav(wav, mode=mode)
                    if not ok_s:
                        self._transcript += f"\n\n[Mic level {rms:.0f}%]: {heard}"
                        self._status = heard
                        return
                    reply = handle_voice_command(heard)
                    engine = ""
                    if self._tts_enabled:
                        _, engine = ve.speak_natural(reply, self._voice_lang, self._natural_tts)
                        self._last_engine = engine
                    self._transcript += f"\n\nYou (voice, {rms:.0f}%): {heard}\nBharat Voice: {reply}"
                    self._status = self._ready_status()
            finally:
                self._listening = False
                self._busy = False
                self.changed.emit()

        def shutdown(self) -> None:
            self._app_closing = True
            self._stop_wake_loop()
            self._stop_event.set()

        @pyqtSlot(bool)
        def setTtsEnabled(self, enabled: bool) -> None:
            self._tts_enabled = bool(enabled)
            self._save_cfg()
            self.changed.emit()

        @pyqtSlot(bool)
        def setNaturalTts(self, enabled: bool) -> None:
            self._natural_tts = bool(enabled)
            self._save_cfg()
            self.changed.emit()

        @pyqtSlot(bool)
        def setFreeformMode(self, enabled: bool) -> None:
            self._freeform_mode = bool(enabled)
            self.changed.emit()

        @pyqtSlot(bool)
        def setWakeEnabled(self, enabled: bool) -> None:
            self._wake_enabled = bool(enabled)
            self._save_cfg()
            if self._wake_enabled:
                self._mic_ok, self._mic_msg = ve.detect_microphone()
                if self._mic_ok and self._stt_ok:
                    self._start_wake_loop()
            else:
                self._stop_wake_loop()
            self._status = self._ready_status()
            self.changed.emit()

        @pyqtSlot(str)
        def setVoiceLang(self, lang: str) -> None:
            valid = {item["code"] for item in VOICE_LANGS}
            self._voice_lang = lang if lang in valid else "en"
            self._save_cfg()
            self.changed.emit()

        @pyqtSlot()
        def testVoice(self) -> None:
            if self._busy:
                return
            self._busy = True
            self._status = "Speaking..."
            self.changed.emit()
            lang = self._voice_lang
            prefer = self._natural_tts

            def work() -> tuple[bool, str]:
                return ve.speak_natural("Namaste! Bharat Voice Assistant is ready to help you.", lang, prefer)

            def done(res: tuple[bool, str]) -> None:
                ok, engine = res
                self._busy = False
                self._last_engine = engine
                self._status = self._ready_status() if ok else engine
                self.changed.emit()

            run_in_worker(self, work, done)

        @pyqtSlot()
        def refreshMic(self) -> None:
            self._mic_ok, self._mic_msg = ve.detect_microphone()
            self._status = self._ready_status()
            self._transcript += f"\n\n[Mic Check]: {self._mic_msg}"
            self.changed.emit()
            if self._wake_enabled and self._mic_ok and self._stt_ok:
                self._start_wake_loop()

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
                self._status = "Offline STT unavailable — type your command below."
                self.changed.emit()
                return
            ve.play_chime()
            self._listening = True
            self._busy = True
            self._status = "Listening (5 seconds)... speak now"
            self.changed.emit()
            threading.Thread(target=self._run_capture_blocking, daemon=True).start()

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
            prefer = self._natural_tts

            def work() -> tuple[str, str]:
                reply = handle_voice_command(q)
                engine = ""
                if speak_flag:
                    _, engine = ve.speak_natural(reply, lang, prefer)
                return reply, engine

            def done(res: tuple[str, str]) -> None:
                reply, engine = res
                self._busy = False
                if engine:
                    self._last_engine = engine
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
            self._transcript = "Transcript cleared. Say \"Hey Bharat\" or click the mic button."
            self.changed.emit()

    return VoiceBackend


def main() -> int:
    auto_listen = "--auto-listen" in sys.argv
    initial_cmd = ""
    if "--command" in sys.argv:
        idx = sys.argv.index("--command")
        if idx + 1 < len(sys.argv):
            initial_cmd = sys.argv[idx + 1]
    VoiceBackend = create_backend_class()
    backend = VoiceBackend(auto_listen=auto_listen, initial_command=initial_cmd)
    try:
        return launch_qml_app(
            app_id="bharat-voice",
            app_name="Bharat Voice Assistant",
            qml_file=_THIS_DIR / "main.qml",
            context_objects={"voiceBackend": backend},
        )
    finally:
        backend.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
