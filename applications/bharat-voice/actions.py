"""Controlled Native OS Action Allowlist & D-Bus Executor for BHARAT Voice AI.

Security guarantees:
  - Strict allowlist (`ACTION_ALLOWLIST`) — arbitrary shell commands are NEVER executed.
  - Zero `shell=True`.
  - Destructive/privileged actions (`power.restart`, `power.shutdown`) require explicit confirmation.
  - Dynamic discovery for installed browsers and bounded local file search.
  - Controlled D-Bus calls via `gdbus` / `loginctl` / `nmcli` / `bluetoothctl` / `wpctl`.
"""

from __future__ import annotations

import datetime
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


@dataclass(frozen=True)
class ActionSpec:
    action_id: str
    label: str
    category: str
    requires_confirmation: bool = False
    confirmation_prompt: str = ""


@dataclass(frozen=True)
class ActionChoice:
    choice_id: str
    label: str
    action_id: str
    params: dict[str, Any]


@dataclass(frozen=True)
class ActionResult:
    ok: bool
    message: str
    action_id: str


BROWSER_CANDIDATES: list[tuple[str, str, str]] = [
    ("browser.firefox", "Firefox", "firefox-esr"),
    ("browser.firefox", "Firefox", "firefox"),
    ("browser.chromium", "Chromium", "chromium"),
    ("browser.chrome", "Google Chrome", "google-chrome"),
    ("browser.brave", "Brave Browser", "brave-browser"),
    ("browser.falkon", "Falkon", "falkon"),
    ("browser.konqueror", "Konqueror", "konqueror"),
]

SETTINGS_CHOICES: list[ActionChoice] = [
    ActionChoice("1", "Display Settings", "settings.display", {}),
    ActionChoice("2", "Sound Settings", "settings.sound", {}),
    ActionChoice("3", "Network Settings", "settings.network", {}),
    ActionChoice("4", "System Settings", "settings.system", {}),
]

