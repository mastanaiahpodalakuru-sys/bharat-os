#!/usr/bin/env bash
set -euo pipefail

# BHARAT OS — Signed APT Repository Publisher (Offline Key Only)
# Usage: BHARAT_GPG_KEY_ID=<KEY_FPR> ./scripts/sign-apt-repo.sh <repo_dir> [deb_files...]

if [[ $# -lt 1 ]]; then
    echo "Usage: BHARAT_GPG_KEY_ID=<KEY_FPR> $0 <repo_dir> [deb_files...]"
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
TEMPLATE="${REPO_ROOT}/infrastructure/apt-repo/conf/distributions.template"
TARGET_DIR="$1"
shift

if [[ -z "${BHARAT_GPG_KEY_ID:-}" ]]; then
    echo "ERROR: Set BHARAT_GPG_KEY_ID to your external GPG key fingerprint."
    echo "Never store private signing keys inside the Git repository."
    exit 1
fi

# Guard: verify no secret keys exist inside the Git working tree
if find "${REPO_ROOT}" -maxdepth 4 \( -name '*.key' -o -name '*.sec' -o -name 'secring*' \) -print -quit | grep -q .; then
    echo "SECURITY VIOLATION: Private key material detected inside repository tree!"
    exit 1
fi

if ! command -v reprepro >/dev/null 2>&1; then
    echo "ERROR: reprepro is required (sudo apt install reprepro)."
    exit 1
fi

mkdir -p "${TARGET_DIR}/conf"
sed "s/__BHARAT_GPG_KEY_ID__/${BHARAT_GPG_KEY_ID}/g" "${TEMPLATE}" > "${TARGET_DIR}/conf/distributions"

if [[ $# -gt 0 ]]; then
    for deb in "$@"; do
        echo "[apt-sign] Adding and signing ${deb}..."
        reprepro -b "${TARGET_DIR}" includedeb trixie "${deb}"
    done
else
    echo "[apt-sign] Exporting signed APT metadata..."
    reprepro -b "${TARGET_DIR}" export trixie
fi

echo "[apt-sign] Signed APT repository updated at ${TARGET_DIR}."
