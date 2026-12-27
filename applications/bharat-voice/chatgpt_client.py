"""Voice Assistant adapter delegating directly to shared `bharat_common.ai_provider`.

Ensures Bharat AI Assistant and Bharat Voice Assistant share ONE provider manager,
ONE configuration (`~/.config/bharatos/ai.json`), ONE KDE Wallet / Secret Service
credential store, official OpenAI Responses API (`https://api.openai.com/v1/responses`),
local Ollama fallback (always disclosed, never silent), and Telugu/English/Hindi auto-detection.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

from actions import ACTION_ALLOWLIST
from bharat_common.ai_provider import (
    DEFAULT_OLLAMA_ENDPOINT,
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OPENAI_ENDPOINT,
    DEFAULT_OPENAI_MODEL,
    AIProviderManager,
    SecretKeyStore,
    detect_language,
    validate_ai_endpoint,
)

# Backward-compatible aliases used by existing Sprint 9 callers & tests
validate_https_endpoint = validate_ai_endpoint
DEFAULT_WHISPER_ENDPOINT = "https://api.openai.com/v1/audio/transcriptions"


class OpenAIKeyStore(SecretKeyStore):
    """Unified KDE Wallet / Secret Service key store shared with Bharat AI Assistant."""

    def has_key(self) -> bool:
        return bool(self.get_key())


WMO_CODES = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "foggy",
    48: "rime fog",
    51: "light drizzle",
    53: "moderate drizzle",
    55: "dense drizzle",
    61: "slight rain",
    63: "moderate rain",
    65: "heavy rain",
    71: "slight snow",
    80: "rain showers",
    95: "thunderstorm",
}


@dataclass(frozen=True)
class ChatReply:
    ok: bool
    reply_text: str
    intent: str = "chat"
    action_id: str | None = None
    clarify_group: str | None = None
    provider: str = ""
    used_fallback: bool = False
    fallback_notice: str = ""
    error: str = ""


def fetch_live_weather(city: str = "") -> tuple[bool, str]:
    """Fetch live weather via keyless HTTPS Open-Meteo API."""
    try:
        lat, lon, label = None, None, city.strip()
        if label:
            geo_url = (
                "https://geocoding-api.open-meteo.com/v1/search?name="
                + urllib.parse.quote(label)
                + "&count=1&language=en&format=json"
            )
            with urllib.request.urlopen(geo_url, timeout=6) as resp:
                geo = json.loads(resp.read().decode("utf-8"))
            results = geo.get("results") or []
            if results:
                lat = results[0]["latitude"]
                lon = results[0]["longitude"]
                label = results[0].get("name") or label
        else:
            with urllib.request.urlopen("https://ipwho.is/", timeout=5) as resp:
                ipinfo = json.loads(resp.read().decode("utf-8"))
            if ipinfo.get("success"):
                lat = ipinfo.get("latitude")
                lon = ipinfo.get("longitude")
                label = ipinfo.get("city") or ipinfo.get("region") or "your location"
        if lat is None or lon is None:
            return False, "Tell me your city name to check live weather."

        wx_url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            "&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
        )
        with urllib.request.urlopen(wx_url, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cur = data.get("current") or {}
        temp = cur.get("temperature_2m")
        hum = cur.get("relative_humidity_2m")
        wind = cur.get("wind_speed_10m")
        cond = WMO_CODES.get(int(cur.get("weather_code", -1)), "variable conditions")
        return True, f"Weather in {label}: {temp}°C, {cond}, humidity {hum}%, wind {wind} km/h."
    except Exception:
        return False, "Unable to reach the live weather service right now (offline or network blocked)."


class ChatGPTClient:
    """Thin voice-intent adapter around the shared `AIProviderManager`."""

    def __init__(
        self,
        endpoint: str = DEFAULT_OPENAI_ENDPOINT,
        model: str = DEFAULT_OPENAI_MODEL,
        key_store: OpenAIKeyStore | None = None,
        timeout: int = 25,
        max_history_turns: int = 10,
        manager: AIProviderManager | None = None,
    ) -> None:
        self.key_store = key_store or OpenAIKeyStore()
        self.manager = manager or AIProviderManager(key_store=self.key_store)
        if endpoint:
            self.manager.cfg["openai_endpoint"] = validate_https_endpoint(endpoint)
        if model:
            self.manager.cfg["openai_model"] = model.strip()
        self.manager.cfg["request_timeout"] = timeout
        self.manager.cfg["max_history_turns"] = max_history_turns

    @property
    def endpoint(self) -> str:
        return str(self.manager.cfg["openai_endpoint"])

    @endpoint.setter
    def endpoint(self, value: str) -> None:
        self.manager.cfg["openai_endpoint"] = validate_https_endpoint(value)

    @property
    def model(self) -> str:
        return str(self.manager.cfg["openai_model"])

    @model.setter
    def model(self, value: str) -> None:
        self.manager.cfg["openai_model"] = (value or DEFAULT_OPENAI_MODEL).strip()

    def clear_history(self) -> None:
        self.manager.clear_history()

    def history_count(self) -> int:
        return self.manager.history_count()

    def ask(
        self,
        user_text: str,
        preferred_name: str,
        preferred_language: str = "auto",
        extra_context: str = "",
    ) -> ChatReply:
        """Ask the shared provider manager with strict JSON allowlist instructions."""
        detected = detect_language(user_text, fallback="en" if preferred_language == "auto" else preferred_language)
        lang_name = {"te": "Telugu", "hi": "Hindi", "en": "English"}.get(detected, "English")
        allowed_ids = sorted(ACTION_ALLOWLIST.keys())
        instructions = (
            f"You are Bharat Voice AI, a concise native assistant on BHARAT OS. "
            f"Address the user as {preferred_name}. Reply in {lang_name}. "
            "Respond strictly as a JSON object with keys: "
            '{"reply": string, "intent": "chat"|"action"|"clarify", "action_id": string|null, "clarify_group": "settings"|"browser"|null}. '
            f"Allowed action_id values ONLY: {allowed_ids}. "
            "Never output shell commands. If user says 'open settings' vaguely, set intent='clarify' and clarify_group='settings'. "
            "If user says 'open browser' vaguely, set intent='clarify' and clarify_group='browser'."
        )
        resp = self.manager.ask(
            user_text=user_text,
            preferred_name=preferred_name,
            preferred_language=detected,
            instructions_override=instructions,
            extra_context=extra_context,
            max_output_tokens=300,
        )
        if not resp.ok:
            return ChatReply(
                ok=False,
                reply_text=resp.reply_text,
                provider=resp.provider,
                error=resp.error,
            )
        parsed = self._parse_structured(resp.reply_text)
        reply_text = parsed.reply_text
        if resp.used_fallback and resp.fallback_notice:
            reply_text = f"[{resp.fallback_notice}]\n{reply_text}"
        return ChatReply(
            ok=True,
            reply_text=reply_text,
            intent=parsed.intent,
            action_id=parsed.action_id,
            clarify_group=parsed.clarify_group,
            provider=resp.provider,
            used_fallback=resp.used_fallback,
            fallback_notice=resp.fallback_notice,
        )

    @staticmethod
    def _parse_structured(content: str) -> ChatReply:
        """Strictly parse JSON intent and reject any action_id not in ACTION_ALLOWLIST."""
        try:
            obj: Any = json.loads(content)
            if isinstance(obj, dict):
                reply = str(obj.get("reply") or "").strip() or "Okay."
                intent = str(obj.get("intent") or "chat").lower()
                action_id = obj.get("action_id")
                clarify_group = obj.get("clarify_group")
                if action_id is not None:
                    action_id = str(action_id).strip()
                    if action_id not in ACTION_ALLOWLIST:
                        action_id = None
                        intent = "chat"
                if clarify_group not in {"settings", "browser", None}:
                    clarify_group = None
                return ChatReply(True, reply, intent=intent, action_id=action_id, clarify_group=clarify_group)
        except json.JSONDecodeError:
            pass
        return ChatReply(True, content or "Okay.", intent="chat")


__all__ = [
    "ChatGPTClient",
    "ChatReply",
    "DEFAULT_OLLAMA_ENDPOINT",
    "DEFAULT_OLLAMA_MODEL",
    "DEFAULT_OPENAI_ENDPOINT",
    "DEFAULT_OPENAI_MODEL",
    "OpenAIKeyStore",
    "fetch_live_weather",
    "validate_https_endpoint",
]
