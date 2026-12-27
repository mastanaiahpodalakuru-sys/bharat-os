"""Shared AI Provider Manager for BHARAT OS (OpenAI Responses API + Ollama Local AI).

Single source of truth used by BOTH Bharat AI Assistant and Bharat Voice Assistant.

Security rules:
  - Official OpenAI Responses API: https://api.openai.com/v1/responses (HTTP Bearer auth).
  - Remote endpoints MUST use HTTPS; HTTP allowed only for localhost/127.0.0.1/::1.
  - API keys live ONLY in KDE Wallet / Secret Service (never plaintext files, logs, or QML).
  - Fallback from OpenAI -> Ollama is ALWAYS explicitly surfaced (never silent).
  - Zero shell execution from AI responses.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import load_json_config, read_os_release, save_json_config, xdg_config_dir

AI_CFG_FILE = "ai.json"
DEFAULT_OPENAI_ENDPOINT = "https://api.openai.com/v1/responses"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
OPENAI_MODELS = ("gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1")
DEFAULT_OLLAMA_ENDPOINT = "http://127.0.0.1:11434/api/generate"
DEFAULT_OLLAMA_MODEL = "llama3.2"
LOCALHOST_HOSTS = {"localhost", "127.0.0.1", "::1"}
SECRET_SERVICE_NAME = "bharat-ai"
SECRET_ACCOUNT_NAME = "api_key"
LEGACY_VOICE_SERVICE_NAME = "bharat-voice-openai"

DEFAULT_AI_CFG: dict[str, Any] = {
    "preferred_provider": "openai",
    "fallback_to_ollama": True,
    "openai_endpoint": DEFAULT_OPENAI_ENDPOINT,
    "openai_model": DEFAULT_OPENAI_MODEL,
    "ollama_endpoint": DEFAULT_OLLAMA_ENDPOINT,
    "ollama_model": DEFAULT_OLLAMA_MODEL,
    "request_timeout": 25,
    # Kept synchronized for legacy readers
    "mode": "openai_responses",
    "endpoint": DEFAULT_OPENAI_ENDPOINT,
    "model": DEFAULT_OPENAI_MODEL,
}


def validate_ai_endpoint(raw_url: str) -> str:
    """Require HTTPS for remote hosts; allow HTTP only on localhost/127.0.0.1/::1."""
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
    host = parsed.hostname.lower()
    if scheme == "http" and host not in LOCALHOST_HOSTS:
        raise ValueError("Remote AI endpoints must use HTTPS (http:// is allowed only for localhost/127.0.0.1).")
    return url


def detect_language(text: str, fallback: str = "en") -> str:
    """Detect Telugu, Hindi, or English from input script."""
    sample = text or ""
    if re.search(r"[\u0C00-\u0C7F]", sample):
        return "te"
    if re.search(r"[\u0900-\u097F]", sample):
        return "hi"
    return fallback if fallback in {"en", "te", "hi"} else "en"


class SecretKeyStore:
    """Store OpenAI API keys in KDE Wallet / Freedesktop Secret Service, never plaintext."""

    def __init__(self) -> None:
        self._memory_fallback: str = ""

    @staticmethod
    def _secretstorage_collection():
        import secretstorage  # type: ignore[import-not-found]

        bus = secretstorage.dbus_init()
        collection = secretstorage.get_default_collection(bus)
        if collection.is_locked():
            collection.unlock()
        return collection

    def backend_name(self) -> str:
        try:
            self._secretstorage_collection()
            return "KDE Wallet / Secret Service"
        except Exception:
            pass
        try:
            import keyring  # type: ignore[import-not-found]

            if keyring.get_keyring() is not None:
                return "System Keyring"
        except Exception:
            pass
        if shutil.which("secret-tool"):
            return "libsecret (secret-tool)"
        return "Session memory only"

    def get_key(self) -> str:
        try:
            col = self._secretstorage_collection()
            for svc in (SECRET_SERVICE_NAME, LEGACY_VOICE_SERVICE_NAME):
                items = list(col.search_items({"application": svc, "account": SECRET_ACCOUNT_NAME}))
                if items:
                    if items[0].is_locked():
                        items[0].unlock()
                    return items[0].get_secret().decode("utf-8")
        except Exception:
            pass
        try:
            import keyring  # type: ignore[import-not-found]

            for svc in (SECRET_SERVICE_NAME, LEGACY_VOICE_SERVICE_NAME):
                val = keyring.get_password(svc, SECRET_ACCOUNT_NAME)
                if val:
                    return val
        except Exception:
            pass
        if shutil.which("secret-tool"):
            for svc in (SECRET_SERVICE_NAME, LEGACY_VOICE_SERVICE_NAME):
                proc = subprocess.run(
                    ["secret-tool", "lookup", "application", svc, "account", SECRET_ACCOUNT_NAME],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    return proc.stdout.strip()
        return self._memory_fallback

    def set_key(self, api_key: str) -> tuple[bool, str]:
        cleaned = (api_key or "").strip()
        if not cleaned:
            return self.clear_key()
        self._memory_fallback = cleaned
        try:
            col = self._secretstorage_collection()
            col.create_item(
                "Bharat AI OpenAI API Key",
                {"application": SECRET_SERVICE_NAME, "account": SECRET_ACCOUNT_NAME},
                cleaned.encode("utf-8"),
                replace=True,
            )
            return True, "API key saved securely in KDE Wallet / Secret Service."
        except Exception:
            pass
        try:
            import keyring  # type: ignore[import-not-found]

            keyring.set_password(SECRET_SERVICE_NAME, SECRET_ACCOUNT_NAME, cleaned)
            return True, "API key saved securely in system keyring."
        except Exception:
            pass
        if shutil.which("secret-tool"):
            proc = subprocess.run(
                [
                    "secret-tool",
                    "store",
                    "--label=Bharat AI OpenAI API Key",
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
            if proc.returncode == 0:
                return True, "API key saved securely via secret-tool."
        return False, "Secret Service unavailable; key held in session memory only (never written to disk)."

    def clear_key(self) -> tuple[bool, str]:
        self._memory_fallback = ""
        try:
            col = self._secretstorage_collection()
            for svc in (SECRET_SERVICE_NAME, LEGACY_VOICE_SERVICE_NAME):
                for item in col.search_items({"application": svc, "account": SECRET_ACCOUNT_NAME}):
                    item.delete()
        except Exception:
            pass
        try:
            import keyring  # type: ignore[import-not-found]

            for svc in (SECRET_SERVICE_NAME, LEGACY_VOICE_SERVICE_NAME):
                keyring.delete_password(svc, SECRET_ACCOUNT_NAME)
        except Exception:
            pass
        if shutil.which("secret-tool"):
            for svc in (SECRET_SERVICE_NAME, LEGACY_VOICE_SERVICE_NAME):
                subprocess.run(
                    ["secret-tool", "clear", "application", svc, "account", SECRET_ACCOUNT_NAME],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
        return True, "API key cleared from credential store."


def _save_secure_config(cfg: dict[str, Any]) -> None:
    clean = {k: v for k, v in cfg.items() if k != "api_key"}
    path = save_json_config(AI_CFG_FILE, clean)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def load_sanitized_ai_config(secret_store: SecretKeyStore) -> dict[str, Any]:
    """Load AI config, migrate any legacy plaintext api_key, and sanitize URLs."""
    raw = load_json_config(AI_CFG_FILE, DEFAULT_AI_CFG)
    had_plaintext = "api_key" in raw
    legacy_key = str(raw.pop("api_key", "") or "").strip()

    pref = str(raw.get("preferred_provider") or "").strip().lower()
    if pref not in {"openai", "ollama"}:
        legacy_ep = str(raw.get("endpoint") or "")
        pref = "ollama" if "11434" in legacy_ep or "/api/generate" in legacy_ep else "openai"

    openai_ep = str(raw.get("openai_endpoint") or (raw.get("endpoint") if pref == "openai" and "11434" not in str(raw.get("endpoint", "")) else DEFAULT_OPENAI_ENDPOINT)).strip()
    try:
        openai_ep = validate_ai_endpoint(openai_ep)
    except ValueError:
        openai_ep = DEFAULT_OPENAI_ENDPOINT

    ollama_ep = str(raw.get("ollama_endpoint") or (raw.get("endpoint") if "/api/generate" in str(raw.get("endpoint", "")) else DEFAULT_OLLAMA_ENDPOINT)).strip()
    try:
        ollama_ep = validate_ai_endpoint(ollama_ep)
    except ValueError:
        ollama_ep = DEFAULT_OLLAMA_ENDPOINT

    openai_model = str(raw.get("openai_model") or (raw.get("model") if pref == "openai" else DEFAULT_OPENAI_MODEL)).strip() or DEFAULT_OPENAI_MODEL
    ollama_model = str(raw.get("ollama_model") or (raw.get("model") if pref == "ollama" else DEFAULT_OLLAMA_MODEL)).strip() or DEFAULT_OLLAMA_MODEL

    try:
        timeout = max(5, min(120, int(raw.get("request_timeout", 25))))
    except (TypeError, ValueError):
        timeout = 25

    fallback = bool(raw.get("fallback_to_ollama", True))
    sanitized: dict[str, Any] = {
        "preferred_provider": pref,
        "fallback_to_ollama": fallback,
        "openai_endpoint": openai_ep,
        "openai_model": openai_model,
        "ollama_endpoint": ollama_ep,
        "ollama_model": ollama_model,
        "request_timeout": timeout,
        "mode": "ollama" if pref == "ollama" else "openai_responses",
        "endpoint": ollama_ep if pref == "ollama" else openai_ep,
        "model": ollama_model if pref == "ollama" else openai_model,
    }
    if legacy_key:
        secret_store.set_key(legacy_key)
        _save_secure_config(sanitized)
    elif had_plaintext:
        _save_secure_config(sanitized)
    return sanitized


@dataclass(frozen=True)
class ProviderUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    def format_short(self) -> str:
        if self.total_tokens <= 0 and self.input_tokens <= 0 and self.output_tokens <= 0:
            return ""
        total = self.total_tokens or (self.input_tokens + self.output_tokens)
        return f"in: {self.input_tokens} | out: {self.output_tokens} | total: {total} tokens"


@dataclass(frozen=True)
class ProviderResponse:
    ok: bool
    provider: str  # "openai" | "ollama" | "none"
    model: str
    reply_text: str
    language: str = "en"
    used_fallback: bool = False
    fallback_notice: str = ""
    latency_ms: int = 0
    usage: ProviderUsage = field(default_factory=ProviderUsage)
    error: str = ""


@dataclass(frozen=True)
class ConnectionTestResult:
    ok: bool
    provider: str
    message: str
    latency_ms: int = 0
    usage: ProviderUsage = field(default_factory=ProviderUsage)


def _extract_responses_text(data: dict[str, Any]) -> str:
    """Extract reply text from an official OpenAI Responses API JSON payload."""
    if isinstance(data.get("output_text"), str) and data["output_text"].strip():
        return data["output_text"].strip()
    chunks: list[str] = []
    for item in data.get("output") or []:
        if not isinstance(item, dict):
            continue
        for block in item.get("content") or []:
            if isinstance(block, dict) and block.get("type") in {"output_text", "text"}:
                txt = str(block.get("text") or "").strip()
                if txt:
                    chunks.append(txt)
    if chunks:
        return "\n".join(chunks).strip()
    # Compatibility if user points at a /v1/chat/completions endpoint
    choices = data.get("choices") or []
    if choices and isinstance(choices[0], dict):
        msg = choices[0].get("message") or {}
        if isinstance(msg.get("content"), str):
            return msg["content"].strip()
    return ""


def _extract_responses_usage(data: dict[str, Any]) -> ProviderUsage:
    u = data.get("usage") or {}
    if not isinstance(u, dict):
        return ProviderUsage()
    inp = int(u.get("input_tokens") or u.get("prompt_tokens") or 0)
    out = int(u.get("output_tokens") or u.get("completion_tokens") or 0)
    tot = int(u.get("total_tokens") or (inp + out))
    return ProviderUsage(inp, out, tot)


def call_openai_responses(
    endpoint: str,
    model: str,
    api_key: str,
    instructions: str,
    history: list[dict[str, str]],
    user_text: str,
    timeout: int = 25,
    max_output_tokens: int = 500,
    language: str = "en",
) -> ProviderResponse:
    """Invoke the official OpenAI Responses API (POST /v1/responses) with Bearer auth."""
    validated = validate_ai_endpoint(endpoint)
    if not api_key:
        return ProviderResponse(
            ok=False,
            provider="openai",
            model=model,
            reply_text="OpenAI API key is not configured. Add a new key in KDE Wallet / Settings.",
            language=language,
            error="missing_api_key",
        )

    is_responses_api = "/v1/responses" in validated or "/responses" in validated
    if is_responses_api:
        input_items = [{"role": m["role"], "content": m["content"]} for m in history]
        input_items.append({"role": "user", "content": user_text})
        payload: dict[str, Any] = {
            "model": model,
            "instructions": instructions,
            "input": input_items,
            "max_output_tokens": max_output_tokens,
        }
    else:
        messages = [{"role": "system", "content": instructions}]
        messages.extend(history)
        messages.append({"role": "user", "content": user_text})
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_output_tokens,
        }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    body = json.dumps(payload).encode("utf-8")
    t0 = time.monotonic()

    for attempt in range(2):
        req = urllib.request.Request(validated, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            latency = int((time.monotonic() - t0) * 1000)
            text = _extract_responses_text(data) or "(empty response)"
            usage = _extract_responses_usage(data)
            return ProviderResponse(
                ok=True,
                provider="openai",
                model=str(data.get("model") or model),
                reply_text=text,
                language=language,
                latency_ms=latency,
                usage=usage,
            )
        except urllib.error.HTTPError as exc:
            err_detail = ""
            try:
                err_json = json.loads(exc.read().decode("utf-8", errors="ignore"))
                err_detail = str((err_json.get("error") or {}).get("message") or "").strip()
            except Exception:
                pass
            if exc.code == 401:
                return ProviderResponse(
                    False,
                    "openai",
                    model,
                    "Invalid OpenAI API key (HTTP 401). Please generate and save a new key.",
                    language=language,
                    error="unauthorized",
                )
            if exc.code == 404:
                return ProviderResponse(
                    False,
                    "openai",
                    model,
                    f"OpenAI model or endpoint not found (HTTP 404). {err_detail}".strip(),
                    language=language,
                    error="not_found",
                )
            if exc.code in {429, 500, 502, 503, 504} and attempt == 0:
                time.sleep(0.7)
                continue
            return ProviderResponse(
                False,
                "openai",
                model,
                f"OpenAI API error (HTTP {exc.code}). {err_detail}".strip(),
                language=language,
                error=f"http_{exc.code}",
            )
        except urllib.error.URLError as exc:
            if attempt == 0:
                time.sleep(0.4)
                continue
            return ProviderResponse(
                False,
                "openai",
                model,
                f"OpenAI unreachable (offline or network error: {exc.reason}).",
                language=language,
                error="network_unreachable",
            )
        except TimeoutError:
            if attempt == 0:
                continue
            return ProviderResponse(
                False,
                "openai",
                model,
                f"OpenAI request timed out after {timeout}s.",
                language=language,
                error="timeout",
            )
        except Exception:
            return ProviderResponse(
                False,
                "openai",
                model,
                "Unexpected error parsing OpenAI response.",
                language=language,
                error="parse_error",
            )

    return ProviderResponse(False, "openai", model, "OpenAI request failed.", language=language, error="failed")


def call_ollama_generate(
    endpoint: str,
    model: str,
    instructions: str,
    history: list[dict[str, str]],
    user_text: str,
    timeout: int = 25,
    language: str = "en",
) -> ProviderResponse:
    """Invoke local Ollama (/api/generate) preserving existing BHARAT OS behavior."""
    validated = validate_ai_endpoint(endpoint)
    prompt_parts = [instructions, ""]
    for m in history:
        role = "User" if m["role"] == "user" else "Assistant"
        prompt_parts.append(f"{role}: {m['content']}")
    prompt_parts.append(f"User: {user_text}")
    prompt_parts.append("Assistant:")

    payload = {
        "model": model or DEFAULT_OLLAMA_MODEL,
        "prompt": "\n".join(prompt_parts),
        "stream": False,
    }
    req = urllib.request.Request(
        validated,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        latency = int((time.monotonic() - t0) * 1000)
        text = str(data.get("response") or "").strip() or "(empty response)"
        inp = int(data.get("prompt_eval_count") or 0)
        out = int(data.get("eval_count") or 0)
        return ProviderResponse(
            ok=True,
            provider="ollama",
            model=str(data.get("model") or model),
            reply_text=text,
            language=language,
            latency_ms=latency,
            usage=ProviderUsage(inp, out, inp + out),
        )
    except urllib.error.HTTPError as exc:
        return ProviderResponse(
            False,
            "ollama",
            model,
            f"Ollama returned HTTP {exc.code}. Check that model '{model}' is pulled (`ollama pull {model}`).",
            language=language,
            error=f"ollama_http_{exc.code}",
        )
    except urllib.error.URLError as exc:
        return ProviderResponse(
            False,
            "ollama",
            model,
            f"Ollama local AI unreachable ({exc.reason}). Start it with `ollama serve`.",
            language=language,
            error="ollama_offline",
        )
    except TimeoutError:
        return ProviderResponse(
            False,
            "ollama",
            model,
            f"Ollama timed out after {timeout}s.",
            language=language,
            error="ollama_timeout",
        )
    except Exception:
        return ProviderResponse(False, "ollama", model, "Unexpected Ollama response error.", language=language, error="ollama_parse")


def test_openai_connection(endpoint: str, model: str, api_key: str, timeout: int = 15) -> ConnectionTestResult:
    resp = call_openai_responses(
        endpoint=endpoint,
        model=model,
        api_key=api_key,
        instructions="Reply briefly with OK.",
        history=[],
        user_text="Connection test",
        timeout=timeout,
        max_output_tokens=16,
    )
    if resp.ok:
        tok = f" ({resp.usage.format_short()})" if resp.usage.format_short() else ""
        return ConnectionTestResult(
            True,
            "openai",
            f"OpenAI connected ({resp.model}, {resp.latency_ms} ms){tok}.",
            latency_ms=resp.latency_ms,
            usage=resp.usage,
        )
    return ConnectionTestResult(False, "openai", resp.reply_text, latency_ms=resp.latency_ms)


def test_ollama_connection(endpoint: str, model: str, timeout: int = 8) -> ConnectionTestResult:
    try:
        validated = validate_ai_endpoint(endpoint)
    except ValueError as exc:
        return ConnectionTestResult(False, "ollama", str(exc))
    parsed = urllib.parse.urlparse(validated)
    tags_url = f"{parsed.scheme}://{parsed.netloc}/api/tags"
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(tags_url, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        latency = int((time.monotonic() - t0) * 1000)
        models = [str(m.get("name") or "") for m in data.get("models") or [] if isinstance(m, dict)]
        matched = any(m == model or m.startswith(f"{model}:") for m in models)
        if matched:
            return ConnectionTestResult(True, "ollama", f"Ollama connected ({model} available, {latency} ms).", latency_ms=latency)
        avail = ", ".join(models[:5]) if models else "none"
        return ConnectionTestResult(
            False,
            "ollama",
            f"Ollama running ({latency} ms), but model '{model}' not found. Installed: {avail}. Run `ollama pull {model}`.",
            latency_ms=latency,
        )
    except Exception as exc:
        return ConnectionTestResult(False, "ollama", f"Ollama unreachable at {tags_url} ({exc}). Start with `ollama serve`.")


class AIProviderManager:
    """Unified provider manager with explicit fallback, bounded context, and auto Telugu/English detection."""

    def __init__(self, key_store: SecretKeyStore | None = None) -> None:
        self.key_store = key_store or SecretKeyStore()
        self.cfg: dict[str, Any] = load_sanitized_ai_config(self.key_store)
        self._history: list[dict[str, str]] = []

    def reload_config(self) -> dict[str, Any]:
        self.cfg = load_sanitized_ai_config(self.key_store)
        return self.cfg

    def save_config(
        self,
        preferred_provider: str,
        fallback_to_ollama: bool,
        openai_endpoint: str,
        openai_model: str,
        ollama_endpoint: str,
        ollama_model: str,
        request_timeout: int = 25,
    ) -> dict[str, Any]:
        pref = "ollama" if preferred_provider == "ollama" else "openai"
        oai_ep = validate_ai_endpoint(openai_endpoint or DEFAULT_OPENAI_ENDPOINT)
        oll_ep = validate_ai_endpoint(ollama_endpoint or DEFAULT_OLLAMA_ENDPOINT)
        timeout = max(5, min(120, int(request_timeout)))
        self.cfg = {
            "preferred_provider": pref,
            "fallback_to_ollama": bool(fallback_to_ollama),
            "openai_endpoint": oai_ep,
            "openai_model": (openai_model or DEFAULT_OPENAI_MODEL).strip(),
            "ollama_endpoint": oll_ep,
            "ollama_model": (ollama_model or DEFAULT_OLLAMA_MODEL).strip(),
            "request_timeout": timeout,
            "mode": "ollama" if pref == "ollama" else "openai_responses",
            "endpoint": oll_ep if pref == "ollama" else oai_ep,
            "model": (ollama_model if pref == "ollama" else openai_model).strip(),
        }
        _save_secure_config(self.cfg)
        return self.cfg

    def clear_history(self) -> None:
        self._history.clear()

    def history_count(self) -> int:
        return len(self._history)

    def test_connection(self, provider: str | None = None) -> ConnectionTestResult:
        target = (provider or self.cfg["preferred_provider"]).lower()
        timeout = int(self.cfg.get("request_timeout", 25))
        if target == "ollama":
            return test_ollama_connection(self.cfg["ollama_endpoint"], self.cfg["ollama_model"], timeout=min(10, timeout))
        return test_openai_connection(
            self.cfg["openai_endpoint"],
            self.cfg["openai_model"],
            self.key_store.get_key(),
            timeout=min(15, timeout),
        )

    def ask(
        self,
        user_text: str,
        preferred_name: str = "",
        preferred_language: str = "auto",
        instructions_override: str = "",
        extra_context: str = "",
        max_output_tokens: int = 500,
    ) -> ProviderResponse:
        detected_lang = detect_language(user_text, fallback="en" if preferred_language == "auto" else preferred_language)
        lang_label = {"te": "Telugu", "hi": "Hindi", "en": "English"}.get(detected_lang, "English")
        os_name = read_os_release().get("PRETTY_NAME", "BHARAT OS 1.0")

        if instructions_override:
            instructions = instructions_override
        else:
            name_part = f" Address the user as {preferred_name}." if preferred_name else ""
            instructions = (
                f"You are Bharat AI Assistant running natively on {os_name}.{name_part} "
                f"Reply concisely and clearly in {lang_label}."
            )
        if extra_context:
            instructions += f"\nLive system data: {extra_context}"

        pref = self.cfg["preferred_provider"]
        timeout = int(self.cfg.get("request_timeout", 25))
        max_msgs = int(self.cfg.get("max_history_turns", 10)) * 2
        hist_slice = self._history[-max_msgs:]

        if pref == "openai":
            primary = call_openai_responses(
                endpoint=self.cfg["openai_endpoint"],
                model=self.cfg["openai_model"],
                api_key=self.key_store.get_key(),
                instructions=instructions,
                history=hist_slice,
                user_text=user_text,
                timeout=timeout,
                max_output_tokens=max_output_tokens,
                language=detected_lang,
            )
            if primary.ok:
                self._record_turn(user_text, primary.reply_text, max_msgs)
                return primary

            # Explicit, NEVER silent fallback to Ollama when enabled
            if self.cfg.get("fallback_to_ollama", True):
                fb = call_ollama_generate(
                    endpoint=self.cfg["ollama_endpoint"],
                    model=self.cfg["ollama_model"],
                    instructions=instructions,
                    history=hist_slice,
                    user_text=user_text,
                    timeout=timeout,
                    language=detected_lang,
                )
                if fb.ok:
                    notice = f"OpenAI unavailable ({primary.error or 'error'}) — answered by Ollama Local AI ({fb.model})."
                    self._record_turn(user_text, fb.reply_text, max_msgs)
                    return ProviderResponse(
                        ok=True,
                        provider="ollama",
                        model=fb.model,
                        reply_text=fb.reply_text,
                        language=detected_lang,
                        used_fallback=True,
                        fallback_notice=notice,
                        latency_ms=fb.latency_ms,
                        usage=fb.usage,
                    )
                return ProviderResponse(
                    ok=False,
                    provider="none",
                    model="",
                    reply_text=(
                        f"{primary.reply_text}\n"
                        f"Fallback Ollama also unavailable: {fb.reply_text}"
                    ),
                    language=detected_lang,
                    error=f"{primary.error}+{fb.error}",
                )
            return primary

        # Preferred provider is Ollama (never silently bills OpenAI!)
        res = call_ollama_generate(
            endpoint=self.cfg["ollama_endpoint"],
            model=self.cfg["ollama_model"],
            instructions=instructions,
            history=hist_slice,
            user_text=user_text,
            timeout=timeout,
            language=detected_lang,
        )
        if res.ok:
            self._record_turn(user_text, res.reply_text, max_msgs)
        return res

    def _record_turn(self, user_text: str, reply_text: str, max_msgs: int) -> None:
        self._history.append({"role": "user", "content": user_text})
        self._history.append({"role": "assistant", "content": reply_text})
        if len(self._history) > max_msgs:
            self._history = self._history[-max_msgs:]
