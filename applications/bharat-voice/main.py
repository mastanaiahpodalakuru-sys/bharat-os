"""BHARAT OS Sprint 9 — ChatGPT AI + Personalized Voice Assistant.

Extends the Sprint 8 voice assistant with:
  - Per-account dynamic identity profile (reads OS GECOS / ~/.config/bharatos/profile.json)
  - Explicit 10-state Conversation & Clarification State Machine (no auto-pick ambiguity)
  - Secure OpenAI ChatGPT integration (KWallet/Secret Service only, HTTPS-only, never logs keys)
  - Controlled D-Bus / allowlisted native OS actions with confirmation for Restart/Shutdown
  - Live weather via Open-Meteo HTTPS API (never fabricated when offline)
  - Privacy-first microphone permission gating + optional single-utterance cloud STT for TE/HI
  - Full offline fallback (PocketSphinx JSGF + Festival + tuned eSpeak NG)
"""

from __future__ import annotations

import sys
import tempfile
import threading
import time
from pathlib import Path

from bharat_common import load_json_config, save_json_config
from bharat_common.identity import (
    UserProfile,
    format_greeting,
    load_or_init_profile,
    save_user_profile,
)
from bharat_common.qt_app import launch_qml_app, run_in_worker

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import voice_engine as ve  # noqa: E402
from chatgpt_client import (  # noqa: E402
    DEFAULT_OPENAI_ENDPOINT,
    DEFAULT_OPENAI_MODEL,
    ChatGPTClient,
    OpenAIKeyStore,
    validate_https_endpoint,
)
from state_machine import AssistantState, ConversationEngine, TurnResponse  # noqa: E402

VOICE_CFG_FILE = "voice.json"
DEFAULT_VOICE_CFG = {
    "tts_enabled": True,
    "natural_tts": True,
    "wake_enabled": False,  # Default OFF to prevent false auto-opens on room/fan noise
    "mic_permission": True,
    "cloud_stt_enabled": False,
    "openai_endpoint": DEFAULT_OPENAI_ENDPOINT,
    "openai_model": DEFAULT_OPENAI_MODEL,
    "voice_lang": "en",
}

VOICE_LANGS = [
    {"code": "en", "label": "English (India)"},
    {"code": "te", "label": "Telugu (తెలుగు)"},
    {"code": "hi", "label": "Hindi (हिन्दी)"},
    {"code": "ta", "label": "Tamil (தமிழ்)"},
    {"code": "kn", "label": "Kannada (ಕನ್ನಡ)"},
    {"code": "ml", "label": "Malayalam (മലയാളം)"},
    {"code": "bn", "label": "Bengali (বাংলা)"},
    {"code": "mr", "label": "Marathi (मराठी)"},
    {"code": "gu", "label": "Gujarati (ગુજરાતી)"},
    {"code": "pa", "label": "Punjabi (ਪੰਜਾਬੀ)"},
    {"code": "ur", "label": "Urdu (اردو)"},
]


