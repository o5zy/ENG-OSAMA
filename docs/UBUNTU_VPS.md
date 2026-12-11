# ENG OSAMA v0.7 on an Ubuntu VPS (cloud-only, no local PC required)

This guide is for an approved Linux VPS such as Ubuntu 24.04 LTS with at least 2 vCPU, 4 GB RAM, 30+ GB storage, root/sudo access and unrestricted outbound HTTPS to Telegram and model repositories. These are recommended resources, not a hosting-provider guarantee. GitHub alone is not the VPS.

## 1. Clone the code onto the VPS

SSH to the VPS as a regular sudo-enabled user, then clone your repository:

```bash
git clone https://github.com/YOUR_USERNAME/ENG-OSAMA.git ENG_OSAMA
cd ENG_OSAMA
```

For a private GitHub repo, use the provider-approved authentication method; do not embed a personal access token in shell commands or a repository URL.

## 2. Install packages and tools

Run the included script **on the VPS**, not on your personal Windows PC:

```bash
bash scripts/setup_ubuntu.sh
```

The script installs Python 3.12, creates two Python virtual environments, and installs LibreOffice, Tesseract and Arabic/English OCR data. These programs consume considerable disk space. To install the optional offline Arabic-English Argos models too:

```bash
bash scripts/setup_ubuntu.sh --with-translation
```

This downloads additional language models and may use significant CPU, RAM and disk space. Argos Translate and its binary dependencies may differ by CPU architecture. Test the actual VPS before promising the full translation feature.

## 3. Place BOT_TOKEN and ADMIN_ID in a secret file outside Git

Identify your Linux login name using `whoami`. Keep your credentials outside the repo. Example:

```bash
mkdir -p "$HOME/.config"
chmod 700 "$HOME/.config"
nano "$HOME/.config/eng-osama.env"
chmod 600 "$HOME/.config/eng-osama.env"
```

In that private file, enter two lines with your REAL values (do not send them to anyone):

```
BOT_TOKEN=PASTE_REAL_TOKEN_HERE
ADMIN_ID=PASTE_REAL_NUMERIC_ID_HERE
```

Find your numeric Telegram ID by sending `/id` to the bot while it is running. If you already know it, reuse it. A sample with placeholders only is provided in `.env.example`.

## 4. Make it run continuously with systemd

Open `deploy/eng-osama.service.example`. Replace ALL occurrences of `REPLACE_LINUX_USER` with the output of `whoami` and verify paths. Copy it to `/etc/systemd/system/eng-osama.service` using sudo. Then:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now eng-osama.service
sudo systemctl status eng-osama.service
sudo journalctl -u eng-osama.service -n 50 --no-pager
```

The service automatically restarts after typical process crashes and on boot. A VPS outage, suspension, trial limit or blocked Telegram connection is still possible. Only ONE running instance of this bot token should be polling at any given time. Stop the old Windows bot before starting the VPS one.

## 5. Important production restrictions

- The SQLite database is at `data/bot.db`. It will start empty if you do not migrate your old private data. Backup and transfer the old database over an encrypted channel, not through GitHub.
- Telegram file IDs are stored in SQLite for the library; existing Telegram materials will not appear in a fresh database.
- The `/convert` tools are deliberately restricted to the admin/trusted IDs. The conversion subprocess is NOT a container-level security sandbox. Do not enable conversions for all students until the workers are properly isolated, resource-limited and monitored.
- LibreOffice, Tesseract, Argos, PIL and pypdf require a real installation and integration tests on the target VPS; a ZIP upload cannot verify that.
- This code is a **long-polling bot**. No reverse proxy or public web address is required for receiving messages. Verify that the host can access `https://api.telegram.org`.
- No guarantee of a free 24/7 VPS is provided by this repository. Check provider rules, payment-card requirements, suspensions and renewal procedures.
