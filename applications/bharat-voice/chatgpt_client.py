"""Secure OpenAI ChatGPT backend + live weather helper for BHARAT Voice AI.

Security rules:
  - API credentials live ONLY in KWallet / Secret Service (reuses SecretKeyStore pattern).
  - API keys are NEVER logged, printed, written to plaintext JSON, or exposed to QML.
  - Continuous microphone audio is NEVER sent to OpenAI.
  - Only HTTPS endpoints are accepted (HTTP localhost only for Ollama dev testing).
  - AI responses can ONLY select allowlisted action IDs — never shell commands.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

from actions import ACTION_ALLOWLIST

DEFAULT_OPENAI_ENDPOINT = "https://api.openai.com/v1/chat/completions"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_WHISPER_ENDPOINT = "https://api.openai.com/v1/audio/transcriptions"
SECRET_SERVICE_NAME = "bharat-voice-openai"
SECRET_ACCOUNT_NAME = "api_key"
LOCALHOST_HOSTS = {"localhost", "127.0.0.1", "::1"}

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


def validate_https_endpoint(raw_url: str) -> str:
    url = (raw_url or "").strip()
    if not url:
        raise ValueError("Endpoint URL cannot be empty.")
    parsed = urllib.parse.urlparse(url)
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        raise ValueError("Endpoint must use https:// (or http:// for localhost only).")
    if not parsed.netloc or not parsed.hostname:
        raise ValueError("Endpoint URL must include a valid host.")
    if parsed.username or parsed.password:
        raise ValueError("Endpoint URL must not embed credentials.")
    if scheme == "http" and parsed.hostname.lower() not in LOCALHOST_HOSTS:
        raise ValueError("Remote API endpoints must use HTTPS.")
    return url


class OpenAIKeyStore:
    """Store OpenAI API keys in KWallet / Freedesktop Secret Service (never plaintext disk)."""

    def __init__(self) -> None:
        self._session_mem = ""

    @staticmethod
    def _collection():
        import secretstorage  # type: ignore[import-not-found]

        bus = secretstorage.dbus_init()
        col = secretstorage.get_default_collection(bus)
        if col.is_locked():
            col.unlock()
        return col

    def get_key(self) -> str:
        try:
            col = self._collection()
            for svc in (SECRET_SERVICE_NAME, "bharat-ai"):
                items = list(col.search_items({"application": svc, "account": SECRET_ACCOUNT_NAME}))
                if items:
                    if items[0].is_locked():
                        items[0].unlock()
                    return items[0].get_secret().decode("utf-8")
        except Exception:
            pass
        if shutil.which("secret-tool"):
            for svc in (SECRET_SERVICE_NAME, "bharat-ai"):
                p = subprocess.run(
                    ["secret-tool", "lookup", "application", svc, "account", SECRET_ACCOUNT_NAME],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                if p.returncode == 0 and p.stdout.strip():
                    return p.stdout.strip()
        return self._session_mem

    def has_key(self) -> bool:
        return bool(self.get_key())

    def set_key(self, api_key: str) -> tuple[bool, str]:
        cleaned = (api_key or "").strip()
        if not cleaned:
            return self.clear_key()
        self._session_mem = cleaned
        try:
            col = self._collection()
            col.create_item(
                "Bharat Voice OpenAI API Key",
                {"application": SECRET_SERVICE_NAME, "account": SECRET_ACCOUNT_NAME},
                cleaned.encode("utf-8"),
                replace=True,
            )
            return True, "OpenAI API key stored securely in KWallet / Secret Service."
        except Exception:
            pass
        if shutil.which("secret-tool"):
            p = subprocess.run(
                [
                    "secret-tool",
                    "store",
                    "--label=Bharat Voice OpenAI API Key",
                    "application",
                    SECRET_SERVICE_NAME,
                    "account",
                    SECRET_ACCOUNT_NAME,
                ],
                input=cleaned,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if p.returncode == 0:
                return True, "OpenAI API key stored securely via secret-tool."
        return False, "Secret Service unavailable; key held in memory only for this session."

    def clear_key(self) -> tuple[bool, str]:
        self._session_mem = ""
        try:
            col = self._collection()
            for item in col.search_items({"application": SECRET_SERVICE_NAME, "account": SECRET_ACCOUNT_NAME}):
                item.delete()
        except Exception:
            pass
        if shutil.which("secret-tool"):
            subprocess.run(
                ["secret-tool", "clear", "application", SECRET_SERVICE_NAME, "account", SECRET_ACCOUNT_NAME],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        return True, "OpenAI API key cleared."


@dataclass(frozen=True)
class ChatReply:
    ok: bool
    reply_text: str
    intent: str = "chat"
    action_id: str | None = None
    clarify_group: str | None = None
    error: str = ""


def fetch_live_weather(city: str = "") -> tuple[bool, str]:
    """Fetch live weather via HTTPS Open-Meteo API (no API key required)."""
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
            # IP-based coarse city lookup over HTTPS; honest fallback to asking city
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
    """Secure OpenAI Chat Completions client with bounded history, retries, and allowlisted intents."""

    def __init__(
        self,
        endpoint: str = DEFAULT_OPENAI_ENDPOINT,
        model: str = DEFAULT_OPENAI_MODEL,
        key_store: OpenAIKeyStore | None = None,
        timeout: int = 20,
        max_history_turns: int = 10,
    ) -> None:
        self.endpoint = validate_https_endpoint(endpoint)
        self.model = (model or DEFAULT_OPENAI_MODEL).strip()
        self.key_store = key_store or OpenAIKeyStore()
        self.timeout = timeout
        self.max_history_turns = max_history_turns
        self._history: list[dict[str, str]] = []

    def clear_history(self) -> None:
        self._history.clear()

    def history_count(self) -> int:
        return len(self._history)

    def ask(
        self,
        user_text: str,
        preferred_name: str,
        preferred_language: str = "en",
        extra_context: str = "",
    ) -> ChatReply:
        """Send authorized text + bounded context to OpenAI and validate structured JSON output."""
        api_key = self.key_store.get_key()
        if not api_key and urllib.parse.urlparse(self.endpoint).hostname not in LOCALHOST_HOSTS:
            return ChatReply(
                ok=False,
                reply_text="ChatGPT API key is not configured yet. Add your OpenAI key in Voice AI Settings.",
                error="missing_api_key",
            )

        lang_name = {"te": "Telugu", "hi": "Hindi", "en": "English"}.get(preferred_language, "English")
        allowed_ids = sorted(ACTION_ALLOWLIST.keys())
        sys_prompt = (
            f"You are Bharat Voice AI, a friendly, concise native assistant on BHARAT OS. "
            f"Address the user as {preferred_name}. Reply in {lang_name} (matching the user's language if Telugu/Hindi/English). "
            "Respond strictly as a JSON object with keys: "
            '{"reply": string, "intent": "chat"|"action"|"clarify", "action_id": string|null, "clarify_group": "settings"|"browser"|null}. '
            f"Allowed action_id values ONLY: {allowed_ids}. "
            "Never output shell commands. If user says 'open settings' vaguely, set intent='clarify' and clarify_group='settings'. "
            "If user says 'open browser' vaguely, set intent='clarify' and clarify_group='browser'."
        )
        if extra_context:
            sys_prompt += f"\nLive system data you must use faithfully: {extra_context}"

        messages: list[dict[str, str]] = [{"role": "system", "content": sys_prompt}]
        messages.extend(self._history[-(self.max_history_turns * 2) :])
        messages.append({"role": "user", "content": user_text})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.4,
            "max_tokens": 300,
        }
        # OpenAI native JSON mode when hitting api.openai.com
        if "api.openai.com" in self.endpoint:
            payload["response_format"] = {"type": "json_object"}

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        raw_body = json.dumps(payload).encode("utf-8")
        last_err = ""
        for attempt in range(2):
            req = urllib.request.Request(self.endpoint, data=raw_body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                content = body.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                parsed = self._parse_structured(content)
                # Keep bounded conversation history
                self._history.append({"role": "user", "content": user_text})
                self._history.append({"role": "assistant", "content": parsed.reply_text})
                if len(self._history) > self.max_history_turns * 2:
                    self._history = self._history[-(self.max_history_turns * 2) :]
                return parsed
            except urllib.error.HTTPError as exc:
                if exc.code == 401:
                    return ChatReply(False, "Invalid OpenAI API key. Please update it in Settings.", error="unauthorized")
                if exc.code in {429, 500, 502, 503, 504} and attempt == 0:
                    last_err = f"HTTP {exc.code}"
                    time.sleep(0.8)
                    continue
                return ChatReply(False, f"AI service error (HTTP {exc.code}).", error=f"http_{exc.code}")
            except urllib.error.URLError:
                if attempt == 0:
                    last_err = "network_unreachable"
                    time.sleep(0.4)
                    continue
                return ChatReply(False, "No internet connection — using offline commands.", error="offline")
            except TimeoutError:
                if attempt == 0:
                    last_err = "timeout"
                    continue
                return ChatReply(False, "AI request timed out.", error="timeout")
            except Exception:
                return ChatReply(False, "Unexpected response from AI service.", error="parse_error")

        return ChatReply(False, f"AI service unavailable ({last_err}).", error=last_err)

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
