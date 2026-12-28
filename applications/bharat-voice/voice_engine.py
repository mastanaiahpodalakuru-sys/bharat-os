"""Audio, STT (PocketSphinx + JSGF grammar + Hey Bharat wake word), and natural TTS helpers."""

from __future__ import annotations

import array
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import wave
from pathlib import Path
from typing import Callable

PS_MODEL_DIR = Path("/usr/share/pocketsphinx/model/en-us")
PS_HMM = PS_MODEL_DIR / "en-us"
PS_LM = PS_MODEL_DIR / "en-us.lm.bin"
PS_DICT = PS_MODEL_DIR / "cmudict-en-us.dict"

CACHE_DIR = Path.home() / ".cache" / "bharat-voice"
CUSTOM_DICT_PATH = CACHE_DIR / "bharat-commands.dict"
CUSTOM_GRAM_PATH = CACHE_DIR / "bharat-commands.gram"
WAKE_GRAM_PATH = CACHE_DIR / "bharat-wake.gram"
CHIME_WAV_PATH = CACHE_DIR / "wake-chime.wav"
MIC_LOCK_PATH = Path("/tmp") / f"bharat-voice-mic-{os.getuid() if hasattr(os, 'getuid') else 0}.lock"

# Words guaranteed to exist in our custom PocketSphinx dictionary
EXTRA_PRONUNCIATIONS: dict[str, list[str]] = {
    "bharat": [
        "B AA R AA T",
        "B AA R AH T",
        "B AH R AA T",
        "B AH R AH T",
        "B AE R AA T",
    ],
    "bharath": ["B AA R AH T", "B AH R AH T"],
    "namaste": ["N AA M AA S T EY", "N AH M AH S T EY"],
    "wastebin": ["W EY S T B IH N"],
    "konsole": ["K AA N S OW L"],
    "unmute": ["AH N M Y UW T"],
    "pc": ["P IY S IY"],
    "ai": ["EY AY"],
    "os": ["OW EH S"],
    "hi": ["HH AY"],
    "hey": ["HH EY"],
    "hello": ["HH AH L OW", "HH EH L OW"],
    "check": ["CH EH K"],
    "open": ["OW P AH N"],
    "start": ["S T AA R T"],
    "launch": ["L AO N CH"],
    "show": ["SH OW"],
    "close": ["K L OW Z", "K L OW S"],
    "what": ["W AH T", "W AA T"],
    "is": ["IH Z"],
    "the": ["DH AH", "DH IY"],
    "time": ["T AY M"],
    "date": ["D EY T"],
    "today": ["T AH D EY"],
    "battery": ["B AE T ER IY"],
    "charge": ["CH AA R JH"],
    "ram": ["R AE M"],
    "memory": ["M EH M ER IY"],
    "disk": ["D IH S K"],
    "storage": ["S T AO R AH JH", "S T AO R IH JH"],
    "space": ["S P EY S"],
    "network": ["N EH T W ER K"],
    "wifi": ["W AY F AY"],
    "status": ["S T AE T AH S"],
    "files": ["F AY L Z"],
    "file": ["F AY L"],
    "manager": ["M AE N AH JH ER"],
    "browser": ["B R AW Z ER"],
    "firefox": ["F AY ER F AO K S"],
    "internet": ["IH N T ER N EH T"],
    "settings": ["S EH T IH NG Z"],
    "terminal": ["T ER M AH N AH L"],
    "console": ["K AA N S OW L"],
    "store": ["S T AO R"],
    "app": ["AE P"],
    "security": ["S IH K Y UH R AH T IY"],
    "monitor": ["M AA N AH T ER"],
    "hardware": ["HH AA R D W EH R"],
    "search": ["S ER CH"],
    "languages": ["L AE NG G W AH JH IH Z"],
    "language": ["L AE NG G W AH JH"],
    "updates": ["AH P D EY T S"],
    "backup": ["B AE K AH P"],
    "trash": ["T R AE SH"],
    "this": ["DH IH S"],
    "my": ["M AY"],
    "computer": ["K AH M P Y UW T ER"],
    "drives": ["D R AY V Z"],
    "volume": ["V AA L Y UW M"],
    "up": ["AH P"],
    "down": ["D AW N"],
    "increase": ["IH N K R IY S"],
    "decrease": ["D IH K R IY S"],
    "louder": ["L AW D ER"],
    "quieter": ["K W AY AH T ER"],
    "mute": ["M Y UW T"],
    "lock": ["L AA K"],
    "screen": ["S K R IY N"],
    "help": ["HH EH L P"],
    "version": ["V ER ZH AH N"],
    "system": ["S IH S T AH M"],
    "info": ["IH N F OW"],
    "dolphin": ["D AA L F AH N"],
}

