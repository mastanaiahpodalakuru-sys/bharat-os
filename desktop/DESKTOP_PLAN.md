# BHARAT OS — Initial Desktop Development Plan

## 1. Visual Identity & Design System

**Brand:** BHARAT OS — *Made in India. Designed for Everyone.*  
**Owner:** Ganadhipa M.S Softwares Technologies Pvt Ltd  
*(Strict rule: No national/government emblems or implied government endorsement.)*

### Core Color Tokens
| Token | Hex | Usage |
| :--- | :--- | :--- |
| **Midnight Navy** | `#0B132B` | Primary dark surfaces, panel background, SDDM backdrop, boot splash |
| **Deep Indigo Slate** | `#1C2541` | Elevated cards, window titlebars, sidebars |
| **Saffron Accent** | `#FF9933` | Primary focus rings, active highlights, launcher brand accent |
| **Indian Green** | `#138808` | Success states, security-verified badges, healthy system indicators |
| **Pure Ivory / Mist** | `#F4F6F9` | Light theme canvas, high-contrast body text on dark surfaces |

### Branding Deliverables (Phase 4)
1. Vector logo (`SVG`) + scaled PNG icons (`16px` to `512px`).
2. Default light & dark wallpapers inspired by Indian geometry and Midnight Navy/Saffron/Green gradients.
3. **Plymouth** boot splash theme (`bharat-splash`).
4. **SDDM** login screen theme (`bharat-sddm`).
5. **KScreenLocker** lock screen styling.
6. Custom **KDE Plasma Look-and-Feel** package (`org.bharatos.desktop`), color scheme (`BharatMidnight.colors`, `BharatDaylight.colors`), and desktop/application icons.

---

## 2. Windows-Familiar KDE Plasma 6 Layout (Phase 5)

Designed so users transitioning from Windows feel immediately productive:
* **Bottom Taskbar (44 px):**
  * Left: Bharat OS Start Button (Kickoff / custom QML launcher), Search, Task View.
  * Center-Left: Pinned apps + Icons-and-Text or Icon-only Task Manager with window previews.
  * Right: System Tray (NetworkManager, PipeWire Volume, Language/Input switcher, Security/Update status, Notification Center, Clock & Calendar).
* **Desktop Shortcuts & File Integration:**
  * Clean desktop folder view with familiar icons (*This PC / Home*, *Trash*, *Bharat Welcome*).
  * Dolphin sidebar presets and context actions (*Bharat Backup*, *Scan with Bharat Security*).
* **Familiar Shortcuts:**
  * `Meta` -> Open Bharat Start Menu
  * `Meta + E` -> Open Dolphin File Manager
  * `Meta + L` -> Lock Screen
  * `Meta + I` -> Open Bharat Settings
  * `Ctrl + Shift + Esc` -> Open Bharat System Monitor
* **Display & Multi-Monitor:** `kscreen` + KWin Wayland/X11 fractional scaling and per-monitor arrangement integrated into Bharat Settings.

---

## 3. Core Applications Architecture (Phase 6)

All 10 applications will be developed as standalone native Linux applications (Qt 6 / QML / C++20 / Python) packaged as `.deb` files—never browser wrappers:

| # | Application | Tech Stack | Real Linux Backend Integration |
| :--- | :--- | :--- | :--- |
| 1 | **Bharat Welcome** | Qt 6 / QML + C++ | First-run onboarding: theme picker, language setup, quick tour, autostart toggle |
| 2 | **Bharat Settings** | Qt 6 / QML + C++ | Wraps/integrates KWin/Plasma KCMs, `NetworkManager` (D-Bus), `kscreen`, `timedatectl`, users |
| 3 | **Bharat App Store** | Qt 6 / QML + C++ | `PackageKit` / `libapt-pkg` + AppStream metadata for installing/removing signed `.deb` & Flatpak apps |
| 4 | **Bharat Security Center** | Qt 6 / QML + Python/C++ | Live status & controls for `ufw`, `apparmor` (`aa-status`), LUKS status, `journald`/`auditd` security events |
| 5 | **Bharat Update Manager** | Qt 6 / QML + Python/C++ | `apt` / `PackageKit` updates, security advisory separation, reboot-required detection, `systemd` timer |
| 6 | **Bharat System Monitor** | Qt 6 / QML + C++ | `/proc`, `/sys`, `systemd` unit inspector, CPU/RAM/Disk/Network graphs, process termination |
| 7 | **Bharat Backup** | Qt 6 / QML + Python | Real snapshot/backup orchestration via `restic` / `rsync` + `systemd` user/system backup timers |
| 8 | **Bharat File Manager Integration** | KIO / Dolphin ServiceMenus + C++ | Dolphin service menus, Bharat branding defaults, encrypted folder / backup / hash-verify actions |
| 9 | **Bharat Language Center** | Qt 6 / QML + Python | Configures `locales`, `localectl`, `fcitx5` IME engines, keyboard layouts, and font verification for all 13 languages |
| 10 | **Bharat AI Assistant** | Qt 6 / QML + Python/C++ | Native desktop assistant with pluggable local/offline LLM backend (`llama.cpp`/Ollama API) or user-configured API key |
| 11 | **Bharat Search** | Qt 6 / QML + Web UI + Python (FastAPI) + PostgreSQL | Built-in India-focused search engine (desktop search widget, shortcut, browser default once operational, Settings provider switcher) |
