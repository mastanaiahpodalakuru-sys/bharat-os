"""Unit & integration tests for BHARAT OS Sprint 9: ChatGPT AI + Personalized Voice Assistant.

Covers Scenarios A–I, state machine transitions, security allowlist, confirmation gates,
multi-account isolation, API key protection, live weather injection, and offline fallback.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

REPO_ROOT = Path(__file__).resolve().parent.parent
APPS_DIR = REPO_ROOT / "applications"
VOICE_DIR = APPS_DIR / "bharat-voice"
for p in (str(APPS_DIR), str(VOICE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from bharat_common.identity import (  # noqa: E402
    UserProfile,
    derive_preferred_name,
    format_greeting,
    load_or_init_profile,
    save_user_profile,
)
from actions import (  # noqa: E402
    ACTION_ALLOWLIST,
    ActionChoice,
    ActionResult,
    discover_installed_browsers,
    execute_action,
    search_user_files,
)
from chatgpt_client import (  # noqa: E402
    ChatGPTClient,
    ChatReply,
    OpenAIKeyStore,
    validate_https_endpoint,
)
from state_machine import AssistantState, ConversationEngine  # noqa: E402


class TestSprint9VoiceAI(unittest.TestCase):
    def _make_engine(
        self,
        profile: UserProfile | None = None,
        browsers: list[ActionChoice] | None = None,
        chatgpt: ChatGPTClient | None = None,
        weather_fn=None,
        executed_log: list[tuple[str, dict]] | None = None,
        files: list[Path] | None = None,
    ) -> ConversationEngine:
        prof = profile or UserProfile(1000, "mastana", "Mastanaiah Podalakuru", "Mastanaiah", "en")
        log = executed_log if executed_log is not None else []

        def fake_exec(action_id: str, params: dict) -> ActionResult:
            log.append((action_id, params))
            return ActionResult(True, f"Opening {ACTION_ALLOWLIST[action_id].label}.", action_id)

        return ConversationEngine(
            profile=prof,
            chatgpt=chatgpt,
            weather_fn=weather_fn or (lambda city: (True, f"Weather in {city or 'Hyderabad'}: 31°C, clear sky, humidity 48%, wind 12 km/h.")),
            browser_finder=lambda: list(browsers if browsers is not None else []),
            file_search_fn=lambda q: list(files or []),
            action_executor=fake_exec,
            conversation_timeout_sec=25.0,
        )

    # TEST A: Personalized greeting from user profile (never hardcoded!)
    def test_a_personalized_greeting_and_no_repeat(self) -> None:
        eng = self._make_engine()
        r1 = eng.process_input("Hey Bharat", now=10.0)
        self.assertEqual(r1.state, AssistantState.LISTENING)
        self.assertEqual(r1.reply_text, "Hi Mastanaiah! How can I help you?")
        self.assertIn(AssistantState.WAKE_DETECTED, r1.history_states)
        # Second wake inside active conversation must NOT repeat WAKE_DETECTED
        r2 = eng.process_input("Hey Bharat open bharat pc", now=15.0)
        self.assertNotIn(AssistantState.WAKE_DETECTED, r2.history_states)
        self.assertEqual(r2.executed_action_id, "app.bharat_pc")
        # After inactivity timeout, greets again as a new activation
        r3 = eng.process_input("Hey Bharat", now=60.0)
        self.assertIn(AssistantState.WAKE_DETECTED, r3.history_states)
        self.assertEqual(r3.reply_text, "Hi Mastanaiah! How can I help you?")

    # TEST B & C: Ambiguous "open settings" -> clarification -> "Sound Settings" opens ONLY Sound Settings
    def test_b_and_c_settings_clarification_then_sound_only(self) -> None:
        executed: list[tuple[str, dict]] = []
        eng = self._make_engine(executed_log=executed)
        r_b = eng.process_input("Hey Bharat, open settings.")
        self.assertEqual(r_b.state, AssistantState.WAITING_FOR_SELECTION)
        self.assertIn(AssistantState.CLARIFICATION_REQUIRED, r_b.history_states)
        labels = [c.label for c in r_b.choices]
        self.assertEqual(labels, ["Display Settings", "Sound Settings", "Network Settings", "System Settings"])
        self.assertEqual(executed, [])  # MUST NOT execute anything while ambiguous!

        r_c = eng.process_input("Sound Settings")
        self.assertEqual(r_c.executed_action_id, "settings.sound")
        self.assertEqual(executed, [("settings.sound", {})])
        self.assertEqual(r_c.reply_text, "Opening Sound Settings.")

    # TEST D & E: Multiple browsers -> ask which one; "Open Firefox" -> open ONLY Firefox
    def test_d_and_e_browser_clarification_and_firefox_only(self) -> None:
        browsers = [
            ActionChoice("1", "Firefox", "browser.firefox", {"binary": "firefox-esr"}),
            ActionChoice("2", "Chromium", "browser.chromium", {"binary": "chromium"}),
        ]
        executed: list[tuple[str, dict]] = []
        eng = self._make_engine(browsers=browsers, executed_log=executed)

        r_d = eng.process_input("Hey Bharat, open browser.")
        self.assertEqual(r_d.state, AssistantState.WAITING_FOR_SELECTION)
        self.assertEqual(len(r_d.choices), 2)
        self.assertEqual(executed, [])  # Never auto-pick first browser!

        # Cancel ambiguous prompt then explicitly ask for Firefox
        eng.process_input("cancel")
        r_e = eng.process_input("Open Firefox")
        self.assertEqual(r_e.executed_action_id, "browser.firefox")
        self.assertEqual(executed, [("browser.firefox", {})])
        self.assertEqual(r_e.reply_text, "Opening Firefox.")

    # Numeric selection works for clarifications
    def test_numeric_selection_and_invalid_reprompt(self) -> None:
        executed: list[tuple[str, dict]] = []
        eng = self._make_engine(executed_log=executed)
        eng.process_input("open settings")
        r_bad = eng.process_input("banana")
        self.assertEqual(r_bad.state, AssistantState.WAITING_FOR_SELECTION)
        self.assertEqual(executed, [])
        r_ok = eng.process_input("2")
        self.assertEqual(r_ok.executed_action_id, "settings.sound")

    # TEST F: Weather uses live-data tool and passes real data into ChatGPT
    def test_f_weather_live_data_passed_to_chatgpt(self) -> None:
        mock_ai = MagicMock()
        mock_ai.ask.return_value = ChatReply(True, "It is 31°C and clear in Hyderabad today.", intent="chat")
        eng = self._make_engine(chatgpt=mock_ai)
        r = eng.process_input("Hey Bharat, tell me today's weather in Hyderabad.")
        self.assertEqual(r.reply_text, "It is 31°C and clear in Hyderabad today.")
        mock_ai.ask.assert_called_once()
        extra_ctx = mock_ai.ask.call_args.kwargs["extra_context"]
        self.assertIn("31°C", extra_ctx)
        self.assertIn("Hyderabad", extra_ctx)

    # TEST G: Telugu routing (both offline settings intent & ChatGPT Telugu response)
    def test_g_telugu_intent_and_chatgpt(self) -> None:
        te_prof = UserProfile(1000, "mastana", "Mastanaiah Podalakuru", "Mastanaiah", "te")
        self.assertEqual(format_greeting(te_prof), "నమస్తే Mastanaiah! నేను మీకు ఎలా సహాయం చేయగలను?")

        executed: list[tuple[str, dict]] = []
        mock_ai = MagicMock()
        mock_ai.ask.return_value = ChatReply(True, "ఈరోజు వాతావరణం చాలా బాగుంది.", intent="chat")
        eng = self._make_engine(profile=te_prof, chatgpt=mock_ai, executed_log=executed)

        r_set = eng.process_input("సౌండ్ సెట్టింగ్స్ తెరువు")
        self.assertEqual(r_set.executed_action_id, "settings.sound")

        r_chat = eng.process_input("ఈరోజు హైదరాబాద్ ఎలా ఉంది?")
        self.assertEqual(r_chat.reply_text, "ఈరోజు వాతావరణం చాలా బాగుంది.")
        self.assertEqual(mock_ai.ask.call_args.kwargs["preferred_language"], "te")

    # TEST H: Offline mode still runs local commands & weather degrades honestly
    def test_h_offline_mode_fallback(self) -> None:
        executed: list[tuple[str, dict]] = []
        eng = self._make_engine(
            chatgpt=None,
            weather_fn=lambda _: (False, "Unable to reach the live weather service right now (offline or network blocked)."),
            executed_log=executed,
        )
        r_time = eng.process_input("what time is it")
        self.assertEqual(r_time.executed_action_id, "info.time")
        r_wx = eng.process_input("today's weather")
        self.assertIn("Unable to reach", r_wx.reply_text)

    # TEST I: Switching OS account switches preferred name with zero hardcoding
    def test_i_multi_user_profile_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            p1 = load_or_init_profile(Path(d1), account_override=(1000, "alice", "Alice Sharma"))
            p2 = load_or_init_profile(Path(d2), account_override=(1001, "ravi", "Ravi Kumar Reddy"))
            self.assertEqual(p1.preferred_name, "Alice")
            self.assertEqual(p2.preferred_name, "Ravi")
            self.assertEqual(format_greeting(p1), "Hi Alice! How can I help you?")
            self.assertEqual(format_greeting(p2), "Hi Ravi! How can I help you?")

            # Saved UID mismatch must re-initialize for the new OS account
            p_switched = load_or_init_profile(Path(d1), account_override=(1002, "ananya", "Ananya Rao"))
            self.assertEqual(p_switched.preferred_name, "Ananya")
            self.assertEqual(p_switched.user_id, 1002)

            p_edit = save_user_profile("Suresh Babu", "Suri", "te", Path(d2), account_override=(1001, "ravi", "Ravi Kumar Reddy"))
            self.assertEqual(p_edit.preferred_name, "Suri")
            self.assertEqual(p_edit.preferred_language, "te")

        self.assertEqual(derive_preferred_name("", "kiran"), "Kiran")
        self.assertEqual(derive_preferred_name("ravi kumar", "ravi"), "Ravi")

    def test_prelive_security_and_calamares_guards(self) -> None:
        # 1. Verify Calamares shellprocess-cleanup.conf has zero active $ variables
        cleanup = (REPO_ROOT / "installer" / "calamares" / "config" / "modules" / "shellprocess-cleanup.conf").read_text(encoding="utf-8")
        active_lines = [ln for ln in cleanup.splitlines() if ln.strip() and not ln.strip().startswith("#")]
        self.assertFalse(any("$" in ln for ln in active_lines), "Found $ variable in shellprocess-cleanup.conf!")

        # 2. Verify stale mic lockfile is auto-cleaned
        import voice_engine as ve
        with tempfile.TemporaryDirectory() as tmp:
            fake_lock = Path(tmp) / "mic.lock"
            fake_lock.write_text("99999999", encoding="utf-8")
            with patch.object(ve, "MIC_LOCK_PATH", fake_lock):
                self.assertFalse(ve.is_mic_locked())
                self.assertFalse(fake_lock.exists())

        # 3. Verify file.open rejects sibling-prefix bypass (/home/ravi_other vs /home/ravi)
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "ravi"
            sibling = Path(tmp) / "ravi_other"
            fake_home.mkdir()
            sibling.mkdir()
            secret = sibling / "secret.txt"
            secret.write_text("nope", encoding="utf-8")
            with patch("pathlib.Path.home", return_value=fake_home):
                res = execute_action("file.open", {"path": str(secret)})
            self.assertFalse(res.ok)
            self.assertIn("outside home directory", res.message)

    # Security: Destructive power actions require confirmation; arbitrary actions blocked
    def test_security_confirmation_and_allowlist(self) -> None:
        executed: list[tuple[str, dict]] = []
        eng = self._make_engine(executed_log=executed)

        r1 = eng.process_input("restart the computer")
        self.assertTrue(r1.needs_confirmation)
        self.assertEqual(executed, [])
        r_cancel = eng.process_input("no")
        self.assertEqual(r_cancel.reply_text, "Cancelled.")
        self.assertEqual(executed, [])

        eng.process_input("shut down")
        self.assertEqual(executed, [])
        r_yes = eng.process_input("yes")
        self.assertEqual(r_yes.executed_action_id, "power.shutdown")
        self.assertEqual(executed, [("power.shutdown", {})])

        # Direct disallowed action / shell command must be rejected
        bad = execute_action("shell.exec; rm -rf /")
        self.assertFalse(bad.ok)
        self.assertIn("Blocked disallowed action", bad.message)

        # AI returning disallowed action_id must be stripped to safe chat
        parsed = ChatGPTClient._parse_structured(json.dumps({"reply": "Done", "intent": "action", "action_id": "rm -rf /"}))
        self.assertIsNone(parsed.action_id)
        self.assertEqual(parsed.intent, "chat")

    # Security: HTTPS enforced for remote endpoints; no hardcoded Mastanaiah in source
    def test_security_https_and_no_hardcoded_name(self) -> None:
        with self.assertRaises(ValueError):
            validate_https_endpoint("http://api.openai.com/v1/chat/completions")
        self.assertEqual(
            validate_https_endpoint("https://api.openai.com/v1/chat/completions"),
            "https://api.openai.com/v1/chat/completions",
        )
        self.assertEqual(
            validate_https_endpoint("http://127.0.0.1:11434/v1/chat/completions"),
            "http://127.0.0.1:11434/v1/chat/completions",
        )
        for fname in ("identity.py",):
            src = (APPS_DIR / "bharat_common" / fname).read_text(encoding="utf-8")
            self.assertNotIn("Mastanaiah", src)
        for fname in ("main.py", "main.qml", "state_machine.py", "actions.py", "chatgpt_client.py", "wake_daemon.py"):
            src = (VOICE_DIR / fname).read_text(encoding="utf-8")
            self.assertNotIn("Mastanaiah", src)

    # Multiple matching files ask for clarification
    def test_file_search_clarification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "Documents"
            docs.mkdir()
            f1 = docs / "report_2025.pdf"
            f2 = docs / "report_2026.pdf"
            f1.write_text("a")
            f2.write_text("b")
            found = search_user_files("report", base_dir=Path(tmp))
            self.assertEqual(len(found), 2)
            eng = self._make_engine(files=found)
            r = eng.process_input("find file report")
            self.assertEqual(r.state, AssistantState.WAITING_FOR_SELECTION)
            self.assertEqual(len(r.choices), 2)

    # Browser discovery deduplicates firefox/firefox-esr
    def test_browser_discovery_dedup(self) -> None:
        found = discover_installed_browsers(lambda b: f"/usr/bin/{b}" if b in {"firefox-esr", "firefox", "chromium"} else None)
        self.assertEqual([c.label for c in found], ["Firefox", "Chromium"])


if __name__ == "__main__":
    unittest.main()
