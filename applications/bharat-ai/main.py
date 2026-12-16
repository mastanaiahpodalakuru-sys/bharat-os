"""Bharat AI Assistant — Local Ollama / configurable OpenAI-compatible native client."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from bharat_common import load_json_config, read_os_release, save_json_config
from bharat_common.qt_app import launch_qml_app


AI_CFG_FILE = "ai.json"
DEFAULT_AI_CFG = {
    "mode": "ollama",
    "endpoint": "http://127.0.0.1:11434/api/generate",
    "model": "llama3.2",
    "api_key": "",
}


class AiBackend(QObject):
    changed = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._cfg = load_json_config(AI_CFG_FILE, DEFAULT_AI_CFG)
        self._transcript = (
            "Bharat AI Assistant ready.\n"
            f"Configured backend: {self._cfg['mode']} ({self._cfg['endpoint']}, model={self._cfg['model']}).\n"
            "Start local Ollama (`ollama serve`) or configure an HTTPS endpoint below."
        )

    @pyqtProperty(str, notify=changed)
    def endpoint(self) -> str:
        return str(self._cfg.get("endpoint", DEFAULT_AI_CFG["endpoint"]))

    @pyqtProperty(str, notify=changed)
    def modelName(self) -> str:
        return str(self._cfg.get("model", DEFAULT_AI_CFG["model"]))

    @pyqtProperty(str, notify=changed)
    def transcript(self) -> str:
        return self._transcript

    @pyqtSlot(str, str, result=str)
    def saveEndpoint(self, endpoint: str, model: str) -> str:
        self._cfg["endpoint"] = endpoint.strip() or DEFAULT_AI_CFG["endpoint"]
        self._cfg["model"] = model.strip() or DEFAULT_AI_CFG["model"]
        self._cfg["mode"] = "ollama" if "/api/generate" in self._cfg["endpoint"] else "openai_compat"
        save_json_config(AI_CFG_FILE, self._cfg)
        self.changed.emit()
        return f"Saved AI endpoint ({self._cfg['mode']}): {self._cfg['endpoint']}"

    @pyqtSlot(str)
    def ask(self, prompt: str) -> None:
        q = prompt.strip()
        if not q:
            return
        self._transcript += f"\n\nYou: {q}\n"
        self.changed.emit()

        os_name = read_os_release().get("PRETTY_NAME", "BHARAT OS 1.0")
        system_ctx = f"You are Bharat AI Assistant running natively on {os_name}. Answer concisely and accurately."

        try:
            endpoint = self._cfg["endpoint"]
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
            if self._cfg.get("api_key"):
                headers["Authorization"] = f"Bearer {self._cfg['api_key']}"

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


def main() -> int:
    backend = AiBackend()
    return launch_qml_app(
        app_id="bharat-ai",
        app_name="Bharat AI Assistant",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"aiBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