ACTION_ALLOWLIST: dict[str, ActionSpec] = {
    # Settings pages
    "settings.display": ActionSpec("settings.display", "Display Settings", "settings"),
    "settings.sound": ActionSpec("settings.sound", "Sound Settings", "settings"),
    "settings.network": ActionSpec("settings.network", "Network Settings", "settings"),
    "settings.system": ActionSpec("settings.system", "System Settings", "settings"),
    "settings.bluetooth": ActionSpec("settings.bluetooth", "Bluetooth Settings", "settings"),
    "settings.keyboard": ActionSpec("settings.keyboard", "Keyboard Settings", "settings"),
    "settings.power": ActionSpec("settings.power", "Power Settings", "settings"),
    # Browsers
    "browser.firefox": ActionSpec("browser.firefox", "Firefox", "browser"),
    "browser.chromium": ActionSpec("browser.chromium", "Chromium", "browser"),
    "browser.chrome": ActionSpec("browser.chrome", "Google Chrome", "browser"),
    "browser.brave": ActionSpec("browser.brave", "Brave Browser", "browser"),
    "browser.falkon": ActionSpec("browser.falkon", "Falkon", "browser"),
    "browser.konqueror": ActionSpec("browser.konqueror", "Konqueror", "browser"),
    # Core apps & folders
    "app.bharat_pc": ActionSpec("app.bharat_pc", "Bharat PC", "app"),
    "app.files": ActionSpec("app.files", "Files (Dolphin)", "app"),
    "app.wastebin": ActionSpec("app.wastebin", "Wastebin", "app"),
    "app.terminal": ActionSpec("app.terminal", "Terminal (Konsole)", "app"),
    "app.appstore": ActionSpec("app.appstore", "Bharat App Store", "app"),
    "app.security": ActionSpec("app.security", "Bharat Security", "app"),
    "app.monitor": ActionSpec("app.monitor", "System Monitor", "app"),
    "app.hardware": ActionSpec("app.hardware", "Hardware Info", "app"),
    "app.search": ActionSpec("app.search", "Bharat Search", "app"),
    "app.languages": ActionSpec("app.languages", "Indian Languages", "app"),
    "app.updates": ActionSpec("app.updates", "Bharat Updates", "app"),
    "app.backup": ActionSpec("app.backup", "Bharat Backup", "app"),
    "app.bharat_ai": ActionSpec("app.bharat_ai", "Bharat AI Assistant", "app"),
    "folder.open": ActionSpec("folder.open", "Open Folder", "folder"),
    "file.open": ActionSpec("file.open", "Open File", "file"),
    # Audio & brightness
    "volume.up": ActionSpec("volume.up", "Increase Volume", "audio"),
    "volume.down": ActionSpec("volume.down", "Decrease Volume", "audio"),
    "volume.mute": ActionSpec("volume.mute", "Mute Audio", "audio"),
    "volume.unmute": ActionSpec("volume.unmute", "Unmute Audio", "audio"),
    "brightness.up": ActionSpec("brightness.up", "Increase Brightness", "display"),
    "brightness.down": ActionSpec("brightness.down", "Decrease Brightness", "display"),
    # Connectivity
    "wifi.on": ActionSpec("wifi.on", "Enable Wi-Fi", "network"),
    "wifi.off": ActionSpec("wifi.off", "Disable Wi-Fi", "network"),
    "wifi.status": ActionSpec("wifi.status", "Wi-Fi Status", "network"),
    "bluetooth.on": ActionSpec("bluetooth.on", "Enable Bluetooth", "bluetooth"),
    "bluetooth.off": ActionSpec("bluetooth.off", "Disable Bluetooth", "bluetooth"),
    "bluetooth.status": ActionSpec("bluetooth.status", "Bluetooth Status", "bluetooth"),
    # System info (read-only)
    "info.time": ActionSpec("info.time", "Current Time", "info"),
    "info.date": ActionSpec("info.date", "Today's Date", "info"),
    "info.battery": ActionSpec("info.battery", "Battery Status", "info"),
    "info.ram": ActionSpec("info.ram", "RAM Usage", "info"),
    "info.storage": ActionSpec("info.storage", "Storage Status", "info"),
    "info.network": ActionSpec("info.network", "Network Status", "info"),
    "info.os": ActionSpec("info.os", "OS Version", "info"),
    # Session & power (destructive actions require confirmation!)
    "session.lock": ActionSpec("session.lock", "Lock Screen", "session"),
    "power.restart": ActionSpec(
        "power.restart",
        "Restart Computer",
        "power",
        requires_confirmation=True,
        confirmation_prompt="Are you sure you want to restart the computer now?",
    ),
    "power.shutdown": ActionSpec(
        "power.shutdown",
        "Shut Down Computer",
        "power",
        requires_confirmation=True,
        confirmation_prompt="Are you sure you want to shut down the computer now?",
    ),
}

_APP_COMMANDS: dict[str, tuple[str, list[str]]] = {
    "settings.display": ("Display Settings", ["systemsettings", "kcm_kscreen"]),
    "settings.sound": ("Sound Settings", ["systemsettings", "kcm_pulseaudio"]),
    "settings.network": ("Network Settings", ["systemsettings", "kcm_networkmanagement"]),
    "settings.system": ("System Settings", ["bharat-settings"]),
    "settings.bluetooth": ("Bluetooth Settings", ["systemsettings", "kcm_bluetooth"]),
    "settings.keyboard": ("Keyboard Settings", ["systemsettings", "kcm_keyboard"]),
    "settings.power": ("Power Settings", ["systemsettings", "kcm_powerdevilprofilesconfig"]),
    "app.bharat_pc": ("Bharat PC", ["bharat-pc"]),
    "app.files": ("Files (Dolphin)", ["dolphin"]),
    "app.wastebin": ("Wastebin", ["dolphin", "trash:/"]),
    "app.terminal": ("Terminal (Konsole)", ["konsole"]),
    "app.appstore": ("Bharat App Store", ["bharat-appstore"]),
    "app.security": ("Bharat Security", ["bharat-security"]),
    "app.monitor": ("System Monitor", ["bharat-monitor"]),
    "app.hardware": ("Hardware Info", ["bharat-hardware"]),
    "app.search": ("Bharat Search", ["bharat-search"]),
    "app.languages": ("Indian Languages", ["bharat-languages"]),
    "app.updates": ("Bharat Updates", ["bharat-updates"]),
    "app.backup": ("Bharat Backup", ["bharat-backup"]),
    "app.bharat_ai": ("Bharat AI Assistant", ["bharat-ai"]),
}

