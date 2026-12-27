"""Unit & integration tests for BHARAT OS Sprint 9.1: OpenAI Responses API + Ollama + Voice Integration.

Covers all 12 scenarios requested in Sprint 9.1 (using mocked HTTP for deterministic CI;
live OpenAI key / live Ollama / physical HP mic / KDE Wallet reboot tests are honestly
documented as NOT TESTED until executed with real hardware & a newly generated key).
"""

from __future__ import annotations

import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
APPS_DIR = REPO_ROOT / "applications"
VOICE_DIR = APPS_DIR / "bharat-voice"
for p in (str(APPS_DIR), str(VOICE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from bharat_common.ai_provider import (  # noqa: E402
    DEFAULT_OLLAMA_ENDPOINT,
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OPENAI_ENDPOINT,
    AIProviderManager,
    SecretKeyStore,
    call_openai_responses,
    detect_language,
    test_ollama_connection as probe_ollama_connection,
    test_openai_connection as probe_openai_connection,
)
from bharat_common.identity import UserProfile  # noqa: E402
from chatgpt_client import ChatGPTClient  # noqa: E402
from state_machine import ConversationEngine  # noqa: E402


class _FakeHTTPResp:
    def __init__(self, payload: dict) -> None:
        self._bytes = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._bytes

    def __enter__(self) -> _FakeHTTPResp:
        return self

    def __exit__(self, *args) -> None:
        return None


class _MemKeyStore(SecretKeyStore):
    def __init__(self, key: str = "") -> None:
        super().__init__()
        self._key = key

    def get_key(self) -> str:
        return self._key

    def set_key(self, api_key: str) -> tuple[bool, str]:
        self._key = api_key
        return True, "stored in mem"

    def clear_key(self) -> tuple[bool, str]:
        self._key = ""
        return True, "cleared"


class TestSprint91Providers(unittest.TestCase):
    def test_1_openai_responses_api_and_token_usage(self) -> None:
        seen: dict = {}

        def fake_urlopen(req, timeout=25):
            seen["url"] = req.full_url
            seen["auth"] = req.get_header("Authorization")
            seen["body"] = json.loads(req.data.decode("utf-8"))
            return _FakeHTTPResp(
                {
                    "id": "resp_123",
                    "model": "gpt-4o-mini",
                    "output": [{"type": "message", "content": [{"type": "output_text", "text": "Hello from Responses API!"}]}],
                    "usage": {"input_tokens": 12, "output_tokens": 6, "total_tokens": 18},
                }
            )

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = probe_openai_connection(DEFAULT_OPENAI_ENDPOINT, "gpt-4o-mini", "sk-test-new-key")
        self.assertTrue(res.ok)
        self.assertEqual(seen["url"], "https://api.openai.com/v1/responses")
        self.assertEqual(seen["auth"], "Bearer sk-test-new-key")
        self.assertEqual(seen["body"]["max_output_tokens"], 16)
        self.assertIn("total: 18 tokens", res.message)

    def test_2_invalid_api_key_401(self) -> None:
        err = urllib.error.HTTPError(
            DEFAULT_OPENAI_ENDPOINT,
            401,
            "Unauthorized",
            {},
            io.BytesIO(b'{"error":{"message":"Incorrect API key provided."}}'),
        )
        with patch("urllib.request.urlopen", side_effect=err):
            resp = call_openai_responses(
                DEFAULT_OPENAI_ENDPOINT, "gpt-4o-mini", "sk-bad", "sys", [], "hi"
            )
        self.assertFalse(resp.ok)
        self.assertEqual(resp.error, "unauthorized")
        self.assertIn("401", resp.reply_text)
        self.assertNotIn("sk-bad", resp.reply_text)

    def test_3_ollama_connection_check(self) -> None:
        def fake_urlopen(url, timeout=8):
            return _FakeHTTPResp({"models": [{"name": "llama3.2:latest"}]})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = probe_ollama_connection(DEFAULT_OLLAMA_ENDPOINT, DEFAULT_OLLAMA_MODEL)
        self.assertTrue(res.ok)
        self.assertIn("llama3.2", res.message)

    def test_4_and_5_explicit_fallback_never_silent(self) -> None:
        mgr = AIProviderManager(key_store=_MemKeyStore("sk-test"))
        mgr.cfg["preferred_provider"] = "openai"
        mgr.cfg["fallback_to_ollama"] = True

        calls: list[str] = []

        def fake_urlopen(req, timeout=25):
            url = req.full_url
            calls.append(url)
            if "api.openai.com" in url:
                raise urllib.error.URLError("network down")
            return _FakeHTTPResp({"model": "llama3.2", "response": "Answered locally by Ollama!", "prompt_eval_count": 5, "eval_count": 4})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen), patch("time.sleep"):
            resp = mgr.ask("Hello offline world", preferred_name="Ravi")

        self.assertTrue(resp.ok)
        self.assertEqual(resp.provider, "ollama")
        self.assertTrue(resp.used_fallback)
        self.assertIn("OpenAI unavailable", resp.fallback_notice)
        self.assertIn("Ollama Local AI", resp.fallback_notice)
        self.assertEqual(resp.usage.total_tokens, 9)

    def test_ollama_primary_never_silently_calls_openai(self) -> None:
        mgr = AIProviderManager(key_store=_MemKeyStore("sk-should-not-be-used"))
        mgr.cfg["preferred_provider"] = "ollama"
        calls: list[str] = []

        def fake_urlopen(req, timeout=25):
            calls.append(req.full_url)
            raise urllib.error.URLError("ollama stopped")

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            resp = mgr.ask("Hi")
        self.assertFalse(resp.ok)
        self.assertTrue(all("127.0.0.1" in u for u in calls))

    def test_6_and_7_auto_language_detection_telugu_and_english(self) -> None:
        self.assertEqual(detect_language("నమస్తే! ఈరోజు వాతావరణం ఎలా ఉంది?"), "te")
        self.assertEqual(detect_language("नमस्ते, आज मौसम कैसा है?"), "hi")
        self.assertEqual(detect_language("What is the weather today?"), "en")

    def test_8_and_9_context_retention_and_clear(self) -> None:
        mgr = AIProviderManager(key_store=_MemKeyStore("sk-test"))
        mgr.cfg["preferred_provider"] = "openai"
        seen_inputs: list[list[dict]] = []

        def fake_urlopen(req, timeout=25):
            body = json.loads(req.data.decode("utf-8"))
            seen_inputs.append(body["input"])
            return _FakeHTTPResp({"output_text": "Sure, noted!", "usage": {"input_tokens": 10, "output_tokens": 3, "total_tokens": 13}})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            mgr.ask("My favorite color is blue.")
            mgr.ask("What is my favorite color?")

        self.assertEqual(len(seen_inputs[1]), 3)  # user + assistant + user
        self.assertEqual(seen_inputs[1][0]["content"], "My favorite color is blue.")
        mgr.clear_history()
        self.assertEqual(mgr.history_count(), 0)

    def test_10_and_11_voice_integration_uses_shared_provider_manager(self) -> None:
        prof = UserProfile(1000, "user1", "Ravi Kumar", "Ravi", "en")
        mgr = AIProviderManager(key_store=_MemKeyStore("sk-test"))
        mgr.cfg["preferred_provider"] = "openai"
        voice_ai = ChatGPTClient(manager=mgr)

        def fake_urlopen(req, timeout=25):
            return _FakeHTTPResp({"output_text": json.dumps({"reply": "Hello Ravi!", "intent": "chat", "action_id": None, "clarify_group": None})})

        eng = ConversationEngine(profile=prof, chatgpt=voice_ai)
        r_greet = eng.process_input("Hey Bharat")
        self.assertEqual(r_greet.reply_text, "Hi Ravi! How can I help you?")

        r_set = eng.process_input("Open settings")
        self.assertEqual(len(r_set.choices), 4)

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            r_chat = voice_ai.ask("Tell me a greeting", preferred_name="Ravi")
        self.assertTrue(r_chat.ok)
        self.assertEqual(r_chat.reply_text, "Hello Ravi!")


if __name__ == "__main__":
    unittest.main()
