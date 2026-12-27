"""Bharat AI Assistant — Native OpenAI Responses API + Ollama Local AI client.

Upgraded in Sprint 9.1 to share `bharat_common.ai_provider.AIProviderManager` with
Bharat Voice Assistant. Preserves backward-compatible exports for existing tests.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from bharat_common.ai_provider import (  # noqa: F401
    AI_CFG_FILE,
    DEFAULT_AI_CFG,
    DEFAULT_OLLAMA_ENDPOINT,
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OPENAI_ENDPOINT,
    DEFAULT_OPENAI_MODEL,
    LOCALHOST_HOSTS,
    OPENAI_MODELS,
    AIProviderManager,
    ConnectionTestResult,
    ProviderResponse,
    SecretKeyStore,
    call_ollama_generate,
    call_openai_responses,
    load_sanitized_ai_config,
    validate_ai_endpoint,
)
from bharat_common.identity import load_or_init_profile
from bharat_common.qt_app import launch_qml_app, run_in_worker


def send_ai_request(endpoint: str, mode: str, model: str, prompt: str, api_key: str) -> str:
    """Backward-compatible single-call helper using Responses API or Ollama."""
    if mode == "ollama" or "/api/generate" in endpoint:
        resp = call_ollama_generate(
            endpoint=endpoint,
            model=model or DEFAULT_OLLAMA_MODEL,
            instructions="You are Bharat AI Assistant. Answer concisely and accurately.",
            history=[],
            user_text=prompt,
        )
    else:
        resp = call_openai_responses(
            endpoint=endpoint,
            model=model or DEFAULT_OPENAI_MODEL,
            api_key=api_key,
            instructions="You are Bharat AI Assistant. Answer concisely and accurately.",
            history=[],
            user_text=prompt,
        )
    if resp.ok:
        return f"Bharat AI ({resp.provider}): {resp.reply_text}"
    return f"Bharat AI [Offline / Endpoint Unreachable]: {resp.reply_text}"


def create_backend_class():
    from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

    class AiBackend(QObject):
        changed = pyqtSignal()

        def __init__(self, secret_store: SecretKeyStore | None = None, defer_probe: bool = True) -> None:
            super().__init__()
            self._secrets = secret_store or SecretKeyStore()
            self._manager = AIProviderManager(key_store=self._secrets)
            self._profile = load_or_init_profile()
            self._busy = False
            self._has_key = False
            self._cred_backend = "Checking..."
            self._connection_status = "Not tested yet"
            self._last_provider = self._manager.cfg["preferred_provider"]
            self._last_usage = ""
            self._transcript = (
                f"Hi {self._profile.preferred_name}! Bharat AI Assistant is ready.\n"
                f"Preferred provider: {self._provider_label(self._manager.cfg['preferred_provider'])}\n"
                f"Ollama fallback: {'ON (always disclosed)' if self._manager.cfg['fallback_to_ollama'] else 'OFF'}\n"
                "OpenAI Responses API uses a new API key stored securely in KDE Wallet / Secret Service."
            )
            if defer_probe:
                QTimer.singleShot(0, self._probe_secret_store)

        @staticmethod
        def _provider_label(code: str) -> str:
            return "Ollama Local AI" if code == "ollama" else "OpenAI ChatGPT"

        def _probe_secret_store(self) -> None:
            def work() -> tuple[str, bool]:
                return self._secrets.backend_name(), bool(self._secrets.get_key())

            def done(res: tuple[str, bool]) -> None:
                name, has_key = res
                self._cred_backend = name
                self._has_key = has_key
                self.changed.emit()

            run_in_worker(self, work, done)

        # ---- Properties exposed to QML (NEVER exposes API key!) ----
        @pyqtProperty(str, notify=changed)
        def preferredProvider(self) -> str:
            return str(self._manager.cfg["preferred_provider"])

        @pyqtProperty(bool, notify=changed)
        def fallbackToOllama(self) -> bool:
            return bool(self._manager.cfg["fallback_to_ollama"])

        @pyqtProperty(str, notify=changed)
        def openaiEndpoint(self) -> str:
            return str(self._manager.cfg["openai_endpoint"])

        @pyqtProperty(str, notify=changed)
        def openaiModel(self) -> str:
            return str(self._manager.cfg["openai_model"])

        @pyqtProperty("QVariantList", constant=True)
        def openaiModels(self) -> list[str]:
            return list(OPENAI_MODELS)

        @pyqtProperty(str, notify=changed)
        def ollamaEndpoint(self) -> str:
            return str(self._manager.cfg["ollama_endpoint"])

        @pyqtProperty(str, notify=changed)
        def ollamaModel(self) -> str:
            return str(self._manager.cfg["ollama_model"])

        @pyqtProperty(int, notify=changed)
        def requestTimeout(self) -> int:
            return int(self._manager.cfg.get("request_timeout", 25))

        @pyqtProperty(str, notify=changed)
        def endpoint(self) -> str:
            return str(self._manager.cfg["endpoint"])

        @pyqtProperty(str, notify=changed)
        def modelName(self) -> str:
            return str(self._manager.cfg["model"])

        @pyqtProperty(bool, notify=changed)
        def hasApiKey(self) -> bool:
            return self._has_key

        @pyqtProperty(str, notify=changed)
        def credentialBackend(self) -> str:
            return self._cred_backend

        @pyqtProperty(str, notify=changed)
        def connectionStatus(self) -> str:
            return self._connection_status

        @pyqtProperty(str, notify=changed)
        def lastProviderLabel(self) -> str:
            return self._provider_label(self._last_provider)

        @pyqtProperty(str, notify=changed)
        def lastUsage(self) -> str:
            return self._last_usage

        @pyqtProperty(bool, notify=changed)
        def busy(self) -> bool:
            return self._busy

        @pyqtProperty(str, notify=changed)
        def transcript(self) -> str:
            return self._transcript

        # ---- Slots ----
        @pyqtSlot(str, bool, str, str, str, str, int, result=str)
        def saveConfiguration(
            self,
            preferred_provider: str,
            fallback_to_ollama: bool,
            openai_endpoint: str,
            openai_model: str,
            ollama_endpoint: str,
            ollama_model: str,
            request_timeout: int,
        ) -> str:
            try:
                cfg = self._manager.save_config(
                    preferred_provider=preferred_provider,
                    fallback_to_ollama=fallback_to_ollama,
                    openai_endpoint=openai_endpoint,
                    openai_model=openai_model,
                    ollama_endpoint=ollama_endpoint,
                    ollama_model=ollama_model,
                    request_timeout=request_timeout,
                )
            except ValueError as exc:
                return f"Rejected configuration: {exc}"
            self._last_provider = cfg["preferred_provider"]
            self.changed.emit()
            return f"Saved configuration — primary: {self._provider_label(cfg['preferred_provider'])}, Ollama fallback: {'ON' if cfg['fallback_to_ollama'] else 'OFF'}."

        @pyqtSlot(str, str, result=str)
        def saveEndpoint(self, endpoint: str, model: str) -> str:
            """Backward-compatible slot for simple endpoint edits."""
            pref = "ollama" if "/api/generate" in endpoint else "openai"
            return self.saveConfiguration(
                pref,
                bool(self._manager.cfg["fallback_to_ollama"]),
                self._manager.cfg["openai_endpoint"] if pref == "ollama" else endpoint,
                self._manager.cfg["openai_model"] if pref == "ollama" else model,
                endpoint if pref == "ollama" else self._manager.cfg["ollama_endpoint"],
                model if pref == "ollama" else self._manager.cfg["ollama_model"],
                int(self._manager.cfg.get("request_timeout", 25)),
            )

        @pyqtSlot(str, result=str)
        def saveApiKey(self, api_key: str) -> str:
            _, msg = self._secrets.set_key(api_key)
            self._has_key = bool((api_key or "").strip())
            self.changed.emit()
            return msg

        @pyqtSlot(result=str)
        def clearApiKey(self) -> str:
            _, msg = self._secrets.clear_key()
            self._has_key = False
            self.changed.emit()
            return msg

        @pyqtSlot(str)
        def testConnection(self, provider: str) -> None:
            if self._busy:
                return
            self._busy = True
            self._connection_status = f"Testing {self._provider_label(provider)}..."
            self.changed.emit()

            def work() -> ConnectionTestResult:
                return self._manager.test_connection(provider)

            def done(res: ConnectionTestResult) -> None:
                self._busy = False
                self._connection_status = res.message
                if res.usage.format_short():
                    self._last_usage = res.usage.format_short()
                self.changed.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._connection_status = f"Connection test error: {err}"
                self.changed.emit()

            run_in_worker(self, work, done, fail)

        @pyqtSlot()
        def clearHistory(self) -> None:
            self._manager.clear_history()
            self._last_usage = ""
            self._transcript = "Conversation history cleared."
            self.changed.emit()

        @pyqtSlot(str)
        def ask(self, prompt: str) -> None:
            q = (prompt or "").strip()
            if not q or self._busy:
                return
            self._busy = True
            self._transcript += f"\n\nYou: {q}\n[Thinking...]"
            self.changed.emit()

            def work() -> ProviderResponse:
                return self._manager.ask(
                    user_text=q,
                    preferred_name=self._profile.preferred_name,
                    preferred_language="auto",
                )

            def done(resp: ProviderResponse) -> None:
                self._busy = False
                self._transcript = self._transcript.removesuffix("[Thinking...]")
                if resp.ok:
                    self._last_provider = resp.provider
                    self._last_usage = resp.usage.format_short()
                    self._connection_status = f"Connected: {self._provider_label(resp.provider)} ({resp.model}, {resp.latency_ms} ms)"
                    header = f"Bharat AI [{self._provider_label(resp.provider)} / {resp.model}]"
                    if resp.used_fallback and resp.fallback_notice:
                        header += f"\n[Notice: {resp.fallback_notice}]"
                    self._transcript += f"{header}:\n{resp.reply_text}"
                else:
                    self._connection_status = resp.reply_text
                    self._transcript += f"Bharat AI [Error]: {resp.reply_text}"
                self.changed.emit()

            def fail(err: str) -> None:
                self._busy = False
                self._transcript = self._transcript.removesuffix("[Thinking...]") + f"Bharat AI Error: {err}"
                self.changed.emit()

            run_in_worker(self, work, done, fail)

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