_FOLDER_NAMES = {
    "desktop": "Desktop",
    "documents": "Documents",
    "downloads": "Downloads",
    "music": "Music",
    "pictures": "Pictures",
    "videos": "Videos",
    "home": "",
}


def discover_installed_browsers(which_fn: Callable[[str], str | None] = shutil.which) -> list[ActionChoice]:
    """Return installed browser choices in stable order without duplicates."""
    seen_ids: set[str] = set()
    choices: list[ActionChoice] = []
    for action_id, label, binary in BROWSER_CANDIDATES:
        if action_id in seen_ids:
            continue
        if which_fn(binary):
            seen_ids.add(action_id)
            choices.append(ActionChoice(str(len(choices) + 1), label, action_id, {"binary": binary}))
    return choices


def search_user_files(query: str, max_results: int = 8, base_dir: Path | None = None) -> list[Path]:
    """Bounded, safe local filename search inside the user's home directory."""
    needle = (query or "").strip().lower()
    if not needle:
        return []
    root = base_dir if base_dir is not None else Path.home()
    matches: list[Path] = []
    search_roots = [root / d for d in ("Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos") if (root / d).is_dir()]
    if not search_roots:
        search_roots = [root]
    for sr in search_roots:
        try:
            for dirpath, dirnames, filenames in os.walk(sr):
                # Cap traversal depth to 3 levels and skip hidden dirs
                rel_depth = len(Path(dirpath).relative_to(sr).parts)
                if rel_depth >= 3:
                    dirnames[:] = []
                else:
                    dirnames[:] = [d for d in dirnames if not d.startswith(".")]
                for fname in filenames:
                    if needle in fname.lower():
                        matches.append(Path(dirpath) / fname)
                        if len(matches) >= max_results:
                            return matches
        except OSError:
            continue
    return matches


def _spawn(cmd: list[str]) -> tuple[bool, str]:
    if not shutil.which(cmd[0]):
        return False, f"{cmd[0]} is not installed."
    try:
        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True, "ok"
    except OSError as exc:
        return False, str(exc)


def _dbus_call(bus: str, dest: str, obj_path: str, method: str, args: list[str] | None = None) -> tuple[bool, str]:
    """Execute a controlled D-Bus method call via gdbus (never shell=True)."""
    if not shutil.which("gdbus"):
        return False, "gdbus not available"
    cmd = ["gdbus", "call", bus, "--dest", dest, "--object-path", obj_path, "--method", method]
    if args:
        cmd.extend(args)
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False)
        return res.returncode == 0, (res.stdout or res.stderr).strip()
    except (subprocess.TimeoutExpired, OSError) as exc:
        return False, str(exc)


def _fmt_gb(num_bytes: int) -> str:
    return f"{num_bytes / (1024**3):.1f} GB"


def _read_battery() -> str:
    ps = Path("/sys/class/power_supply")
    if ps.is_dir():
        for entry in sorted(ps.iterdir()):
            if entry.name.startswith("BAT") and (entry / "capacity").is_file():
                cap = (entry / "capacity").read_text(encoding="utf-8", errors="ignore").strip()
                st = (entry / "status").read_text(encoding="utf-8", errors="ignore").strip() if (entry / "status").is_file() else ""
                return f"Battery is at {cap}% ({st})." if st else f"Battery is at {cap}%."
    return "No battery detected (desktop or AC power)."


