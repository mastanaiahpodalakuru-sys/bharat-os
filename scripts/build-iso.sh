#!/usr/bin/env bash
set -euo pipefail

# BHARAT OS — Incremental ISO Build Helper
# Usage: ./scripts/build-iso.sh [--purge-cache]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
LB_DIR="${REPO_ROOT}/build/live-build"

"${SCRIPT_DIR}/check-env.sh"
"${SCRIPT_DIR}/verify-packages.sh"
"${SCRIPT_DIR}/sync-branding-to-livebuild.sh"
"${SCRIPT_DIR}/sync-apps-to-livebuild.sh"
"${SCRIPT_DIR}/sync-security-to-livebuild.sh"

if [[ $EUID -ne 0 ]]; then
    echo "Note: live-build requires root privileges inside the build VM (using sudo)."
    SUDO="sudo"
else
    SUDO=""
fi

cd "${LB_DIR}"

# Ensure executable bits on live-build scripts & hooks (useful when synced from Windows)
chmod +x auto/config auto/build auto/clean
${SUDO} chmod +x config/hooks/live/*.hook.chroot 2>/dev/null || true

# Remove broken config/binary if a prior config fails when sourced with set -e
if [[ -f config/binary ]] && ! sh -ec '. ./config/binary' >/dev/null 2>&1; then
    ${SUDO} rm -f config/binary
fi

if [[ "${1:-}" == "--purge-cache" ]]; then
    echo "Cleaning all build stages including package cache..."
    ${SUDO} lb clean --purge
else
    echo "Performing incremental clean (preserving downloaded package cache)..."
    ${SUDO} lb clean
fi

echo "Configuring live-build for Debian 13 (trixie)..."
# Auto-use local apt-cacher-ng if listening on 127.0.0.1:3142 to cache .debs incrementally
if command -v ss >/dev/null 2>&1 && ss -ltn | grep -q ":3142 "; then
    export BHARAT_APT_MIRROR="${BHARAT_APT_MIRROR:-http://127.0.0.1:3142/deb.debian.org/debian}"
    export BHARAT_SECURITY_MIRROR="${BHARAT_SECURITY_MIRROR:-http://127.0.0.1:3142/security.debian.org/debian-security}"
    echo "Using local apt-cacher-ng mirror cache: ${BHARAT_APT_MIRROR}"
fi
if [[ -n "${SUDO}" ]]; then
    ${SUDO} --preserve-env=BHARAT_APT_MIRROR,BHARAT_SECURITY_MIRROR lb config
else
    lb config
fi

echo "Starting ISO build..."
${SUDO} lb build

ISO_FILE="$(find "${LB_DIR}" -maxdepth 1 -name '*.iso' -print -quit || true)"
PKG_MANIFEST="$(find "${LB_DIR}" -maxdepth 1 -name '*.packages' -print -quit || true)"
if [[ -n "${ISO_FILE}" && -f "${ISO_FILE}" ]]; then
    sha256sum "${ISO_FILE}" > "${ISO_FILE}.sha256"
    if [[ -n "${PKG_MANIFEST}" && -f "${PKG_MANIFEST}" ]]; then
        python3 "${SCRIPT_DIR}/generate-sbom.py" \
            --manifest "${PKG_MANIFEST}" \
            --iso "${ISO_FILE}" \
            --output "${REPO_ROOT}/releases/bharat-os-1.0-dev-amd64.sbom.json"
    fi
    echo "=== Build Complete ==="
    echo "ISO: ${ISO_FILE}"
    echo "SHA-256: $(cat "${ISO_FILE}.sha256")"
else
    echo "ERROR: No .iso file produced. Inspect ${LB_DIR}/build.log."
    exit 1
fi