def create_backend_class():
    from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

    class VoiceAIBackend(QObject):
        changed = pyqtSignal()
        wakeActivated = pyqtSignal()

        def __init__(self, auto_listen: bool = False, initial_command: str = "") -> None:
            super().__init__()
            ve.ensure_assets()
            cfg = load_json_config(VOICE_CFG_FILE, DEFAULT_VOICE_CFG)

            self._profile: UserProfile = load_or_init_profile()
            self._tts_enabled = bool(cfg.get("tts_enabled", True))
            self._natural_tts = bool(cfg.get("natural_tts", True))
            self._wake_enabled = bool(cfg.get("wake_enabled", False))
            self._mic_permission = bool(cfg.get("mic_permission", True))
            self._cloud_stt = bool(cfg.get("cloud_stt_enabled", False))
            self._voice_lang = str(cfg.get("voice_lang") or self._profile.preferred_language or "en")

            ep = str(cfg.get("openai_endpoint") or DEFAULT_OPENAI_ENDPOINT)
            try:
                ep = validate_https_endpoint(ep)
            except ValueError:
                ep = DEFAULT_OPENAI_ENDPOINT
            model = str(cfg.get("openai_model") or DEFAULT_OPENAI_MODEL).strip()

            self._key_store = OpenAIKeyStore()
            self._chatgpt = ChatGPTClient(endpoint=ep, model=model, key_store=self._key_store)
            self._engine = ConversationEngine(profile=self._profile, chatgpt=self._chatgpt)

            self._has_api_key = False
            self._listening = False
            self._busy = False
            self._mic_level = 0.0
            self._last_engine = "Ready"
            self._recognized_speech = ""
            self._assistant_reply = format_greeting(self._profile, self._voice_lang)
            self._selected_action = "None"
            self._choices: list[dict[str, str]] = []
            self._needs_confirmation = False
            self._pending_action_label = ""
            self._settings_status = ""

            self._stop_event = threading.Event()
            self._wake_stop = threading.Event()
            self._wake_thread: threading.Thread | None = None
            self._app_closing = False

            self._tts_ok = ve.has_any_tts()
            self._stt_ok = ve.has_offline_stt() and bool(ve.has_recorder())
            self._mic_ok, self._mic_msg = ve.detect_microphone()
            self._status = self._ready_status()
            self._transcript = (
                f"{format_greeting(self._profile, self._voice_lang)}\n"
                f"Account: {self._profile.full_name} ({self._profile.username}, UID {self._profile.user_id})\n"
                f"Mic: {self._mic_msg}\n"
                "Wake Word: local-only 'Hey Bharat' (continuous audio is never sent to OpenAI).\n"
                "Tip: Say \"Hey Bharat, open settings\" or type any question below."
            )

            # Probe secret store asynchronously so UI launches instantaneously
            QTimer.singleShot(0, self._probe_key_async)
            # Periodic timeout checker for conversation session (25s inactivity -> IDLE)
            self._timeout_timer = QTimer(self)
            self._timeout_timer.setInterval(2000)
            self._timeout_timer.timeout.connect(self._tick_timeout)
            self._timeout_timer.start()

            if initial_command.strip():
                QTimer.singleShot(350, lambda: self.runCommand(initial_command))
            elif auto_listen and self._mic_permission and self._stt_ok and self._mic_ok:
                QTimer.singleShot(350, lambda: threading.Thread(target=lambda: self._handle_wake_trigger(""), daemon=True).start())

            if self._wake_enabled and self._mic_permission and self._stt_ok and self._mic_ok:
                QTimer.singleShot(1200, self._start_wake_loop)

        def _probe_key_async(self) -> None:
            run_in_worker(self, self._key_store.has_key, self._on_key_probed)

        def _on_key_probed(self, present: bool) -> None:
            self._has_api_key = bool(present)
            self.changed.emit()

        def _tick_timeout(self) -> None:
            if self._busy or self._listening:
                return
            if self._engine.check_timeout(time.monotonic()):
                self._choices = []
                self._needs_confirmation = False
                self._pending_action_label = ""
                self._status = self._ready_status()
                self.changed.emit()

        def _save_cfg(self) -> None:
            save_json_config(
                VOICE_CFG_FILE,
                {
                    "tts_enabled": self._tts_enabled,
                    "natural_tts": self._natural_tts,
                    "wake_enabled": self._wake_enabled,
                    "mic_permission": self._mic_permission,
                    "cloud_stt_enabled": self._cloud_stt,
                    "voice_lang": self._voice_lang,
                },
            )

        def _sync_shared_ai(self) -> None:
            """Keep provider settings & API key status synchronized with Bharat AI Assistant."""
            try:
                self._chatgpt.manager.reload_config()
                self._has_api_key = bool(self._key_store.has_key())
            except Exception:
                pass

        def _ready_status(self) -> str:
            if not self._mic_permission:
                return "Mic permission OFF (privacy mode) — type commands or enable mic."
            if not self._mic_ok:
                return f"{self._mic_msg} You can still click choices or type below."
            if self._wake_enabled and self._stt_ok:
                return f'Local wake word active — say "Hey Bharat"'
            return "Ready — click the mic or type a command"

        # ---- Properties exposed to QML (NEVER includes API keys!) ----
        @pyqtProperty(str, notify=changed)
        def assistantState(self) -> str:
            return self._engine.state.value

        @pyqtProperty(str, notify=changed)
        def preferredName(self) -> str:
            return self._profile.preferred_name

        @pyqtProperty(str, notify=changed)
        def fullName(self) -> str:
            return self._profile.full_name

        @pyqtProperty(str, notify=changed)
        def username(self) -> str:
            return self._profile.username

        @pyqtProperty(int, notify=changed)
        def userId(self) -> int:
            return self._profile.user_id

        @pyqtProperty(str, notify=changed)
        def personalizedGreeting(self) -> str:
            return format_greeting(self._profile, self._voice_lang)

        @pyqtProperty(str, notify=changed)
        def recognizedSpeech(self) -> str:
            return self._recognized_speech

        @pyqtProperty(str, notify=changed)
        def assistantReply(self) -> str:
            return self._assistant_reply

        @pyqtProperty(str, notify=changed)
        def selectedAction(self) -> str:
            return self._selected_action

        @pyqtProperty("QVariantList", notify=changed)
        def clarificationChoices(self) -> list[dict[str, str]]:
            return self._choices

        @pyqtProperty(bool, notify=changed)
        def needsConfirmation(self) -> bool:
            return self._needs_confirmation

        @pyqtProperty(str, notify=changed)
        def pendingActionLabel(self) -> str:
            return self._pending_action_label

        @pyqtProperty(bool, notify=changed)
        def micPermission(self) -> bool:
            return self._mic_permission

        @pyqtProperty(bool, notify=changed)
        def micAvailable(self) -> bool:
            return self._mic_ok

        @pyqtProperty(float, notify=changed)
        def micLevel(self) -> float:
            return self._mic_level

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
        def cloudSttEnabled(self) -> bool:
            return self._cloud_stt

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
        def hasOpenAIKey(self) -> bool:
            return self._has_api_key

        @pyqtProperty(str, notify=changed)
        def openaiEndpoint(self) -> str:
            return self._chatgpt.endpoint

        @pyqtProperty(str, notify=changed)
        def openaiModel(self) -> str:
            return self._chatgpt.model

        @pyqtProperty(str, notify=changed)
        def privacyStatus(self) -> str:
            if not self._mic_permission:
                return "PRIVACY: Mic OFF (no recording)"
            if self._listening and self._cloud_stt and self._has_api_key:
                return "MIC ACTIVE: Single-utterance cloud STT (this clip only)"
            if self._listening:
                return "MIC ACTIVE: Local offline recognition"
            if self._wake_enabled and self._mic_ok:
                return "PRIVACY: Local wake word only (no cloud audio)"
            return "PRIVACY: Mic idle"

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
        def settingsStatus(self) -> str:
            return self._settings_status

        @pyqtProperty(str, notify=changed)
        def transcript(self) -> str:
            return self._transcript

        # ---- Wake-word loop (100% local, RMS-gated, respects mic_permission) ----
        def _start_wake_loop(self) -> None:
            if self._wake_thread and self._wake_thread.is_alive():
                return
            if not (self._wake_enabled and self._mic_permission and self._stt_ok and self._mic_ok and not self._app_closing):
                return
            self._wake_stop.clear()
            self._wake_thread = threading.Thread(target=self._wake_worker, daemon=True)
            self._wake_thread.start()

        def _stop_wake_loop(self) -> None:
            self._wake_stop.set()

        def _wake_worker(self) -> None:
            while not self._wake_stop.is_set() and not self._app_closing:
                if self._listening or self._busy or not self._mic_permission:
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
                    if rms < 10.0:
                        self.changed.emit()
                        continue
                    ok_s, heard = ve.transcribe_wav(wav, mode="wake")
                    if not ok_s:
                        continue
                    if "hey bharat" in heard:
                        self._handle_wake_trigger("")
                        self._wake_stop.wait(1.5)

        def _apply_response(self, resp: TurnResponse) -> None:
            self._assistant_reply = resp.reply_text
            self._choices = [
                {"id": c.choice_id, "label": c.label, "action_id": c.action_id}
                for c in resp.choices
            ]
            self._needs_confirmation = resp.needs_confirmation
            self._pending_action_label = resp.pending_action_label
            if resp.executed_action_id:
                self._selected_action = resp.executed_action_id
            elif resp.needs_confirmation:
                self._selected_action = f"Awaiting confirmation: {resp.pending_action_label}"
            elif resp.choices:
                self._selected_action = "Waiting for your selection"

        def _speak_if_enabled(self, text: str) -> None:
            if not self._tts_enabled:
                return
            _, eng = ve.speak_natural(text, self._voice_lang, self._natural_tts)
            if eng:
                self._last_engine = eng

        def _handle_wake_trigger(self, utterance: str) -> None:
            ve.play_chime()
            self.wakeActivated.emit()
            if utterance:
                self._busy = True
                self._recognized_speech = utterance
                self.changed.emit()
                resp = self._engine.process_input(utterance)
                self._apply_response(resp)
                self._transcript += f"\n\nYou (Hey Bharat): {utterance}\nBharat AI: {resp.reply_text}"
                self._speak_if_enabled(resp.reply_text)
                self._busy = False
                self._status = self._ready_status()
                self.changed.emit()
            else:
                # Wake trigger or Siri orb launch: greet softly -> start VAD capture immediately
                greet_resp = self._engine.process_input("hey bharat")
                self._apply_response(greet_resp)
                self._busy = True
                self._listening = True
                self._status = f"Listening..."
                self._transcript += f"\n\nBharat AI: {greet_resp.reply_text}"
                self.changed.emit()
                self._run_capture_blocking()

        def _on_live_level(self, pct: float) -> None:
            self._mic_level = pct
            self.changed.emit()

        def _run_capture_blocking(self) -> None:
            self._stop_event.clear()
            try:
                if not self._mic_permission:
                    self._status = "Microphone permission is turned off."
                    return
                with tempfile.TemporaryDirectory(prefix="bharat-cmd-") as tmp:
                    wav = Path(tmp) / "cmd.wav"
                    ok, err, peak_rms = ve.record_wav_vad(
                        wav,
                        self._stop_event,
                        max_seconds=8.0,
                        silence_stop_sec=1.2,
                        on_level=self._on_live_level,
                    )
                    if not ok:
                        self._transcript += f"\n\n[Mic]: {err}"
                        self._status = err
                        self._assistant_reply = err
                        return
                    self._mic_level = 0.0
                    if peak_rms < 2.0:
                        msg = (
                            f"No voice heard (peak {peak_rms:.1f}%). "
                            "Tap the orb and speak closer to your mic."
                        )
                        self._transcript += f"\n\n[Mic]: {msg}"
                        self._status = msg
                        self._assistant_reply = msg
                        return

                    self._status = "Thinking..."
                    self._listening = False
                    self.changed.emit()
                    # Single-utterance cloud STT ONLY when explicitly enabled & key present
                    if self._cloud_stt and self._has_api_key:
                        ok_s, heard = ve.transcribe_utterance_openai(
                            wav,
                            api_key=self._key_store.get_key(),
                            language=self._voice_lang,
                        )
                    else:
                        ok_s, heard = ve.transcribe_wav(wav, mode="command")
                        if not ok_s or not heard.strip():
                            # Retry full English LM for free-form questions
                            ok_s, heard = ve.transcribe_wav(wav, mode="freeform")

                    if not ok_s:
                        self._transcript += f"\n\n[Mic {peak_rms:.0f}%]: {heard}"
                        self._status = heard
                        self._assistant_reply = heard
                        return

                    self._recognized_speech = heard
                    self._sync_shared_ai()
                    resp = self._engine.process_input(heard)
                    self._apply_response(resp)
                    self._transcript += f"\n\nYou (voice, {peak_rms:.0f}%): {heard}\nBharat AI: {resp.reply_text}"
                    self._status = "Speaking..."
                    self.changed.emit()
                    self._speak_if_enabled(resp.reply_text)
                    self._status = self._ready_status()
            finally:
                self._listening = False
                self._mic_level = 0.0
                self._busy = False
                self.changed.emit()

        def shutdown(self) -> None:
            self._app_closing = True
            self._stop_wake_loop()
            self._stop_event.set()

        # ---- Slots called from QML ----
        @pyqtSlot(bool)
        def setMicPermission(self, enabled: bool) -> None:
            self._mic_permission = bool(enabled)
            if not self._mic_permission:
                self._stop_wake_loop()
                self._stop_event.set()
            elif self._wake_enabled and self._mic_ok and self._stt_ok:
                self._start_wake_loop()
            self._save_cfg()
            self._status = self._ready_status()
            self.changed.emit()

        @pyqtSlot(bool)
        def setWakeEnabled(self, enabled: bool) -> None:
            self._wake_enabled = bool(enabled)
            self._save_cfg()
            if self._wake_enabled and self._mic_permission:
                self._mic_ok, self._mic_msg = ve.detect_microphone()
                if self._mic_ok and self._stt_ok:
                    self._start_wake_loop()
            else:
                self._stop_wake_loop()
            self._status = self._ready_status()
            self.changed.emit()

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
        def setCloudSttEnabled(self, enabled: bool) -> None:
            self._cloud_stt = bool(enabled)
            self._save_cfg()
            self.changed.emit()

        @pyqtSlot(str)
        def setVoiceLang(self, lang: str) -> None:
            valid = {item["code"] for item in VOICE_LANGS}
            self._voice_lang = lang if lang in valid else "en"
            self._profile = save_user_profile(
                self._profile.full_name,
                self._profile.preferred_name,
                self._voice_lang,
            )
            self._engine.profile = self._profile
            self._save_cfg()
            self.changed.emit()

        @pyqtSlot(str, str)
        def saveProfile(self, full_name: str, preferred_name: str) -> None:
            self._profile = save_user_profile(full_name, preferred_name, self._voice_lang)
            self._engine.set_profile(self._profile)
            self._assistant_reply = format_greeting(self._profile, self._voice_lang)
            self._settings_status = f"Saved profile for {self._profile.preferred_name} (UID {self._profile.user_id}, 0600)."
            self.changed.emit()

        @pyqtSlot(str, str)
        def saveOpenAISettings(self, endpoint: str, model: str) -> None:
            try:
                validated = validate_https_endpoint(endpoint or DEFAULT_OPENAI_ENDPOINT)
            except ValueError as exc:
                self._settings_status = f"Rejected endpoint: {exc}"
                self.changed.emit()
                return
            self._chatgpt.manager.save_config(
                preferred_provider=str(self._chatgpt.manager.cfg["preferred_provider"]),
                fallback_to_ollama=bool(self._chatgpt.manager.cfg["fallback_to_ollama"]),
                openai_endpoint=validated,
                openai_model=(model or DEFAULT_OPENAI_MODEL).strip(),
                ollama_endpoint=str(self._chatgpt.manager.cfg["ollama_endpoint"]),
                ollama_model=str(self._chatgpt.manager.cfg["ollama_model"]),
                request_timeout=int(self._chatgpt.manager.cfg.get("request_timeout", 25)),
            )
            self._save_cfg()
            self._settings_status = f"Saved OpenAI Responses API settings ({self._chatgpt.model}) shared with Bharat AI Assistant."
            self.changed.emit()

        @pyqtSlot(str)
        def saveOpenAIKey(self, api_key: str) -> None:
            _, msg = self._key_store.set_key(api_key)
            self._has_api_key = bool((api_key or "").strip())
            self._settings_status = msg
            self.changed.emit()

        @pyqtSlot()
        def clearOpenAIKey(self) -> None:
            _, msg = self._key_store.clear_key()
            self._has_api_key = False
            self._settings_status = msg
            self.changed.emit()

        @pyqtSlot()
        def testVoice(self) -> None:
            if self._busy:
                return
            self._busy = True
            self._status = "Speaking..."
            self.changed.emit()
            msg = format_greeting(self._profile, self._voice_lang)
            lang = self._voice_lang
            prefer = self._natural_tts

            def work() -> tuple[bool, str]:
                return ve.speak_natural(msg, lang, prefer)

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
            if self._wake_enabled and self._mic_permission and self._mic_ok and self._stt_ok:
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
            if not self._mic_permission:
                self._status = "Microphone permission is OFF — enable it in Settings."
                self.changed.emit()
                return
            ve.play_chime()
            self._listening = True
            self._busy = True
            self._status = "Listening... speak now"
            self.changed.emit()
            threading.Thread(target=self._run_capture_blocking, daemon=True).start()

        @pyqtSlot(str)
        def selectChoice(self, choice_label: str) -> None:
            self.runCommand(choice_label)

        @pyqtSlot(bool)
        def confirmPendingAction(self, confirmed: bool) -> None:
            self.runCommand("yes" if confirmed else "cancel")

        @pyqtSlot(str)
        def runCommand(self, text: str) -> None:
            q = (text or "").strip()
            if not q or self._busy:
                return
            self._busy = True
            self._recognized_speech = q
            self._status = "Processing..."
            self._transcript += f"\n\nYou: {q}"
            self.changed.emit()

            def work() -> TurnResponse:
                self._sync_shared_ai()
                resp = self._engine.process_input(q)
                if self._tts_enabled:
                    _, eng = ve.speak_natural(resp.reply_text, self._voice_lang, self._natural_tts)
                    if eng:
                        self._last_engine = eng
                return resp

            def done(resp: TurnResponse) -> None:
                self._busy = False
                self._apply_response(resp)
                self._transcript += f"\nBharat AI: {resp.reply_text}"
                self._status = self._ready_status()
                self.changed.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._transcript += f"\nBharat AI Error: {err}"
                self._status = f"Error: {err}"
                self.changed.emit()

            run_in_worker(self, work, done, fail)

        @pyqtSlot()
        def clearHistory(self) -> None:
            self._chatgpt.clear_history()
            self._engine.end_conversation()
            self._choices = []
            self._needs_confirmation = False
            self._selected_action = "None"
            self._recognized_speech = ""
            self._assistant_reply = format_greeting(self._profile, self._voice_lang)
            self._transcript = "Conversation history cleared."
            self.changed.emit()

    return VoiceAIBackend


def main() -> int:
    # Opening Bharat Voice AI from the taskbar starts Siri-style listening immediately
    # unless --no-listen or --settings is explicitly passed.
    no_listen = "--no-listen" in sys.argv or "--settings" in sys.argv
    initial_cmd = ""
    if "--command" in sys.argv:
        idx = sys.argv.index("--command")
        if idx + 1 < len(sys.argv):
            initial_cmd = sys.argv[idx + 1]
    auto_listen = (not no_listen) and (not initial_cmd)
    VoiceAIBackend = create_backend_class()
    backend = VoiceAIBackend(auto_listen=auto_listen, initial_command=initial_cmd)
    try:
        return launch_qml_app(
            app_id="bharat-voice",
            app_name="Bharat Voice AI",
            qml_file=_THIS_DIR / "main.qml",
            context_objects={"voiceBackend": backend},
        )
    finally:
        backend.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
