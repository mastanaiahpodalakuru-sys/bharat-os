# BHARAT OS Website (`gmssofts.com`) — cPanel Deployment Guide

These static files are ready to upload directly to your cPanel **`public_html/`** folder for **`gmssofts.com`**.

## Files to Upload to `public_html/`
1. `index.html`
2. `styles.css`
3. `.htaccess` *(make sure "Show Hidden Files (dotfiles)" is enabled in cPanel File Manager)*
4. `keys/bharat-os-release-public.asc` — copy from [releases/bharat-os-release-public.asc](../../releases/bharat-os-release-public.asc)

## Before You Publish
1. Upload `bharat-os-1.0-sprint6-rc1-amd64.iso` (and its `.sha256` / `.asc` files) to a **GitHub Release** on your repository.
2. Open `index.html` and replace this placeholder link with your real GitHub Releases download URL:
   ```html
   href="https://github.com/mastanaiahpodalakuru-sys/bharat-os/releases/latest/download/bharat-os-1.0-sprint6-rc1-amd64.iso"
   ```
3. In cPanel, enable **AutoSSL** (free Let's Encrypt / cPanel SSL) for **`gmssofts.com`**.
4. Visit **`https://gmssofts.com`** to verify the page loads over HTTPS.
