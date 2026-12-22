#!/usr/bin/env bash
set -euo pipefail

# BHARAT OS 1.0 — Physical Hardware & Secure Boot Validation Collector
# Run on real Intel, AMD, or NVIDIA hardware booted into BHARAT OS 1.0 RC1.
# Collects a sanitized evidence bundle (NEVER reads Wi-Fi passwords or secrets).

HOST="$(hostname -s 2>/dev/null || echo unknown)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_DIR="${HOME}/bharat-hw-validation-${HOST}-${STAMP}"
mkdir -p "${OUT_DIR}"

echo "[bharat-qa] Collecting sanitized validation evidence into ${OUT_DIR}..."

{
    echo "=== OS & KERNEL ==="
    cat /etc/os-release 2>/dev/null || true
    uname -a
    echo "=== SECURE BOOT STATE ==="
    mokutil --sb-state 2>&1 || echo "mokutil unavailable"
    mokutil --list-enrolled 2>&1 | grep -E "Issuer:|Subject:|Not After" | head -n 40 || true
    efibootmgr -v 2>&1 || echo "efibootmgr unavailable"
    echo "=== SECURITY SERVICES ==="
    systemctl is-active apparmor auditd unattended-upgrades ufw sddm NetworkManager 2>&1 || true
    sudo -n aa-status 2>&1 | head -n 12 || echo "aa-status requires sudo"
    sudo -n ufw status verbose 2>&1 || echo "ufw status requires sudo"
    echo "=== APT MIRROR SANITY ==="
    grep -rnE "127\.0\.0\.1:3142|localhost:3142" /etc/apt/ 2>/dev/null || echo "NO_3142_OK"
    echo "=== BHARAT APPS (11) ==="
    for a in bharat-welcome bharat-settings bharat-appstore bharat-security bharat-updates bharat-monitor bharat-backup bharat-languages bharat-ai bharat-search bharat-hardware; do
        command -v "${a}" >/dev/null 2>&1 && echo "OK:${a}" || echo "MISS:${a}"
    done
    echo "=== INDIAN LOCALES (13) ==="
    locale -a 2>/dev/null | tr -d '-' | grep -ic '_in.utf8' || true
} > "${OUT_DIR}/summary.txt"

if [[ -d /usr/lib/bharatos/bharat-hardware ]]; then
    PYTHONPATH=/usr/lib/bharatos:/usr/lib/bharatos/bharat-hardware python3 - <<PYEOF
from pathlib import Path
import main as hw_main
import report

snap = hw_main.collect_full_snapshot()
report.export_json_report(snap, Path("${OUT_DIR}/hardware-report.json"))
report.export_pdf_report(snap, Path("${OUT_DIR}/hardware-report.pdf"))
print("Report exported (credentials_included=" + str(snap["summary"]["credentials_included"]) + ")")
PYEOF
fi

TAR_PATH="${OUT_DIR}.tar.gz"
tar -czf "${TAR_PATH}" -C "${HOME}" "$(basename "${OUT_DIR}")"
echo "[bharat-qa] Evidence bundle ready: ${TAR_PATH}"
echo "[bharat-qa] Review summary.txt and hardware-report.json before attaching to GA sign-off."
