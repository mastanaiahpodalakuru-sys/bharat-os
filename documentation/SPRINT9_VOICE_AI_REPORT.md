# BHARAT OS Sprint 9 — ChatGPT AI + Personalized Voice Assistant Report

**Organization:** Ganadhipa M.S Softwares Technologies Pvt Ltd  
**Repository:** `D:\Bharath OS`  
**Branch:** `sprint8-final-ga-validation` (extending Sprint 8 Voice Assistant @ `3d9222e`)

## 1. Sprint 8 Audit Summary
Existing components **reused without rebuilding**:
- `applications/bharat-voice/voice_engine.py`: PocketSphinx JSGF grammar (`bharat-wake.gram`, `bharat-commands.gram`, Indian-EN `BHARAT` dict), RMS energy gate, `pw-record`/`arecord`, soft wake chime WAV, hybrid TTS (`gTTS` → `Festival` → tuned `eSpeak NG`).
- `applications/bharat-voice/wake_daemon.py`: lightweight background listener (`/etc/xdg/autostart/bharat-voice-wake.desktop`).
- `applications/bharat-ai/main.py` & `applications/bharat_common/`: `PALETTE`, `load_json_config`, `save_json_config`, `SecretKeyStore` (KWallet / Secret Service / `secret-tool`), HTTPS endpoint validation.
- `installer/calamares/config/modules/users.conf`: captures full name & login ID into `/etc/passwd` GECOS.
- `scripts/win/test-iso.ps1`: `-device hda-duplex` enabled for QEMU audio I/O.

## 2. New Sprint 9 Modules
| Module | Purpose |
|---|---|
| `applications/bharat_common/identity.py` | Dynamic per-account identity (`uid`, `username`, `full_name`, `preferred_name`, `preferred_language`) from `~/.config/bharatos/profile.json` (`0600`) & `/etc/passwd` GECOS. Zero hardcoded names. |
| `applications/bharat-voice/actions.py` | Strict `ACTION_ALLOWLIST` + controlled D-Bus (`gdbus`, `loginctl`, `nmcli`, `bluetoothctl`, `wpctl`, `brightnessctl`) + browser discovery + bounded file search + confirmation flags for `power.restart` / `power.shutdown`. |
| `applications/bharat-voice/chatgpt_client.py` | Secure OpenAI Chat Completions client (HTTPS-only, KWallet/Secret Service keys, retry/timeout, bounded context, structured JSON allowlist validation) + keyless live HTTPS weather (`open-meteo.com`). |
| `applications/bharat-voice/state_machine.py` | Explicit 10-state machine (`IDLE`, `WAKE_DETECTED`, `LISTENING`, `PROCESSING`, `CLARIFICATION_REQUIRED`, `WAITING_FOR_SELECTION`, `ACTION_VALIDATION`, `EXECUTING`, `SPEAKING`, `RETURN_TO_IDLE`) with conversation timeout, anti-repeat greetings, clarification engine (settings, browsers, files), and Telugu/Hindi/English intent routing. |
| `applications/bharat-voice/main.py` & `main.qml` | Upgraded native desktop UI with state pill, privacy indicator, animated vector mic + RMS waveform, recognized speech/reply cards, clickable clarification choice buttons, confirmation bar, and Settings panel (Profile, Voice, Language, Mic Permission, single-utterance Cloud STT for TE/HI, OpenAI API key). |
| `applications/bharat-voice/wake_daemon.py` | Respects `mic_permission` privacy toggle and never sends background audio to OpenAI. |

## 3. Test Matrix (Honest Status)
| Test | Scenario | Status | Notes |
|---|---|---|---|
| **A** | `Hey Bharat` → `Hi <preferred_name>! How can I help you?` (no repeat in active session) | **PASS (unit)** / NOT TESTED (live mic) | Verified in `tests/test_sprint9_voice_ai.py`. |
| **B** | `Hey Bharat, open settings.` → asks 1..4 choices | **PASS (unit)** | No action executed while ambiguous. |
| **C** | `Sound Settings` → opens only `settings.sound` | **PASS (unit)** | Verified exact action allowlist dispatch. |
| **D** | `Hey Bharat, open browser.` → asks if multiple browsers installed | **PASS (unit)** | Tested with Firefox + Chromium mock. |
| **E** | `Open Firefox` → opens only `browser.firefox` | **PASS (unit)** | Verified explicit browser match. |
| **F** | `today's weather` → live Open-Meteo data passed to ChatGPT | **PASS (unit, mocked)** / NOT TESTED (live OpenAI key) | Keyless Open-Meteo HTTPS works online; OpenAI requires user API key. |
| **G** | Telugu input/output routing | **PASS (unit, mocked)** / NOT TESTED (live TE mic) | Offline Telugu commands + `preferred_language='te'` + optional single-utterance Whisper STT implemented. |
| **H** | Offline mode (internet disabled) | **PASS (unit)** | Local commands + Festival/eSpeak NG continue; weather degrades honestly. |
| **I** | Switch OS account → uses new account's preferred name | **PASS (unit)** | UID mismatch protection & isolated `0600` profiles verified. |
| **Hardware Mic** | Physical HP laptop mic + false activation rate | **NOT TESTED** | Must be verified on physical HP laptop after flashing ISO. |
| **Live OpenAI API** | Real API key end-to-end request | **NOT TESTED** | Requires user-supplied OpenAI API key in KWallet. |

## 4. Security Verification
- Zero `shell=True`, zero arbitrary shell execution from AI responses.
- Disallowed `action_id` values rejected both in `execute_action()` and `ChatGPTClient._parse_structured()`.
- Remote endpoints require HTTPS (`http://` allowed only for localhost/127.0.0.1/::1).
- OpenAI API keys never written to plaintext JSON, logs, or QML properties.
- Continuous microphone audio is strictly local (wake word only); single-utterance cloud Whisper STT requires explicit user opt-in.
- Destructive actions (`power.restart`, `power.shutdown`) require explicit confirmation.

## 5. Known Limitations
1. Offline speech-to-text (`pocketsphinx-en-us`) supports English commands only; offline Telugu/Hindi voice recognition requires enabling optional single-utterance OpenAI Whisper STT with an API key.
2. Offline `espeak-ng` Telugu/Hindi voices are intelligible but robotic compared to online `gTTS`.
3. Final **Sprint 9 COMPLETE** sign-off requires real physical hardware microphone testing and live OpenAI API verification on your HP laptop.
