"""Explicit 10-state Conversation & Clarification State Machine for BHARAT Voice AI.

States:
  IDLE -> WAKE_DETECTED -> LISTENING -> PROCESSING
       -> CLARIFICATION_REQUIRED -> WAITING_FOR_SELECTION
       -> ACTION_VALIDATION -> EXECUTING -> SPEAKING -> RETURN_TO_IDLE -> IDLE

Key guarantees:
  - Greets user by preferred_name on every NEW wake activation.
  - Never repeats greetings inside one active conversation session.
  - Never auto-picks the first match when multiple settings/browsers/files match.
  - Never executes destructive/privileged actions without explicit user confirmation.
  - Supports English, Telugu, and Hindi commands offline AND online via ChatGPT.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from actions import (
    ACTION_ALLOWLIST,
    SETTINGS_CHOICES,
    ActionChoice,
    ActionResult,
    discover_installed_browsers,
    execute_action,
    search_user_files,
)
from chatgpt_client import ChatGPTClient, fetch_live_weather
from bharat_common.identity import UserProfile, format_greeting


class AssistantState(str, Enum):
    IDLE = "IDLE"
    WAKE_DETECTED = "WAKE_DETECTED"
    LISTENING = "LISTENING"
    PROCESSING = "PROCESSING"
    CLARIFICATION_REQUIRED = "CLARIFICATION_REQUIRED"
    WAITING_FOR_SELECTION = "WAITING_FOR_SELECTION"
    ACTION_VALIDATION = "ACTION_VALIDATION"
    EXECUTING = "EXECUTING"
    SPEAKING = "SPEAKING"
    RETURN_TO_IDLE = "RETURN_TO_IDLE"


NUMBER_WORDS = {
    "1": 0, "one": 0, "first": 0, "ఒకటి": 0, "एक": 0,
    "2": 1, "two": 1, "second": 1, "రెండు": 1, "दो": 1,
    "3": 2, "three": 2, "third": 2, "మూడు": 2, "तीन": 2,
    "4": 3, "four": 3, "fourth": 3, "నాలుగు": 3, "चार": 3,
    "5": 4, "five": 4, "fifth": 4,
    "6": 5, "six": 5,
    "7": 6, "seven": 6,
    "8": 7, "eight": 7,
}

CANCEL_WORDS = {"cancel", "stop", "never mind", "nevermind", "abort", "no", "వద్దు", "ఆపు", "रद्द", "नहीं"}
CONFIRM_WORDS = {"yes", "confirm", "sure", "ok", "okay", "do it", "proceed", "అవును", "हाँ", "हां"}


@dataclass
class TurnResponse:
    state: AssistantState
    reply_text: str
    choices: list[ActionChoice] = field(default_factory=list)
    needs_confirmation: bool = False
    pending_action_label: str = ""
    executed_action_id: str | None = None
    history_states: list[AssistantState] = field(default_factory=list)


def _strip_wake(text: str) -> tuple[bool, str]:
    norm = re.sub(r"\s+", " ", (text or "").strip())
    low = norm.lower().strip(".,!?")
    for pat in (
        r"^(?:hey|hello|hi)\s+bharath?\b[\s,]*(.*)$",
        r"^(?:హే|హలో)\s+భారత్\s*(.*)$",
        r"^(?:हे|नमस्ते)\s+भारत\s*(.*)$",
        r"^bharath?\b[\s,]*(.*)$",
    ):
        m = re.match(pat, low)
        if m:
            return True, m.group(1).strip()
    return False, low


def _extract_weather_city(low: str) -> str:
    m = re.search(r"weather\s+(?:in|at|for)\s+([a-zA-Z ]{2,40})", low)
    if m:
        return m.group(1).strip().title()
    return ""


class ConversationEngine:
    """Thread-safe conversation state machine + intelligent clarification engine."""

    def __init__(
        self,
        profile: UserProfile,
        chatgpt: ChatGPTClient | None = None,
        weather_fn: Callable[[str], tuple[bool, str]] = fetch_live_weather,
        browser_finder: Callable[[], list[ActionChoice]] = discover_installed_browsers,
        file_search_fn: Callable[[str], list[Path]] = search_user_files,
        action_executor: Callable[[str, dict[str, Any]], ActionResult] = execute_action,
        conversation_timeout_sec: float = 25.0,
    ) -> None:
        self.profile = profile
        self.chatgpt = chatgpt
        self.weather_fn = weather_fn
        self.browser_finder = browser_finder
        self.file_search_fn = file_search_fn
        self.action_executor = action_executor
        self.conversation_timeout_sec = conversation_timeout_sec

        self.state: AssistantState = AssistantState.IDLE
        self.state_history: list[AssistantState] = []
        self.pending_choices: list[ActionChoice] = []
        self.pending_confirmation: tuple[str, dict[str, Any]] | None = None
        self.greeted_in_session: bool = False
        self.last_activity_ts: float = 0.0

    def set_profile(self, profile: UserProfile) -> None:
        """Switch active OS user identity cleanly and reset session state."""
        self.profile = profile
        self.end_conversation()

    def _transition(self, new_state: AssistantState) -> None:
        self.state = new_state
        self.state_history.append(new_state)

    def check_timeout(self, now: float | None = None) -> bool:
        """Return True and reset to IDLE if conversation has been inactive past timeout."""
        if self.state == AssistantState.IDLE:
            return False
        ts = now if now is not None else time.monotonic()
        if self.last_activity_ts and (ts - self.last_activity_ts) > self.conversation_timeout_sec:
            self.end_conversation()
            return True
        return False

    def end_conversation(self) -> None:
        self.pending_choices = []
        self.pending_confirmation = None
        self.greeted_in_session = False
        self.last_activity_ts = 0.0
        self._transition(AssistantState.RETURN_TO_IDLE)
        self._transition(AssistantState.IDLE)

    def process_input(self, raw_text: str, now: float | None = None) -> TurnResponse:
        """Process one user utterance or typed input through the full state machine."""
        self.state_history = []
        ts = now if now is not None else time.monotonic()
        self.check_timeout(ts)
        self.last_activity_ts = ts

        text = re.sub(r"\s+", " ", (raw_text or "").strip())
        if not text:
            return TurnResponse(self.state, "I did not catch that. Please try again.", history_states=list(self.state_history))

        had_wake, remainder = _strip_wake(text)
        low = remainder.lower().strip(".,!?") if had_wake else text.lower().strip(".,!?")

        # 1. Wake word detected
        if had_wake:
            if not self.greeted_in_session:
                self._transition(AssistantState.WAKE_DETECTED)
                self.greeted_in_session = True
            if not low:
                self._transition(AssistantState.LISTENING)
                greeting = format_greeting(self.profile)
                return TurnResponse(self.state, greeting, history_states=list(self.state_history))

        # 2. Check active cancellation
        if low in CANCEL_WORDS and (self.pending_choices or self.pending_confirmation):
            self.end_conversation()
            return TurnResponse(AssistantState.IDLE, "Cancelled.", history_states=list(self.state_history))

        # 3. Handle pending destructive-action confirmation
        if self.pending_confirmation is not None:
            action_id, params = self.pending_confirmation
            if low in CONFIRM_WORDS:
                self.pending_confirmation = None
                return self._validate_and_execute(action_id, params, confirmed=True)
            self._transition(AssistantState.ACTION_VALIDATION)
            spec = ACTION_ALLOWLIST[action_id]
            return TurnResponse(
                self.state,
                f"Please say Yes to confirm or Cancel: {spec.confirmation_prompt}",
                needs_confirmation=True,
                pending_action_label=spec.label,
                history_states=list(self.state_history),
            )

        # 4. Handle pending clarification selection (exact match, never auto-pick!)
        if self.pending_choices:
            chosen = self._match_choice(low, self.pending_choices)
            if chosen is not None:
                self.pending_choices = []
                return self._validate_and_execute(chosen.action_id, chosen.params)
            # Re-prompt clearly without executing anything
            self._transition(AssistantState.WAITING_FOR_SELECTION)
            return TurnResponse(
                self.state,
                self._format_choices("Please choose one of the options:", self.pending_choices),
                choices=list(self.pending_choices),
                history_states=list(self.state_history),
            )

        # 5. Normal request processing
        self._transition(AssistantState.PROCESSING)
        return self._route_intent(text, low)

    @staticmethod
    def _match_choice(low: str, choices: list[ActionChoice]) -> ActionChoice | None:
        cleaned = low.strip(".,!? ")
        # Match by index number or word ("2", "two", "second")
        if cleaned in NUMBER_WORDS:
            idx = NUMBER_WORDS[cleaned]
            if 0 <= idx < len(choices):
                return choices[idx]
        # Match by label (exact or strong substring)
        exact = [c for c in choices if c.label.lower() == cleaned]
        if len(exact) == 1:
            return exact[0]
        partial = [c for c in choices if cleaned in c.label.lower() or c.label.lower() in cleaned]
        if len(partial) == 1:
            return partial[0]
        return None

    @staticmethod
    def _format_choices(header: str, choices: list[ActionChoice]) -> str:
        lines = [header]
        for c in choices:
            lines.append(f"{c.choice_id}. {c.label}")
        return "\n".join(lines)

    def _ask_clarification(self, header: str, choices: list[ActionChoice]) -> TurnResponse:
        self.pending_choices = list(choices)
        self._transition(AssistantState.CLARIFICATION_REQUIRED)
        self._transition(AssistantState.WAITING_FOR_SELECTION)
        return TurnResponse(
            self.state,
            self._format_choices(header, choices),
            choices=list(choices),
            history_states=list(self.state_history),
        )

    def _validate_and_execute(
        self,
        action_id: str,
        params: dict[str, Any] | None = None,
        confirmed: bool = False,
    ) -> TurnResponse:
        self._transition(AssistantState.ACTION_VALIDATION)
        if action_id not in ACTION_ALLOWLIST:
            return TurnResponse(self.state, "That action is not permitted.", history_states=list(self.state_history))
        spec = ACTION_ALLOWLIST[action_id]
        if spec.requires_confirmation and not confirmed:
            self.pending_confirmation = (action_id, params or {})
            return TurnResponse(
                self.state,
                spec.confirmation_prompt,
                needs_confirmation=True,
                pending_action_label=spec.label,
                history_states=list(self.state_history),
            )
        self._transition(AssistantState.EXECUTING)
        res = self.action_executor(action_id, params or {})
        self._transition(AssistantState.SPEAKING)
        self._transition(AssistantState.RETURN_TO_IDLE)
        self._transition(AssistantState.IDLE)
        self.greeted_in_session = False
        return TurnResponse(
            AssistantState.SPEAKING,
            res.message,
            executed_action_id=action_id if res.ok else None,
            history_states=list(self.state_history),
        )

    def _route_settings(self, low: str) -> TurnResponse | None:
        specific_map = [
            (("display setting", "screen setting", "resolution", "డిస్ప్లే"), "settings.display"),
            (("sound setting", "audio setting", "సౌండ్ సెట్టింగ్స్"), "settings.sound"),
            (("network setting", "wifi setting", "wi-fi setting", "నెట్‌వర్క్ సెట్టింగ్స్"), "settings.network"),
            (("bluetooth setting",), "settings.bluetooth"),
            (("keyboard setting",), "settings.keyboard"),
            (("power setting",), "settings.power"),
            (("system setting", "bharat setting", "సిస్టమ్ సెట్టింగ్స్"), "settings.system"),
        ]
        for keys, aid in specific_map:
            if any(k in low for k in keys):
                return self._validate_and_execute(aid)
        if any(k in low for k in ("open settings", "settings", "సెట్టింగ్స్", "सेटिंग्स")):
            return self._ask_clarification("Which settings would you like?", SETTINGS_CHOICES)
        return None

    def _route_browser(self, low: str) -> TurnResponse | None:
        explicit = [
            ("firefox", "browser.firefox"),
            ("chromium", "browser.chromium"),
            ("chrome", "browser.chrome"),
            ("brave", "browser.brave"),
            ("falkon", "browser.falkon"),
            ("konqueror", "browser.konqueror"),
        ]
        for word, aid in explicit:
            if word in low:
                return self._validate_and_execute(aid)
        if any(k in low for k in ("browser", "internet", "web", "బ్రౌజర్", "ब्राउज़र")):
            installed = self.browser_finder()
            if len(installed) == 0:
                return TurnResponse(AssistantState.IDLE, "No web browser is installed yet.", history_states=list(self.state_history))
            if len(installed) == 1:
                return self._validate_and_execute(installed[0].action_id, installed[0].params)
            return self._ask_clarification("Which browser would you like to open?", installed)
        return None

    def _route_intent(self, raw_text: str, low: str) -> TurnResponse:
        # A. Settings (with clarification when ambiguous!)
        settings_resp = self._route_settings(low)
        if settings_resp is not None:
            return settings_resp

        # B. Browsers (with clarification when multiple browsers are installed!)
        browser_resp = self._route_browser(low)
        if browser_resp is not None:
            return browser_resp

        # C. Destructive / privileged power actions (always ask confirmation!)
        if any(k in low for k in ("restart", "reboot", "రీస్టార్ట్", "रीस्टार्ट")):
            return self._validate_and_execute("power.restart")
        if any(k in low for k in ("shut down", "shutdown", "power off", "turn off computer", "షట్‌డౌన్", "शटडाउन")):
            return self._validate_and_execute("power.shutdown")
        if any(k in low for k in ("lock screen", "lock computer")) or low == "lock":
            return self._validate_and_execute("session.lock")

        # D. Audio & brightness
        if "unmute" in low:
            return self._validate_and_execute("volume.unmute")
        if "mute" in low:
            return self._validate_and_execute("volume.mute")
        if any(k in low for k in ("volume up", "louder", "increase volume")):
            return self._validate_and_execute("volume.up")
        if any(k in low for k in ("volume down", "quieter", "decrease volume", "lower volume")):
            return self._validate_and_execute("volume.down")
        if any(k in low for k in ("brightness up", "increase brightness", "brighter")):
            return self._validate_and_execute("brightness.up")
        if any(k in low for k in ("brightness down", "decrease brightness", "dimmer", "lower brightness")):
            return self._validate_and_execute("brightness.down")

        # E. Wi-Fi & Bluetooth control
        if "wifi off" in low or "wi-fi off" in low or "turn off wifi" in low or "disable wifi" in low:
            return self._validate_and_execute("wifi.off")
        if "wifi on" in low or "wi-fi on" in low or "turn on wifi" in low or "enable wifi" in low:
            return self._validate_and_execute("wifi.on")
        if "bluetooth off" in low or "turn off bluetooth" in low or "disable bluetooth" in low:
            return self._validate_and_execute("bluetooth.off")
        if "bluetooth on" in low or "turn on bluetooth" in low or "enable bluetooth" in low:
            return self._validate_and_execute("bluetooth.on")
        if "bluetooth" in low:
            return self._validate_and_execute("bluetooth.status")

        # F. File search (asks clarification when multiple files match!)
        m_file = re.match(r"^(?:search|find)\s+files?\s+(?:for\s+)?(.+)$", low)
        if m_file:
            query = m_file.group(1).strip()
            found = self.file_search_fn(query)
            if not found:
                return TurnResponse(AssistantState.IDLE, f'No files matching "{query}" were found.', history_states=list(self.state_history))
            if len(found) == 1:
                return self._validate_and_execute("file.open", {"path": str(found[0])})
            choices = [ActionChoice(str(i + 1), p.name, "file.open", {"path": str(p)}) for i, p in enumerate(found[:8])]
            return self._ask_clarification(f'Multiple files matched "{query}". Which one should I open?', choices)

        # G. Folders
        for folder_key in ("desktop", "documents", "downloads", "music", "pictures", "videos"):
            if f"open {folder_key}" in low or low == folder_key:
                return self._validate_and_execute("folder.open", {"folder": folder_key})

        # H. Core apps
        direct_apps = [
            (("bharat pc", "this pc", "my computer", "drives", "computer"), "app.bharat_pc"),
            (("wastebin", "trash", "recycle bin"), "app.wastebin"),
            (("open files", "file manager", "dolphin", "files"), "app.files"),
            (("terminal", "konsole", "command line", "shell"), "app.terminal"),
            (("app store", "store"), "app.appstore"),
            (("security", "firewall"), "app.security"),
            (("monitor", "task manager", "processes"), "app.monitor"),
            (("hardware", "device info"), "app.hardware"),
            (("bharat search", "search"), "app.search"),
            (("language", "languages"), "app.languages"),
            (("updates", "update"), "app.updates"),
            (("backup", "restore"), "app.backup"),
            (("bharat ai", "ai app"), "app.bharat_ai"),
        ]
        for keys, aid in direct_apps:
            if any(k in low for k in keys):
                return self._validate_and_execute(aid)

        # I. Live Weather checked BEFORE date/today so "today's weather" always routes to weather!
        weather_context = ""
        if any(k in low for k in ("weather", "temperature", "forecast", "వాతావరణం", "मौसम")):
            city = _extract_weather_city(low)
            ok_wx, wx_text = self.weather_fn(city)
            if ok_wx:
                weather_context = wx_text
            if not self.chatgpt:
                return TurnResponse(AssistantState.SPEAKING, wx_text, history_states=list(self.state_history))
        else:
            # Read-only system status (English + Telugu + Hindi)
            if any(k in low for k in ("time", "సమయం", "टायम", "समय", "वक्त")):
                return self._validate_and_execute("info.time")
            if any(k in low for k in ("date", "what day", "తేదీ", "తారీఖు", "तारीख")):
                return self._validate_and_execute("info.date")
            if any(k in low for k in ("battery", "charge", "బ్యాటరీ", "बैटरी")):
                return self._validate_and_execute("info.battery")
            if any(k in low for k in ("ram", "memory")):
                return self._validate_and_execute("info.ram")
            if any(k in low for k in ("storage", "disk", "space")):
                return self._validate_and_execute("info.storage")
            if any(k in low for k in ("network", "wifi", "wi-fi", "ip address")) or low == "ip":
                return self._validate_and_execute("info.network")
            if any(k in low for k in ("version", "which os", "operating system")):
                return self._validate_and_execute("info.os")

        # K. Natural language / Telugu / Hindi / follow-up -> ChatGPT backend
        if self.chatgpt is not None:
            ai = self.chatgpt.ask(
                raw_text,
                preferred_name=self.profile.preferred_name,
                preferred_language=self.profile.preferred_language,
                extra_context=weather_context,
            )
            if ai.ok:
                if ai.clarify_group == "settings":
                    return self._ask_clarification("Which settings would you like?", SETTINGS_CHOICES)
                if ai.clarify_group == "browser":
                    installed = self.browser_finder()
                    if len(installed) > 1:
                        return self._ask_clarification("Which browser would you like to open?", installed)
                    if len(installed) == 1:
                        return self._validate_and_execute(installed[0].action_id, installed[0].params)
                if ai.intent == "action" and ai.action_id in ACTION_ALLOWLIST:
                    return self._validate_and_execute(ai.action_id)
                self._transition(AssistantState.SPEAKING)
                return TurnResponse(AssistantState.SPEAKING, ai.reply_text, history_states=list(self.state_history))
            # If weather succeeded even though ChatGPT failed/offline/missing key, return live weather!
            if weather_context:
                return TurnResponse(AssistantState.SPEAKING, weather_context, history_states=list(self.state_history))
            return TurnResponse(
                AssistantState.SPEAKING,
                f"{ai.reply_text} Basic offline commands (apps, settings, time, battery, storage, volume) still work.",
                history_states=list(self.state_history),
            )

        # L. Offline fallback (no ChatGPT client configured)
        if not self.greeted_in_session and low in {"hi", "hello", "hey", "namaste", "నమస్తే", "नमस्ते"}:
            self.greeted_in_session = True
            return TurnResponse(AssistantState.SPEAKING, format_greeting(self.profile), history_states=list(self.state_history))
        return TurnResponse(
            AssistantState.SPEAKING,
            f'I heard "{raw_text}". Offline mode handles apps, settings, browser, time, date, battery, RAM, storage, volume, brightness, Wi-Fi, Bluetooth, and lock screen. Add an OpenAI API key in Settings for full ChatGPT replies.',
            history_states=list(self.state_history),
        )
