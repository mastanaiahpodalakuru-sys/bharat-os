#!/usr/bin/env bash
set -euo pipefail

# BHARAT OS 1.0 — Interactive Production GPG Signing Key Rotation Helper
# Generates a NEW passphrase-protected Ed25519 signing key OUTSIDE the Git repository,
# preserves the historical RC key, exports the new public key, re-signs the release
# SHA256 and SBOM manifests, and verifies signatures against a clean keyring.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROD_GNUPGHOME="${1:-${HOME}/.bharat-os-prod-gnupg}"
ISO_TAG="${2:-bharat-os-1.0-sprint6-rc1-amd64}"

SHA_FILE="${REPO_ROOT}/releases/${ISO_TAG}.sha256"
SBOM_FILE="${REPO_ROOT}/releases/${ISO_TAG}.sbom.json"
NEW_PUB="${REPO_ROOT}/releases/bharat-os-prod-public.asc"

[[ -f "${SHA_FILE}" ]] || { echo "ERROR: Missing ${SHA_FILE}" >&2; exit 1; }
[[ -f "${SBOM_FILE}" ]] || { echo "ERROR: Missing ${SBOM_FILE}" >&2; exit 1; }

if [[ "${PROD_GNUPGHOME}" == "${REPO_ROOT}"* ]]; then
    echo "ERROR: Private GNUPGHOME must be strictly OUTSIDE the Git repository!" >&2
    exit 1
fi

mkdir -p -m 700 "${PROD_GNUPGHOME}"
echo "[rotate-key] Using offline keyring: ${PROD_GNUPGHOME}"
echo "[rotate-key] Follow GPG prompts to choose a STRONG passphrase (do NOT use --no-protection)."
echo "[rotate-key] Recommended: Ed25519 / ECC sign-only, Real name 'BHARAT OS Production Release Signing', 2y expiry."
gpg --homedir "${PROD_GNUPGHOME}" --quick-generate-key \
    "BHARAT OS Production Release Signing (Ganadhipa M.S Softwares Technologies Pvt Ltd) <release@bharatos.local>" \
    ed25519 sign 2y

FPR="$(gpg --homedir "${PROD_GNUPGHOME}" --list-keys --with-colons | awk -F: '/^fpr:/ {print $10; exit}')"
echo "[rotate-key] New production fingerprint: ${FPR}"

gpg --homedir "${PROD_GNUPGHOME}" --armor --export "${FPR}" > "${NEW_PUB}"
gpg --homedir "${PROD_GNUPGHOME}" --armor --detach-sign --output "${SHA_FILE}.prod.asc" "${SHA_FILE}"
gpg --homedir "${PROD_GNUPGHOME}" --armor --detach-sign --output "${SBOM_FILE}.prod.asc" "${SBOM_FILE}"

VERIFY_DIR="$(mktemp -d)"
trap 'rm -rf "${VERIFY_DIR}"' EXIT
gpg --homedir "${VERIFY_DIR}" --batch --import "${NEW_PUB}" >/dev/null 2>&1
gpg --homedir "${VERIFY_DIR}" --verify "${SHA_FILE}.prod.asc" "${SHA_FILE}"
gpg --homedir "${VERIFY_DIR}" --verify "${SBOM_FILE}.prod.asc" "${SBOM_FILE}"

echo "[rotate-key] SUCCESS! Store ${PROD_GNUPGHOME} and its openpgp-revocs.d/*.rev certificate offline."
echo "[rotate-key] Historical RC key remains preserved separately for auditability."
