# BHARAT OS Sprint 9.1 — Bharat AI Assistant: OpenAI Responses API + Ollama Report

**Organization:** Ganadhipa M.S Softwares Technologies Pvt Ltd  
**Repository:** `D:\Bharath OS`  
**Branch:** `sprint9-chatgpt-voice-ai` (extending Sprint 9 @ `2e8712e`)  
**Status:** **`PARTIAL`** *(code & unit tests verified; live OpenAI key, live Ollama, physical HP mic, and KDE Wallet reboot persistence remain `NOT TESTED` until executed with a newly generated key & real hardware).*

## 1. Key Upgrades (No Duplicate Chatbot Created)
- **Shared Provider Manager:** `applications/bharat_common/ai_provider.py`
  - **Official OpenAI Responses API:** `https://api.openai.com/v1/responses` with HTTP `Authorization: Bearer <key>`, configurable model (`gpt-4o-mini`, `gpt-4o`, `gpt-4.1-mini`, `gpt-4.1`, or custom), timeout, retry, and real token usage (`input_tokens`, `output_tokens`, `total_tokens`).
  - **Ollama Local AI Preserved:** `http://127.0.0.1:11434/api/generate` (`llama3.2`) + `/api/tags` connection probe.
  - **Explicit Fallback Policy:** If `OpenAI` is primary and fails/offline with fallback enabled, falls back to `Ollama` and **explicitly discloses** `[OpenAI unavailable (<reason>) — answered by Ollama Local AI (<model>)]`. When `Ollama` is primary, it **never silently bills OpenAI**.
  - **Secure Credential Storage:** Reuses `SecretKeyStore` (KDE Wallet / Freedesktop Secret Service / `secret-tool`, memory fallback). Legacy plaintext `api_key` fields are migrated & stripped automatically. **No previously exposed API keys are ever reused or stored.**
  - **Auto Language Detection:** Detects Telugu (`\u0C00-\u0C7F`), Hindi (`\u0900-\u097F`), or English per prompt.
- **Upgraded Existing Native App:** `applications/bharat-ai/main.py` & `applications/bharat-ai/ui.qml`
  - AI Provider dropdown (`OpenAI ChatGPT` / `Ollama Local AI`), Fallback toggle, OpenAI Responses API card, Ollama card, `Test Connection`, `Save Configuration`, `Save Key` / `Clear Key`, credential backend status, live connection status, token usage display, and `Clear History`.
  - Preserves backward-compatible exports (`SecretKeyStore`, `validate_ai_endpoint`, `load_sanitized_ai_config`, `send_ai_request`).
- **Voice Assistant Integration:** `applications/bharat-voice/chatgpt_client.py` & `main.py`
  - Delegates directly to the **exact same `AIProviderManager`**, `~/.config/bharatos/ai.json`, and KDE Wallet credentials.
  - Preserves personalized dynamic greeting, 10-state machine, clarification engine, allowlisted D-Bus actions, and offline voice engines.

## 2. Verification Matrix (Honest Status)
| # | Test | Status | Notes |
|---|---|---|---|
| 1 | OpenAI Responses API endpoint, Bearer auth & token usage | **PASS (unit, mocked)** | Verifies `POST https://api.openai.com/v1/responses` + `max_output_tokens` + `usage`. |
| 2 | Invalid API key (HTTP 401) & non-leakage | **PASS (unit, mocked)** | Key never echoed in error message. |
| 3 | Ollama connection check (`/api/tags`) | **PASS (unit, mocked)** | Detects installed `llama3.2`. |
| 4–5 | Internet disconnect & explicit fallback (never silent) | **PASS (unit, mocked)** | Discloses fallback; Ollama primary never calls OpenAI. |
| 6–7 | Telugu & English auto-detection | **PASS (unit)** | Unicode script detection (`te`, `hi`, `en`). |
| 8–9 | Personalized greetings & context retention | **PASS (unit)** | Dynamic profile + bounded rolling history + clear. |
| 10–11 | Voice-to-action & ambiguous command clarification | **PASS (unit)** | Shared `AIProviderManager` + exact selection required. |
| 12 | Live OpenAI key, live Ollama, physical mic & KDE Wallet after reboot | **NOT TESTED** | Requires newly generated OpenAI key + physical BHARAT OS install. |

## 3. Security Reminder
- Rotate/revoke any API key that was ever shown in a screenshot and enter only a **newly generated** key inside the app's password field (stored solely in KDE Wallet / Secret Service).
