"""Bharat AI Assistant — Local Ollama / HTTPS OpenAI-compatible client with Secret Service key storage."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from bharat_common import load_json_config, read_os_release, save_json_config
from bharat_common.qt_app import launch_qml_app


AI_CFG_FILE = "ai.json"
DEFAULT_AI_CFG = {
    "mode": "ollama",
    "endpoint": "http://127.0.0.1:11434/api/generate",
    "model": "llama3.2",
}
LOCALHOST_HOSTS = {"localhost", "127.0.0.1", "::1"}
SECRET_SERVICE_NAME = "bharat-ai"
SECRET_ACCOUNT_NAME = "api_key"


def validate_ai_endpoint(raw_url: str) -> str:
    """Validate AI endpoint URL: require HTTPS for remote hosts, allow HTTP only on localhost."""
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


class SecretKeyStore:
    """Store API keys via KDE Wallet / Freedesktop Secret Service, never plaintext config."""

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
            return "Secret Service (KWallet)"
        except Exception:
            pass
        try:
            import keyring  # type: ignore[import-not-found]

            if keyring.get_keyring() is not None:
                return "Keyring"
        except Exception:
            pass
        if shutil.which("secret-tool"):
            return "libsecret (secret-tool)"
        return "session-memory"

    def get_key(self) -> str:
        try:
            col = self._secretstorage_collection()
            items = list(col.search_items({"application": SECRET_SERVICE_NAME, "account": SECRET_ACCOUNT_NAME}))
            if items:
                if items[0].is_locked():
                    items[0].unlock()
                return items[0].get_secret().decode("utf-8")
        except Exception:
            pass
        try:
            import keyring  # type: ignore[import-not-found]

            val = keyring.get_password(SECRET_SERVICE_NAME, SECRET_ACCOUNT_NAME)
            if val:
                return val
        except Exception:
            pass
        if shutil.which("secret-tool"):
            proc = subprocess.run(
                ["secret-tool", "lookup", "application", SECRET_SERVICE_NAME, "account", SECRET_ACCOUNT_NAME],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.strip()
        return self._memory_fallback

    def set_key(self, api_key: str) -> tuple[bool, str]:
        cleaned = api_key.strip()
        if not cleaned:
            return self.clear_key()
        self._memory_fallback = cleaned
        try:
            col = self._secretstorage_collection()
            col.create_item(
                "Bharat AI Assistant API Key",
                {"application": SECRET_SERVICE_NAME, "account": SECRET_ACCOUNT_NAME},
                cleaned.encode("utf-8"),
                replace=True,
            )
            return True, "API key stored securely in KDE Wallet / Secret Service."
        except Exception:
            pass
        try:
            import keyring  # type: ignore[import-not-found]

            keyring.set_password(SECRET_SERVICE_NAME, SECRET_ACCOUNT_NAME, cleaned)
            return True, "API key stored securely in system keyring."
        except Exception:
            pass
        if shutil.which("secret-tool"):
            proc = subprocess.run(
                [
                    "secret-tool",
                    "store",
                    "--label=Bharat AI Assistant API Key",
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
                return True, "API key stored securely via secret-tool."
        return False, "Secret Service unavailable; key held in session memory only (never written to disk)."

    def clear_key(self) -> tuple[bool, str]:
        self._memory_fallback = ""
        try:
            col = self._secretstorage_collection()
            for item in col.search_items({"application": SECRET_SERVICE_NAME, "account": SECRET_ACCOUNT_NAME}):
                item.delete()
        except Exception:
            pass
        try:
            import keyring  # type: ignore[import-not-found]

            keyring.delete_password(SECRET_SERVICE_NAME, SECRET_ACCOUNT_NAME)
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
        return True, "API key cleared."


def load_sanitized_ai_config(secret_store: SecretKeyStore) -> dict[str, str]:
    """Load AI config and strip/migrate any legacy plaintext api_key field."""
    raw = load_json_config(AI_CFG_FILE, DEFAULT_AI_CFG)
    legacy_key = str(raw.pop("api_key", "") or "").strip()
    endpoint = str(raw.get("endpoint") or DEFAULT_AI_CFG["endpoint"]).strip()
    try:
        endpoint = validate_ai_endpoint(endpoint)
    except ValueError:
        endpoint = DEFAULT_AI_CFG["endpoint"]
    sanitized = {
        "mode": "ollama" if "/api/generate" in endpoint else "openai_compat",
        "endpoint": endpoint,
        "model": str(raw.get("model") or DEFAULT_AI_CFG["model"]).strip(),
    }
    if legacy_key:
        secret_store.set_key(legacy_key)
        save_json_config(AI_CFG_FILE, sanitized)
    elif "api_key" in load_json_config(AI_CFG_FILE, {}):
        save_json_config(AI_CFG_FILE, sanitized)
    return sanitized


def create_backend_class():
    from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

    class AiBackend(QObject):
        changed = pyqtSignal()

        def __init__(self, secret_store: SecretKeyStore | None = None) -> None:
            super().__init__()
            self._secrets = secret_store or SecretKeyStore()
            self._cfg = load_sanitized_ai_config(self._secrets)
            self._transcript = (
                "Bharat AI Assistant ready.\n"
                f"Configured backend: {self._cfg['mode']} ({self._cfg['endpoint']}, model={self._cfg['model']}).\n"
                f"Credential store: {self._secrets.backend_name()}.\n"
                "Start local Ollama (`ollama serve`) or configure an HTTPS endpoint below."
            )

        @pyqtProperty(str, notify=changed)
        def endpoint(self) -> str:
            return str(self._cfg.get("endpoint", DEFAULT_AI_CFG["endpoint"]))

        @pyqtProperty(str, notify=changed)
        def modelName(self) -> str:
            return str(self._cfg.get("model", DEFAULT_AI_CFG["model"]))

        @pyqtProperty(bool, notify=changed)
        def hasApiKey(self) -> bool:
            return bool(self._secrets.get_key())

        @pyqtProperty(str, notify=changed)
        def transcript(self) -> str:
            return self._transcript

        @pyqtSlot(str, str, result=str)
        def saveEndpoint(self, endpoint: str, model: str) -> str:
            candidate = endpoint.strip() or DEFAULT_AI_CFG["endpoint"]
            try:
                validated = validate_ai_endpoint(candidate)
            except ValueError as exc:
                return f"Rejected endpoint: {exc}"
            self._cfg = {
                "mode": "ollama" if "/api/generate" in validated else "openai_compat",
                "endpoint": validated,
                "model": model.strip() or DEFAULT_AI_CFG["model"],
            }
            save_json_config(AI_CFG_FILE, self._cfg)
            self.changed.emit()
            return f"Saved AI endpoint ({self._cfg['mode']}): {self._cfg['endpoint']}"

        @pyqtSlot(str, result=str)
        def saveApiKey(self, api_key: str) -> str:
            _, msg = self._secrets.set_key(api_key)
            self.changed.emit()
            return msg

        @pyqtSlot(result=str)
        def clearApiKey(self) -> str:
            _, msg = self._secrets.clear_key()
            self.changed.emit()
            return msg

        @pyqtSlot(str)
        def ask(self, prompt: str) -> None:
            q = prompt.strip()
            if not q:
                return
            self._transcript += f"\n\nYou: {q}\n"
            self.changed.emit()

            try:
                endpoint = validate_ai_endpoint(self._cfg["endpoint"])
            except ValueError as exc:
                self._transcript += f"Bharat AI [Blocked Insecure Endpoint]: {exc}"
                self.changed.emit()
                return

            os_name = read_os_release().get("PRETTY_NAME", "BHARAT OS 1.0")
            system_ctx = f"You are Bharat AI Assistant running natively on {os_name}. Answer concisely and accurately."

            try:
                if self._cfg.get("mode") == "ollama" or "/api/generate" in endpoint:
                    payload = {
                        "model": self._cfg.get("model", "llama3.2"),
                        "prompt": f"{system_ctx}\n\nUser: {q}",
                        "stream": False,
                    }
                else:
                    payload = {
                        "model": self._cfg.get("model", "gpt-4o-mini"),
                        "messages": [
                            {"role": "system", "content": system_ctx},
                            {"role": "user", "content": q},
                        ],
                    }

                headers = {"Content-Type": "application/json"}
                api_key = self._secrets.get_key()
                if api_key:
                    headers["Authorization"] = f"Bearer {api_key}"

                req = urllib.request.Request(
                    endpoint,
                    data=json.dumps(payload).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                reply = data.get("response") or data.get("choices", [{}])[0].get("message", {}).get("content", "")
                self._transcript += f"Bharat AI: {reply or '(empty response)'}"
            except urllib.error.URLError as exc:
                self._transcript += (
                    f"Bharat AI [Offline / Endpoint Unreachable]: {exc.reason}\n"
                    "Tip: Install/start local Ollama (`ollama serve`) or configure an HTTPS endpoint."
                )
            except Exception as exc:  # noqa: BLE001
                self._transcript += f"Bharat AI Error: {exc}"

            self.changed.emit()

    return AiBackend


def main() -> int:
    AiBackend = create_backend_class()
    backend = AiBackend()
    return launch_qml_app(
        app_id="bharat-ai",
        app_name="Bharat AI Assistant",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"aiBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
