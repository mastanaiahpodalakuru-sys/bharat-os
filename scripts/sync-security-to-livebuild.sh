#!/usr/bin/env bash
set -euo pipefail

# Stage BHARAT OS Phase 8 security configurations into live-build includes.chroot.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SEC_SRC="${REPO_ROOT}/security"
CHROOT_INC="${REPO_ROOT}/build/live-build/config/includes.chroot"

echo "[sync-security] Staging BHARAT OS security baselines into live-build chroot overlay..."

mkdir -p \
    "${CHROOT_INC}/etc/sysctl.d" \
    "${CHROOT_INC}/etc/audit/rules.d" \
    "${CHROOT_INC}/etc/systemd/journald.conf.d" \
    "${CHROOT_INC}/etc/apparmor.d" \
    "${CHROOT_INC}/etc/apt/apt.conf.d"

cp -f "${SEC_SRC}/sysctl/99-bharatos-hardening.conf" "${CHROOT_INC}/etc/sysctl.d/"
cp -f "${SEC_SRC}/audit/30-bharatos-security.rules" "${CHROOT_INC}/etc/audit/rules.d/"
cp -f "${SEC_SRC}/journald/99-bharatos-persistent.conf" "${CHROOT_INC}/etc/systemd/journald.conf.d/"
tr -d '\r' < "${SEC_SRC}/apparmor/usr.bin.bharat-search-api" > "${CHROOT_INC}/etc/apparmor.d/usr.bin.bharat-search-api"
cp -f "${SEC_SRC}/unattended-upgrades/51bharatos-unattended-upgrades" "${CHROOT_INC}/etc/apt/apt.conf.d/"
cp -f "${SEC_SRC}/unattended-upgrades/20auto-upgrades" "${CHROOT_INC}/etc/apt/apt.conf.d/"

echo "[sync-security] Done staging security configurations."
