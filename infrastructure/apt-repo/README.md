# BHARAT OS Signed APT Repository (`repo.gmssofts.com`)

This directory defines the APT repository structure for distributing signed `bharat-*` `.deb` packages (`bharat-welcome`, `bharat-settings`, `bharat-search`, etc.) over HTTPS at **`https://repo.gmssofts.com/debian`**.

## Files
- `conf/distributions.template` — `reprepro` distribution template for Debian 13 (`trixie`).
- `bharatos.list` — Client APT source list pointing to `https://repo.gmssofts.com/debian`.
- `.htaccess` — cPanel Apache rules (forces HTTPS, sets MIME types, blocks `conf/`/`db/`).

## Strict Key Security Rules
1. **NEVER** place private GPG signing keys (`.gpg`, `.asc`, `.key`, `.sec`) inside this repository or any Git working tree.
2. Keep the repository signing key inside an isolated offline keyring or hardware token (e.g., `/root/.gnupg-bharatos-offline` or YubiKey).
3. Export **only** the public key (`bharatos-archive-keyring.gpg`) to `repo.gmssofts.com` and onto BHARAT OS ISOs under `/usr/share/keyrings/`.

## 1. Build & Sign Locally (On Isolated Signing Host)
```bash
export BHARAT_GPG_KEY_ID="B453575A7A6D8DA89946B0661487962F5AE5BAB1"
./scripts/sign-apt-repo.sh /srv/bharat-apt-repo ./packages/built/*.deb
```

## 2. Upload to cPanel (`repo.gmssofts.com`)
1. In **cPanel → Domains**, create the subdomain **`repo.gmssofts.com`** (e.g. document root `public_html/repo/` or `repo.gmssofts.com/`).
2. Enable **AutoSSL** in cPanel so `https://repo.gmssofts.com` serves valid HTTPS.
3. Upload **only** these public folders/files to the `repo.gmssofts.com` document root:
   - `.htaccess` (from this directory)
   - `bharatos-archive-keyring.gpg` (exported **public** key only — `gpg --export "$BHARAT_GPG_KEY_ID" > bharatos-archive-keyring.gpg`)
   - `debian/dists/` (from `/srv/bharat-apt-repo/dists/`)
   - `debian/pool/` (from `/srv/bharat-apt-repo/pool/`)
4. **Never upload** `conf/`, `db/`, or any private GPG keys to cPanel.

## 3. Client Setup (On BHARAT OS)
```bash
curl -fsSL https://repo.gmssofts.com/bharatos-archive-keyring.gpg | \
  sudo tee /usr/share/keyrings/bharatos-archive-keyring.gpg > /dev/null
sudo cp infrastructure/apt-repo/bharatos.list /etc/apt/sources.list.d/bharatos.list
sudo apt update
```