WAKE_JSGF = """#JSGF V1.0;
grammar bharat_wake;
public <wake> = (hey bharat | hey bharath | hello bharat | hi bharat | bharat) [<cmd>];
<cmd> = open bharat pc | open pc | open this pc | open files | open browser | open firefox | open settings | open terminal | open store | open app store | open security | open monitor | open hardware | open search | open wastebin | open trash | open updates | open backup | open languages | open ai | what time | time | date | today date | battery | battery status | ram | memory | storage | disk space | wifi | network | volume up | volume down | mute | unmute | lock screen | version | help;
"""

COMMAND_JSGF = """#JSGF V1.0;
grammar bharat_cmd;
public <command> = [<wake>] ( <open_cmd> | <status_cmd> | <audio_cmd> | <misc_cmd> );
<wake> = hey bharat | hey bharath | hello bharat | hi bharat | bharat;
<open_cmd> = (open | start | launch | show) (bharat pc | this pc | my computer | computer | drives | pc | files | file manager | dolphin | browser | firefox | internet | settings | terminal | konsole | console | app store | store | security | monitor | hardware | search | language | languages | wastebin | trash | updates | backup | bharat ai | ai);
<status_cmd> = [what is the | what | show | check] (time | date | today date | battery | battery status | charge | ram | memory | storage | disk | disk space | wifi | network | system info | version);
<audio_cmd> = volume up | volume down | increase volume | decrease volume | louder | quieter | mute | unmute | lock screen | lock;
<misc_cmd> = hello | hi | hey | namaste | help | close;
"""

GTTS_LANG_MAP = {
    "en": ("en", "co.in"),
    "hi": ("hi", "co.in"),
    "te": ("te", "co.in"),
    "ta": ("ta", "co.in"),
    "kn": ("kn", "co.in"),
    "ml": ("ml", "co.in"),
    "bn": ("bn", "co.in"),
    "mr": ("mr", "co.in"),
    "gu": ("gu", "co.in"),
    "pa": ("pa", "co.in"),
    "ur": ("ur", "co.in"),
}

# Tuned eSpeak NG fallback voices (slower, clearer pitch & amplitude)
ESPEAK_VOICE_MAP = {
    "en": "en-gb-x-rp+f3",
    "hi": "hi",
    "te": "te",
    "ta": "ta",
    "kn": "kn",
    "ml": "ml",
    "bn": "bn",
    "mr": "mr",
    "gu": "gu",
    "pa": "pa",
    "ur": "ur",
}


