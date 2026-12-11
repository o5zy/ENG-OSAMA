#!/usr/bin/env bash
# ENG OSAMA cloud VPS setup for Ubuntu 24.04 LTS. Run as a normal sudo-enabled user.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "${EUID}" -eq 0 ]]; then
  echo "Please run as a regular user with sudo privileges, not as root." >&2
  exit 1
fi
if [[ "${1:-}" != "" && "${1:-}" != "--with-translation" ]]; then
  echo "Usage: bash scripts/setup_ubuntu.sh [--with-translation]" >&2
  exit 2
fi
command -v sudo >/dev/null || { echo "sudo is required" >&2; exit 1; }
command -v apt-get >/dev/null || { echo "This script only supports Ubuntu/Debian with apt-get" >&2; exit 1; }

sudo apt-get update
sudo apt-get install -y python3.12 python3.12-venv python3-pip \
  libreoffice-writer tesseract-ocr tesseract-ocr-ara tesseract-ocr-eng \
  fonts-noto-core

python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
python3.12 -m venv .conversion-venv
.conversion-venv/bin/python -m pip install --upgrade pip
.conversion-venv/bin/python -m pip install -r requirements_conversion.txt
printf '{"op":"status"}\n' | .conversion-venv/bin/python conversion_worker.py

if [[ "${1:-}" == "--with-translation" ]]; then
  python3.12 -m venv .translation-venv
  .translation-venv/bin/python -m pip install --upgrade pip
  .translation-venv/bin/python -m pip install -r requirements_translation.txt
  .translation-venv/bin/python setup_translation.py
fi

mkdir -p data
chmod 700 data
printf '\nSetup finished. Configure BOT_TOKEN and ADMIN_ID in a protected systemd EnvironmentFile before starting the bot.\n'
