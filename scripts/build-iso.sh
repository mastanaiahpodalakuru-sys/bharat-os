#!/usr/bin/env bash
set -euo pipefail

# BHARAT OS — Incremental ISO Build Helper
# Usage: ./scripts/build-iso.sh [--purge-cache]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
LB_DIR="${REPO_ROOT}/build/live-build"

"${SCRIPT_DIR}/check-env.sh"
"${SCRIPT_DIR}/sync-branding-to-livebuild.sh"
"${SCRIPT_DIR}/sync-apps-to-livebuild.sh"

if [[ $EUID -ne 0 ]]; then
    echo "Note: live-build requires root privileges inside the build VM (using sudo)."
    SUDO="sudo"
else
    SUDO=""
fi

cd "${LB_DIR}"

# Ensure executable bits on live-build scripts & hooks (useful when synced from Windows)
chmod +x auto/config auto/build auto/clean
chmod +x config/hooks/live/*.hook.chroot 2>/dev/null || true

if [[ "${1:-}" == "--purge-cache" ]]; then
    echo "Cleaning all build stages including package cache..."
    ${SUDO} lb clean --purge
else
    echo "Performing incremental clean (preserving downloaded package cache)..."
    ${SUDO} lb clean
fi

echo "Configuring live-build for Debian 13 (trixie)..."
${SUDO} lb config

echo "Starting ISO build..."
${SUDO} lb build

ISO_FILE="$(find "${LB_DIR}" -maxdepth 1 -name '*.iso' -print -quit || true)"
if [[ -n "${ISO_FILE}" && -f "${ISO_FILE}" ]]; then
    sha256sum "${ISO_FILE}" > "${ISO_FILE}.sha256"
    echo "=== Build Complete ==="
    echo "ISO: ${ISO_FILE}"
    echo "SHA-256: $(cat "${ISO_FILE}.sha256")"
else
    echo "ERROR: No .iso file produced. Inspect ${LB_DIR}/build.log."
    exit 1
fi