def ensure_assets() -> tuple[Path, Path, Path, Path]:
    """Generate custom dictionary, JSGF grammars, and soft wake chime WAV in ~/.cache/bharat-voice."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Custom dictionary with Indian-English pronunciations for BHARAT + missing words
    lines: list[str] = []
    for word, prons in sorted(EXTRA_PRONUNCIATIONS.items()):
        for idx, pron in enumerate(prons, start=1):
            key = word if idx == 1 else f"{word}({idx})"
            lines.append(f"{key} {pron}")
    dict_text = "\n".join(lines) + "\n"
    if not CUSTOM_DICT_PATH.is_file() or CUSTOM_DICT_PATH.read_text(encoding="utf-8", errors="ignore") != dict_text:
        CUSTOM_DICT_PATH.write_text(dict_text, encoding="utf-8")

    # 2. JSGF grammars
    WAKE_GRAM_PATH.write_text(WAKE_JSGF, encoding="utf-8")
    CUSTOM_GRAM_PATH.write_text(COMMAND_JSGF, encoding="utf-8")

    # 3. Soft two-note ascending chime WAV (523 Hz -> 659 Hz, 16 kHz mono PCM)
    if not CHIME_WAV_PATH.is_file():
        sr = 16000
        samples = array.array("h")
        for freq, dur in ((523.25, 0.10), (659.25, 0.14)):
            n = int(sr * dur)
            for i in range(n):
                env = math.sin(math.pi * i / n)
                val = int(9000 * env * math.sin(2.0 * math.pi * freq * i / sr))
                samples.append(val)
        with wave.open(str(CHIME_WAV_PATH), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(samples.tobytes())

    return CUSTOM_DICT_PATH, CUSTOM_GRAM_PATH, WAKE_GRAM_PATH, CHIME_WAV_PATH


def has_recorder() -> str:
    if shutil.which("pw-record"):
        return "pw-record"
    if shutil.which("arecord"):
        return "arecord"
    return ""


def has_player() -> str:
    if shutil.which("pw-play"):
        return "pw-play"
    if shutil.which("aplay"):
        return "aplay"
    return ""


def has_offline_stt() -> bool:
    return bool(
        shutil.which("pocketsphinx_continuous")
        and PS_HMM.is_dir()
        and PS_DICT.is_file()
    )


def has_any_tts() -> bool:
    return bool(
        (shutil.which("mpg123") and _has_gtts())
        or (shutil.which("text2wave") and has_player())
        or shutil.which("espeak-ng")
        or shutil.which("spd-say")
    )


def _has_gtts() -> bool:
    try:
        import gtts  # type: ignore[import-not-found]  # noqa: F401

        return True
    except Exception:
        return False


def detect_microphone() -> tuple[bool, str]:
    """Return (available, description) for audio capture hardware."""
    if shutil.which("wpctl"):
        try:
            res = subprocess.run(["wpctl", "status"], capture_output=True, text=True, timeout=3, check=False)
            if res.returncode == 0 and "Sources:" in res.stdout:
                section = res.stdout.split("Sources:", 1)[1].split("Filters:", 1)[0].split("Streams:", 1)[0]
                if "Dummy" in section and section.count(".") <= 1:
                    return False, "No physical microphone detected (check audio device / QEMU hda-duplex)."
                return True, "PipeWire microphone source detected."
        except Exception:
            pass
    if shutil.which("arecord"):
        try:
            res = subprocess.run(["arecord", "-l"], capture_output=True, text=True, timeout=3, check=False)
            if res.returncode == 0 and "card " in res.stdout.lower():
                return True, "ALSA microphone device detected."
            return False, "No microphone found (arecord -l returned no capture cards)."
        except Exception:
            pass
    return bool(has_recorder()), ("Audio recorder present." if has_recorder() else "No recorder tool installed.")


def play_chime() -> None:
    try:
        _, _, _, chime = ensure_assets()
        player = has_player()
        if player == "pw-play":
            subprocess.Popen(["pw-play", str(chime)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif player == "aplay":
            subprocess.Popen(["aplay", "-q", str(chime)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def compute_wav_rms_percent(wav_path: Path) -> float:
    """Return peak-normalized RMS energy percentage (0..100) for a 16-bit PCM WAV."""
    try:
        with wave.open(str(wav_path), "rb") as wf:
            n_frames = wf.getnframes()
            if n_frames <= 0:
                return 0.0
            raw = wf.readframes(n_frames)
        if len(raw) < 2:
            return 0.0
        count = len(raw) // 2
        samples = struct.unpack(f"<{count}h", raw[: count * 2])
        sq_sum = 0.0
        for s in samples:
            sq_sum += s * s
        rms = math.sqrt(sq_sum / count)
        # Map 0..6000 RMS comfortably into 0..100% display scale
        return min(100.0, (rms / 6000.0) * 100.0)
    except Exception:
        return 0.0


def is_mic_locked() -> bool:
    """Return True if a live process currently holds the mic lockfile (auto-cleans stale locks)."""
    if not MIC_LOCK_PATH.is_file():
        return False
    try:
        raw = MIC_LOCK_PATH.read_text(encoding="utf-8", errors="ignore").strip()
        pid = int(raw)
        if pid <= 0:
            MIC_LOCK_PATH.unlink(missing_ok=True)
            return False
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except (ValueError, ProcessLookupError, OSError):
        try:
            MIC_LOCK_PATH.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def _acquire_mic_lock() -> None:
    try:
        MIC_LOCK_PATH.write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass


def _release_mic_lock() -> None:
    try:
        if MIC_LOCK_PATH.is_file() and MIC_LOCK_PATH.read_text(encoding="utf-8", errors="ignore").strip() == str(os.getpid()):
            MIC_LOCK_PATH.unlink(missing_ok=True)
    except OSError:
        pass


def record_wav(wav_path: Path, stop_event: threading.Event, max_seconds: float) -> tuple[bool, str]:
    """Record 16 kHz mono 16-bit PCM WAV via PipeWire (or ALSA fallback) with mic lockfile."""
    recorder = has_recorder()
    if not recorder:
        return False, "No microphone recorder (pw-record / arecord) found."
    if recorder == "pw-record":
        cmd = ["pw-record", "--rate=16000", "--channels=1", "--format=s16", str(wav_path)]
    else:
        cmd = ["arecord", "-q", "-f", "S16_LE", "-r", "16000", "-c", "1", "-t", "wav", str(wav_path)]

    _acquire_mic_lock()
    proc = None
    try:
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except OSError as exc:
            return False, f"Could not open microphone: {exc}"

        elapsed = 0.0
        step = 0.08
        while elapsed < max_seconds and not stop_event.is_set():
            if proc.poll() is not None:
                break
            stop_event.wait(step)
            elapsed += step

        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)

        if not wav_path.is_file() or wav_path.stat().st_size < 1024:
            err = ""
            if proc.stderr:
                try:
                    err = proc.stderr.read().decode("utf-8", errors="ignore").strip()
                except Exception:
                    pass
            return False, f"No microphone audio captured{(': ' + err[:120]) if err else ''}. Check mic device or mute."
        return True, "ok"
    finally:
        if proc and proc.poll() is None:
            proc.kill()
        _release_mic_lock()


def record_wav_vad(
    wav_path: Path,
    stop_event: threading.Event,
    max_seconds: float = 8.0,
    silence_stop_sec: float = 1.2,
    on_level: Callable[[float], None] | None = None,
) -> tuple[bool, str, float]:
    """Siri-style smart recording: live RMS callback + auto-stop after speech finishes.

    Returns (ok, status_or_err, peak_rms_percent). Uses a per-user mic lockfile so
    background wake_daemon and foreground GUI never contend for PipeWire capture.
    """
    recorder = has_recorder()
    if not recorder:
        return False, "No microphone recorder (pw-record / arecord) found.", 0.0
    if recorder == "pw-record":
        cmd = ["pw-record", "--rate=16000", "--channels=1", "--format=s16", str(wav_path)]
    else:
        cmd = ["arecord", "-q", "-f", "S16_LE", "-r", "16000", "-c", "1", "-t", "wav", str(wav_path)]

    _acquire_mic_lock()

    proc = None
    peak_rms = 0.0
    try:
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except OSError as exc:
            return False, f"Could not open microphone: {exc}", 0.0

        elapsed = 0.0
        step = 0.12
        speech_started = False
        silence_after_speech = 0.0
        last_byte_pos = 44  # Skip WAV header

        while elapsed < max_seconds and not stop_event.is_set():
            if proc.poll() is not None:
                break
            stop_event.wait(step)
            elapsed += step

            # Read newest PCM chunk to drive live Siri orb waveform + VAD
            try:
                if wav_path.is_file():
                    size = wav_path.stat().st_size
                    if size - last_byte_pos >= 640:
                        with open(wav_path, "rb") as rf:
                            rf.seek(last_byte_pos)
                            chunk = rf.read(size - last_byte_pos)
                        even = len(chunk) - (len(chunk) % 2)
                        if even >= 2:
                            last_byte_pos += even
                            samples = struct.unpack(f"<{even // 2}h", chunk[:even])
                            sq_sum = 0.0
                            for s in samples:
                                sq_sum += s * s
                            rms = math.sqrt(sq_sum / (even // 2))
                            pct = min(100.0, (rms / 5000.0) * 100.0)
                            peak_rms = max(peak_rms, pct)
                            if on_level is not None:
                                on_level(pct)
                            if pct >= 7.0:
                                speech_started = True
                                silence_after_speech = 0.0
                            elif speech_started:
                                silence_after_speech += step
                                if silence_after_speech >= silence_stop_sec and elapsed >= 1.2:
                                    break
            except Exception:
                pass

        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)

        if not wav_path.is_file() or wav_path.stat().st_size < 1024:
            err = ""
            if proc and proc.stderr:
                try:
                    err = proc.stderr.read().decode("utf-8", errors="ignore").strip()
                except Exception:
                    pass
            return False, f"No microphone audio captured{(': ' + err[:120]) if err else ''}. Check mic mute/device.", 0.0
        return True, "ok", peak_rms
    finally:
        if proc and proc.poll() is None:
            proc.kill()
        _release_mic_lock()


def transcribe_wav(wav_path: Path, mode: str = "command") -> tuple[bool, str]:
    """Run PocketSphinx offline with true KWS ('wake'), JSGF ('command'), or full LM ('freeform')."""
    if not has_offline_stt():
        return False, "Offline STT (pocketsphinx + pocketsphinx-en-us) is not installed."
    custom_dict, cmd_gram, _, _ = ensure_assets()

    if mode == "wake":
        # True KWS acoustic scoring — NEVER forced-alignment JSGF (which false-triggers on fan noise!)
        ps_cmd = [
            "pocketsphinx_continuous",
            "-infile",
            str(wav_path),
            "-hmm",
            str(PS_HMM),
            "-keyphrase",
            "hey bharat",
            "-kws_threshold",
            "1e-25",
            "-dict",
            str(PS_DICT),
            "-logfn",
            "/dev/null",
        ]
    elif mode == "command":
        ps_cmd = [
            "pocketsphinx_continuous",
            "-infile",
            str(wav_path),
            "-hmm",
            str(PS_HMM),
            "-jsgf",
            str(cmd_gram),
            "-dict",
            str(custom_dict),
            "-logfn",
            "/dev/null",
        ]
    else:
        ps_cmd = [
            "pocketsphinx_continuous",
            "-infile",
            str(wav_path),
            "-hmm",
            str(PS_HMM),
            "-lm",
            str(PS_LM),
            "-dict",
            str(PS_DICT),
            "-logfn",
            "/dev/null",
        ]

    try:
        ps = subprocess.run(ps_cmd, capture_output=True, text=True, timeout=15, check=False)
    except subprocess.TimeoutExpired:
        return False, "Speech recognition timed out."

    if ps.returncode != 0:
        return False, "Speech recognition engine failed."

    heard = re.sub(r"\s+", " ", (ps.stdout or "").strip()).lower()
    if not heard:
        return False, "No speech detected. Speak clearly close to your microphone."
    return True, heard


def is_wake_phrase(text: str) -> tuple[bool, str]:
    """Return (matched, trailing_command) when text starts with/contains 'Hey Bharat'."""
    norm = re.sub(r"\s+", " ", (text or "").strip().lower().strip(".,!?"))
    patterns = [
        r"\b(?:hey|hello|hi)\s+bharath?\b\s*(.*)",
        r"\bbharath?\b\s+(.*)",
    ]
    for pat in patterns:
        m = re.search(pat, norm)
        if m:
            return True, m.group(1).strip()
    if norm in {"bharat", "bharath"}:
        return True, ""
    return False, ""


def speak_natural(text: str, lang: str = "en", prefer_natural: bool = True) -> tuple[bool, str]:
    """Speak clearly using: 1) Natural gTTS (online, Indian accent/languages), 2) Festival (offline EN), 3) Tuned eSpeak NG (offline all)."""
    clean = (text or "").strip()
    if not clean:
        return False, "Nothing to speak."

    # 1. Natural cloud voice (gTTS -> mpg123) when online & available
    if prefer_natural and shutil.which("mpg123") and _has_gtts():
        try:
            from gtts import gTTS  # type: ignore[import-not-found]

            g_lang, g_tld = GTTS_LANG_MAP.get(lang, ("en", "co.in"))
            with tempfile.TemporaryDirectory(prefix="bharat-tts-") as tmp:
                mp3 = Path(tmp) / "reply.mp3"
                tts = gTTS(text=clean, lang=g_lang, tld=g_tld, slow=False)
                tts.save(str(mp3))
                if mp3.is_file() and mp3.stat().st_size > 200:
                    proc = subprocess.run(
                        ["mpg123", "-q", str(mp3)],
                        capture_output=True,
                        timeout=30,
                        check=False,
                    )
                    if proc.returncode == 0:
                        return True, "Natural Voice (gTTS)"
        except Exception:
            pass  # Offline or network timeout — silently fall back to offline engines

    # 2. Festival diphone TTS (smoother offline English)
    player = has_player()
    if lang == "en" and shutil.which("text2wave") and player:
        try:
            with tempfile.TemporaryDirectory(prefix="bharat-fest-") as tmp:
                wav = Path(tmp) / "reply.wav"
                proc = subprocess.run(
                    ["text2wave", "-o", str(wav)],
                    input=clean,
                    text=True,
                    capture_output=True,
                    timeout=20,
                    check=False,
                )
                if proc.returncode == 0 and wav.is_file() and wav.stat().st_size > 400:
                    play_cmd = ["pw-play", str(wav)] if player == "pw-play" else ["aplay", "-q", str(wav)]
                    r2 = subprocess.run(play_cmd, capture_output=True, timeout=30, check=False)
                    if r2.returncode == 0:
                        return True, "Offline Voice (Festival)"
        except Exception:
            pass

    # 3. Tuned eSpeak NG (slower, clearer pitch & volume, supports all 11 languages offline)
    if shutil.which("espeak-ng"):
        voice = ESPEAK_VOICE_MAP.get(lang, "en-gb-x-rp+f3")
        speed = "142" if lang == "en" else "138"
        res = subprocess.run(
            ["espeak-ng", "-v", voice, "-s", speed, "-p", "52", "-a", "175", "-g", "4", clean],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if res.returncode == 0:
            return True, f"Offline Voice (eSpeak NG: {voice})"
        if lang != "en":
            res2 = subprocess.run(
                ["espeak-ng", "-v", "en-gb-x-rp+f3", "-s", "142", "-p", "52", "-a", "175", clean],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if res2.returncode == 0:
                return True, "Offline Voice (eSpeak NG EN fallback)"
        return False, (res.stderr or "eSpeak NG failed.").strip()

    if shutil.which("spd-say"):
        res = subprocess.run(["spd-say", "-w", clean], capture_output=True, timeout=30, check=False)
        return (res.returncode == 0), ("speech-dispatcher" if res.returncode == 0 else "spd-say failed")
    return False, "No TTS engine installed."


def transcribe_utterance_openai(
    wav_path: Path,
    api_key: str,
    language: str = "en",
    timeout: int = 20,
) -> tuple[bool, str]:
    """Explicit single-utterance OpenAI Whisper STT (used ONLY when user enables Cloud STT for TE/HI/EN).

    Never called from the continuous background wake-word loop.
    """
    import json
    import urllib.error
    import urllib.request
    import uuid

    if not api_key:
        return False, "OpenAI API key is required for cloud Telugu/Hindi speech recognition."
    if not wav_path.is_file() or wav_path.stat().st_size < 1024:
        return False, "Audio clip is empty."

    boundary = f"----BharatVoice{uuid.uuid4().hex}"
    audio_bytes = wav_path.read_bytes()
    parts: list[bytes] = []

    def _field(name: str, val: str) -> None:
        parts.append(f"--{boundary}\r\n".encode("utf-8"))
        parts.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n{val}\r\n'.encode("utf-8"))

    _field("model", "whisper-1")
    if language in {"en", "te", "hi"}:
        _field("language", language)
    parts.append(f"--{boundary}\r\n".encode("utf-8"))
    parts.append(b'Content-Disposition: form-data; name="file"; filename="utterance.wav"\r\n')
    parts.append(b"Content-Type: audio/wav\r\n\r\n")
    parts.append(audio_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)

    req = urllib.request.Request(
        "https://api.openai.com/v1/audio/transcriptions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = str(data.get("text") or "").strip()
        if not text:
            return False, "No speech detected in utterance."
        return True, text
    except urllib.error.HTTPError as exc:
        return False, f"Cloud STT error (HTTP {exc.code})."
    except Exception:
        return False, "Cloud STT unavailable (offline or network error)."

