#!/usr/bin/env bash
set -euo pipefail

# Ensure sbin directories are on PATH when invoked as a non-root user
export PATH="/usr/sbin:/sbin:${PATH}"

# BHARAT OS — Debian 13 Build VM Preflight Check
# Run this inside the Debian 13 build VM before running live-build.

echo "=== BHARAT OS Build Environment Preflight Check ==="

if [[ ! -f /etc/os-release ]]; then
    echo "ERROR: /etc/os-release not found. Run this inside a Linux build VM."
    exit 1
fi

# shellcheck disable=SC1091
source /etc/os-release
echo "OS: ${PRETTY_NAME:-unknown} (codename: ${VERSION_CODENAME:-unknown})"

if [[ "${VERSION_CODENAME:-}" != "trixie" ]]; then
    echo "WARNING: Expected Debian 13 (trixie), found '${VERSION_CODENAME:-unknown}'."
fi

AVAIL_KB=$(df --output=avail -k . | tail -n 1 | tr -d ' ')
AVAIL_GB=$(( AVAIL_KB / 1024 / 1024 ))
echo "Free disk space in working directory: ${AVAIL_GB} GB"
if (( AVAIL_GB < 12 )); then
    echo "WARNING: Less than 12 GB free. ISO builds need ~12-15 GB headroom."
fi

REQUIRED_CMDS=(lb debootstrap mksquashfs xorriso grub-mkrescue git)
MISSING=0
for cmd in "${REQUIRED_CMDS[@]}"; do
    if command -v "$cmd" >/dev/null 2>&1; then
        echo "[OK] $cmd -> $(command -v "$cmd")"
    else
        echo "[MISSING] $cmd"
        MISSING=1
    fi
done

if (( MISSING != 0 )); then
    echo "One or more required build tools are missing. Install verified Debian build tools first."
    exit 1
fi

echo "Preflight check passed."
