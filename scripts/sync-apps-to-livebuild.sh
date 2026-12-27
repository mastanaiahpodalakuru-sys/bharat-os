#!/usr/bin/env bash
set -euo pipefail

# Stage BHARAT OS core applications, desktop launchers, /usr/bin wrappers,
# and Dolphin ServiceMenus into build/live-build/config/includes.chroot/.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
APPS_SRC="${REPO_ROOT}/applications"
CHROOT_INC="${REPO_ROOT}/build/live-build/config/includes.chroot"

echo "[sync-apps] Staging BHARAT OS applications into live-build chroot overlay..."

LIB_DST="${CHROOT_INC}/usr/lib/bharatos"
BIN_DST="${CHROOT_INC}/usr/bin"
DESKTOP_DST="${CHROOT_INC}/usr/share/applications"
AUTOSTART_DST="${CHROOT_INC}/etc/xdg/autostart"
KIO_DST="${CHROOT_INC}/usr/share/kio/servicemenus"

rm -rf "${LIB_DST}"
mkdir -p "${LIB_DST}" "${BIN_DST}" "${DESKTOP_DST}" "${AUTOSTART_DST}" "${KIO_DST}"

# Shared library
cp -r "${APPS_SRC}/bharat_common" "${LIB_DST}/"

# QML / PyQt6 desktop applications
for app in bharat-welcome bharat-settings bharat-appstore bharat-security bharat-updates bharat-monitor bharat-backup bharat-languages bharat-ai bharat-hardware bharat-pc bharat-voice; do
    cp -r "${APPS_SRC}/${app}" "${LIB_DST}/"
    cat <<EOF > "${BIN_DST}/${app}"
#!/usr/bin/env bash
export PYTHONPATH="/usr/lib/bharatos\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 "/usr/lib/bharatos/${app}/main.py" "\$@"
EOF
    chmod 755 "${BIN_DST}/${app}"
done

# Bharat Search (FastAPI backend + web UI + Qt6 desktop client)
cp -r "${APPS_SRC}/bharat-search" "${LIB_DST}/"
cat <<'EOF' > "${BIN_DST}/bharat-search"
#!/usr/bin/env bash
export PYTHONPATH="/usr/lib/bharatos:/usr/lib/bharatos/bharat-search${PYTHONPATH:+:$PYTHONPATH}"
exec python3 "/usr/lib/bharatos/bharat-search/desktop_app/main.py" "$@"
EOF
chmod 755 "${BIN_DST}/bharat-search"

# Bharat File Manager Integration helper & Dolphin ServiceMenu
cp -r "${APPS_SRC}/bharat-files" "${LIB_DST}/"
cat <<'EOF' > "${BIN_DST}/bharat-file-action"
#!/usr/bin/env bash
export PYTHONPATH="/usr/lib/bharatos${PYTHONPATH:+:$PYTHONPATH}"
exec python3 "/usr/lib/bharatos/bharat-files/bharat_file_action.py" "$@"
EOF
chmod 755 "${BIN_DST}/bharat-file-action"
cp -f "${APPS_SRC}/bharat-files/servicemenus/bharat-file-actions.desktop" "${KIO_DST}/"

# XDG .desktop entries, Welcome autostart & "Hey Bharat" wake-word background daemon
cat <<'EOF' > "${BIN_DST}/bharat-voice-wake"
#!/usr/bin/env bash
export PYTHONPATH="/usr/lib/bharatos:/usr/lib/bharatos/bharat-voice${PYTHONPATH:+:$PYTHONPATH}"
exec python3 "/usr/lib/bharatos/bharat-voice/wake_daemon.py" "$@"
EOF
chmod 755 "${BIN_DST}/bharat-voice-wake"
cp -f "${APPS_SRC}/desktop-entries/"*.desktop "${DESKTOP_DST}/"
cp -f "${APPS_SRC}/desktop-entries/bharat-welcome.desktop" "${AUTOSTART_DST}/"
cp -f "${APPS_SRC}/desktop-entries/bharat-voice-wake.desktop" "${AUTOSTART_DST}/"

echo "[sync-apps] Done staging BHARAT OS applications."