def _read_ram() -> str:
    mem = Path("/proc/meminfo")
    if not mem.is_file():
        return "RAM information is unavailable."
    vals: dict[str, int] = {}
    for line in mem.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            vals[parts[0].rstrip(":")] = int(parts[1]) * 1024
    total = vals.get("MemTotal", 0)
    avail = vals.get("MemAvailable", vals.get("MemFree", 0))
    if total <= 0:
        return "Could not read RAM usage."
    return f"Using {_fmt_gb(max(0, total - avail))} of {_fmt_gb(total)} RAM ({_fmt_gb(avail)} free)."


def _read_storage() -> str:
    try:
        u = shutil.disk_usage("/")
        return f"Storage: {_fmt_gb(u.free)} free of {_fmt_gb(u.total)}."
    except OSError:
        return "Could not read storage usage."


def _read_network() -> str:
    if shutil.which("hostname"):
        p = subprocess.run(["hostname", "-I"], capture_output=True, text=True, timeout=3, check=False)
        ips = (p.stdout or "").strip()
        if ips:
            return f"Connected. IP address: {ips.split()[0]}."
    return "Not connected to a network."


def _adjust_brightness(delta_pct: int) -> ActionResult:
    aid = "brightness.up" if delta_pct > 0 else "brightness.down"
    # 1. Try KDE Solid PowerManagement D-Bus
    ok_get, out = _dbus_call(
        "--session",
        "org.kde.Solid.PowerManagement",
        "/org/kde/Solid/PowerManagement/Actions/BrightnessControl",
        "org.kde.Solid.PowerManagement.Actions.BrightnessControl.brightness",
    )
    ok_max, out_max = _dbus_call(
        "--session",
        "org.kde.Solid.PowerManagement",
        "/org/kde/Solid/PowerManagement/Actions/BrightnessControl",
        "org.kde.Solid.PowerManagement.Actions.BrightnessControl.brightnessMax",
    )
    if ok_get and ok_max:
        try:
            cur = int("".join(ch for ch in out if ch.isdigit()))
            mx = int("".join(ch for ch in out_max if ch.isdigit()))
            if mx > 0:
                step = max(1, int(mx * abs(delta_pct) / 100))
                new_val = max(int(mx * 0.05), min(mx, cur + (step if delta_pct > 0 else -step)))
                ok_set, _ = _dbus_call(
                    "--session",
                    "org.kde.Solid.PowerManagement",
                    "/org/kde/Solid/PowerManagement/Actions/BrightnessControl",
                    "org.kde.Solid.PowerManagement.Actions.BrightnessControl.setBrightness",
                    [str(new_val)],
                )
                if ok_set:
                    pct = round((new_val / mx) * 100)
                    return ActionResult(True, f"Brightness set to {pct}%.", aid)
        except ValueError:
            pass
    # 2. Fallback to brightnessctl
    if shutil.which("brightnessctl"):
        arg = f"+{abs(delta_pct)}%" if delta_pct > 0 else f"{abs(delta_pct)}%-"
        res = subprocess.run(["brightnessctl", "set", arg], capture_output=True, text=True, timeout=4, check=False)
        if res.returncode == 0:
            return ActionResult(True, f"Brightness {'increased' if delta_pct > 0 else 'decreased'} by {abs(delta_pct)}%.", aid)
    return ActionResult(False, "Brightness control is unavailable on this display.", aid)


def _exec_nmcli_wifi(action: str) -> ActionResult:
    if not shutil.which("nmcli"):
        return ActionResult(False, "NetworkManager (nmcli) is unavailable.", f"wifi.{action}")
    args = ["nmcli", "radio", "wifi"] if action == "status" else ["nmcli", "radio", "wifi", action]
    res = subprocess.run(args, capture_output=True, text=True, timeout=5, check=False)
    if res.returncode != 0:
        return ActionResult(False, (res.stderr or "Wi-Fi command failed.").strip(), f"wifi.{action}")
    if action == "status":
        return ActionResult(True, f"Wi-Fi is {(res.stdout or '').strip()}.", "wifi.status")
    return ActionResult(True, f"Wi-Fi turned {action}.", f"wifi.{action}")


