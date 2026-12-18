# BHARAT OS Signed APT Repository (`reprepro`)

This directory defines the APT repository structure for distributing signed `bharat-*` `.deb` packages (`bharat-welcome`, `bharat-settings`, `bharat-search`, etc.) over HTTPS.

## Strict Key Security Rules
1. **NEVER** place private GPG signing keys (`.gpg`, `.asc`, `.key`, `.sec`) inside this repository or any Git working tree.
2. Keep the repository signing key inside an isolated offline keyring or hardware token (e.g., `/root/.gnupg-bharatos-offline` or YubiKey).
3. Export **only** the public key (`bharatos-archive-keyring.gpg`) onto BHARAT OS ISOs under `/usr/share/keyrings/` once a release signing key is provisioned.

## Usage (On Isolated Signing Host)
```bash
export BHARAT_GPG_KEY_ID="YOUR_PUBLIC_KEY_FINGERPRINT"
./scripts/sign-apt-repo.sh /srv/bharat-apt-repo ./packages/built/*.deb
```
