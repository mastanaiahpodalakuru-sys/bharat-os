#!/usr/bin/env bash
set -euo pipefail

# Verify every package listed in build/live-build/config/package-lists/*.list.chroot
# exists in the Debian 13 (trixie) APT repositories before running lb build.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
LIST_DIR="${REPO_ROOT}/build/live-build/config/package-lists"

FAIL=0
while IFS= read -r pkg; do
    pkg="$(echo "$pkg" | xargs)"
    [[ -z "$pkg" || "$pkg" == \#* ]] && continue
    cand="$(apt-cache policy "$pkg" 2>/dev/null | awk '/Candidate:/ {print $2; exit}')"
    if [[ -z "$cand" || "$cand" == "(none)" ]]; then
        echo "[MISSING] $pkg"
        FAIL=1
    else
        echo "[OK] $pkg -> $cand"
    fi
done < <(cat "${LIST_DIR}"/*.list.chroot)

if (( FAIL != 0 )); then
    echo "ERROR: One or more packages have no valid Candidate in APT."
    exit 1
fi
echo "All package-list entries verified in APT."