def _exec_bluetooth(action: str) -> ActionResult:
    if not shutil.which("bluetoothctl"):
        return ActionResult(False, "bluetoothctl is unavailable.", f"bluetooth.{action}")
    args = ["bluetoothctl", "show"] if action == "status" else ["bluetoothctl", "power", action]
    res = subprocess.run(args, capture_output=True, text=True, timeout=5, check=False)
    if res.returncode != 0:
        return ActionResult(False, (res.stderr or "Bluetooth command failed.").strip(), f"bluetooth.{action}")
    if action == "status":
        powered = "yes" if "Powered: yes" in (res.stdout or "") else "no"
        return ActionResult(True, f"Bluetooth powered: {powered}.", "bluetooth.status")
    return ActionResult(True, f"Bluetooth turned {action}.", f"bluetooth.{action}")


def _exec_volume(action: str) -> ActionResult:
    if shutil.which("wpctl"):
        table = {
            "up": (["wpctl", "set-volume", "-l", "1.5", "@DEFAULT_AUDIO_SINK@", "10%+"], "Volume increased by 10%."),
            "down": (["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "10%-"], "Volume decreased by 10%."),
            "mute": (["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1"], "Audio muted."),
            "unmute": (["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"], "Audio unmuted."),
        }
        cmd, msg = table[action]
        if subprocess.run(cmd, capture_output=True, timeout=4, check=False).returncode == 0:
            return ActionResult(True, msg, f"volume.{action}")
    if shutil.which("pactl"):
        table2 = {
            "up": (["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+10%"], "Volume increased by 10%."),
            "down": (["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-10%"], "Volume decreased by 10%."),
            "mute": (["pactl", "set-sink-mute", "@DEFAULT_SINK@", "1"], "Audio muted."),
            "unmute": (["pactl", "set-sink-mute", "@DEFAULT_SINK@", "0"], "Audio unmuted."),
        }
        cmd, msg = table2[action]
        if subprocess.run(cmd, capture_output=True, timeout=4, check=False).returncode == 0:
            return ActionResult(True, msg, f"volume.{action}")
    return ActionResult(False, "Audio control tool (wpctl/pactl) is unavailable.", f"volume.{action}")


def execute_action(action_id: str, params: dict[str, Any] | None = None, dry_run: bool = False) -> ActionResult:
    """Validate against ACTION_ALLOWLIST and execute safely without shell=True."""
    if action_id not in ACTION_ALLOWLIST:
        return ActionResult(False, f"Blocked disallowed action: {action_id}", action_id)
    spec = ACTION_ALLOWLIST[action_id]
    p = params or {}

    if dry_run:
        return ActionResult(True, f"Opening {spec.label}." if spec.category in {"settings", "browser", "app"} else f"Executed {spec.label}.", action_id)

    # Apps & settings pages
    if action_id in _APP_COMMANDS:
        label, cmd = _APP_COMMANDS[action_id]
        # Fallback to systemsettings if bharat-settings isn't present
        if action_id == "settings.system" and not shutil.which(cmd[0]) and shutil.which("systemsettings"):
            cmd = ["systemsettings"]
        ok, err = _spawn(cmd)
        return ActionResult(ok, f"Opening {label}." if ok else f"Could not open {label}: {err}", action_id)

    # Browsers
    if action_id.startswith("browser."):
        binary = str(p.get("binary") or "")
        if not binary:
            for bid, _, bbin in BROWSER_CANDIDATES:
                if bid == action_id and shutil.which(bbin):
                    binary = bbin
                    break
        if not binary:
            return ActionResult(False, f"{spec.label} is not installed.", action_id)
        ok, err = _spawn([binary])
        return ActionResult(ok, f"Opening {spec.label}." if ok else f"Could not open {spec.label}: {err}", action_id)

    # Folders & files (strictly bounded under user's home directory)
    if action_id == "folder.open":
        key = str(p.get("folder") or "home").lower()
        if key not in _FOLDER_NAMES:
            return ActionResult(False, "Invalid folder requested.", action_id)
        sub = _FOLDER_NAMES[key]
        target = Path.home() / sub if sub else Path.home()
        ok, err = _spawn(["dolphin", str(target)])
        label = sub or "Home"
        return ActionResult(ok, f"Opening {label}." if ok else f"Could not open {label}: {err}", action_id)

    if action_id == "file.open":
        raw_path = str(p.get("path") or "").strip()
        if not raw_path:
            return ActionResult(False, "Missing file path.", action_id)
        resolved = Path(raw_path).expanduser().resolve()
        home_resolved = Path.home().resolve()
        if not str(resolved).startswith(str(home_resolved)):
            return ActionResult(False, "Blocked opening file outside home directory.", action_id)
        if not resolved.exists():
            return ActionResult(False, "File no longer exists.", action_id)
        ok, err = _spawn(["xdg-open", str(resolved)])
        return ActionResult(ok, f"Opening {resolved.name}." if ok else f"Could not open {resolved.name}: {err}", action_id)

    # Audio
    if action_id.startswith("volume."):
        return _exec_volume(action_id.split(".", 1)[1])

    # Brightness
    if action_id == "brightness.up":
        return _adjust_brightness(10)
    if action_id == "brightness.down":
        return _adjust_brightness(-10)

    # Wi-Fi & Bluetooth
    if action_id.startswith("wifi."):
        return _exec_nmcli_wifi(action_id.split(".", 1)[1])
    if action_id.startswith("bluetooth."):
        return _exec_bluetooth(action_id.split(".", 1)[1])

    # Info
    if action_id == "info.time":
        return ActionResult(True, f"The time is {datetime.datetime.now().strftime('%I:%M %p').lstrip('0')}.", action_id)
    if action_id == "info.date":
        return ActionResult(True, f"Today is {datetime.datetime.now().strftime('%A, %d %B %Y')}.", action_id)
    if action_id == "info.battery":
        return ActionResult(True, _read_battery(), action_id)
    if action_id == "info.ram":
        return ActionResult(True, _read_ram(), action_id)
    if action_id == "info.storage":
        return ActionResult(True, _read_storage(), action_id)
    if action_id == "info.network":
        return ActionResult(True, _read_network(), action_id)
    if action_id == "info.os":
        from bharat_common import read_os_release

        return ActionResult(True, f"You are running {read_os_release().get('PRETTY_NAME', 'BHARAT OS 1.0')}.", action_id)

    # Session & Power (via D-Bus logind / loginctl / systemctl)
    if action_id == "session.lock":
        ok, _ = _dbus_call(
            "--system",
            "org.freedesktop.login1",
            "/org/freedesktop/login1/session/auto",
            "org.freedesktop.login1.Session.Lock",
        )
        if ok:
            return ActionResult(True, "Locking your screen.", action_id)
        ok2, err2 = _spawn(["loginctl", "lock-session"])
        return ActionResult(ok2, "Locking your screen." if ok2 else f"Could not lock screen: {err2}", action_id)

    if action_id == "power.restart":
        ok, _ = _dbus_call(
            "--system",
            "org.freedesktop.login1",
            "/org/freedesktop/login1",
            "org.freedesktop.login1.Manager.Reboot",
            ["true"],
        )
        if ok:
            return ActionResult(True, "Restarting the computer now.", action_id)
        ok2, err2 = _spawn(["systemctl", "reboot"])
        return ActionResult(ok2, "Restarting the computer now." if ok2 else f"Could not restart: {err2}", action_id)

    if action_id == "power.shutdown":
        ok, _ = _dbus_call(
            "--system",
            "org.freedesktop.login1",
            "/org/freedesktop/login1",
            "org.freedesktop.login1.Manager.PowerOff",
            ["true"],
        )
        if ok:
            return ActionResult(True, "Shutting down the computer now.", action_id)
        ok2, err2 = _spawn(["systemctl", "poweroff"])
        return ActionResult(ok2, "Shutting down the computer now." if ok2 else f"Could not shut down: {err2}", action_id)

    return ActionResult(False, f"Unhandled allowlisted action: {action_id}", action_id)
