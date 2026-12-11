# ENG OSAMA - Educational Civil Engineering Telegram Bot

**ENG OSAMA v0.7** is a free, non-commercial educational Telegram bot for civil engineering students in Iraq. The project supports **Arabic and English**, and its source code is being prepared for an open-source sponsorship application.

**Telegram:** [@ENG_OSAMA_IQ_BOT](https://t.me/ENG_OSAMA_IQ_BOT)

## Features implemented in v0.7

- Bilingual student menus and persisted language preferences.
- Civil engineering library organized by university, year, semester, subject and content type (lecture notes, books, summaries, exams, homework, answers, videos).
- Admin-only publishing, editing and removal; student contributions with approval and moderation.
- Arabic/English catalog search, normalization and filters.
- An engineering glossary with 182 entries; optional offline Arabic-English translation using Argos Translate.
- File tools: DOCX to PDF, images to PDF, merge/split/optimize PDF, and OCR for Arabic/English images. LibreOffice and Tesseract are required for their respective features.
- SQLite storage for catalog, moderation and user language preferences.

**Not yet implemented:** the planned specialized AI engineering assistants. Do not describe them as available features when applying for sponsorship.

**Safety:** document conversion is restricted to the administrator or explicitly approved trusted Telegram user IDs by default. It is NOT hardened to serve arbitrary untrusted uploads in a public cloud environment. Run such features inside a separately hardened container/service before public release.

## Technology

Python 3.12, aiogram 3.34.0, SQLite, Pillow, pypdf, Argos Translate (optional), LibreOffice (optional), Tesseract OCR (optional).

- `bot.py`: Telegram entry point; uses long polling, not a webhook.
- `catalog.py`, `moderation.py`, `admin.py`, `panel.py`, `search_ui.py`: educational library and moderation.
- `translation_engine.py`, `translation_worker.py`, `glossary.py`: translation and terminology.
- `conversion_engine.py`, `conversion_worker.py`, `conversion_ui.py`: isolated Python conversion worker with limits, but NOT a complete security sandbox.
- `data/bot.db` (generated at runtime): private SQLite state, never commit it.

## Setup

**Windows:** See [the existing detailed Arabic guide](README_AR.md). Use `Setup.bat`, `Admin_Setup.bat`, `Translation_Setup.bat`, `Conversion_Setup.bat`, then `Start.bat`, as needed.

**Linux VPS / 24-hour operation:** See [docs/UBUNTU_VPS.md](docs/UBUNTU_VPS.md). The `scripts/setup_ubuntu.sh` installer targets Ubuntu 24.04 LTS with sudo and Python 3.12. A sample systemd unit is in `deploy/`.

The bot needs `BOT_TOKEN` (private BotFather token) and `ADMIN_ID` (your numeric Telegram user ID), provided through environment variables on Linux or protected local files on Windows. Never push real values, databases, model downloads, or logs to GitHub.

### Tests

```bash
python -m unittest discover -p 'test_*.py' -v
```

Tests require dependencies from `requirements.txt` and `requirements_conversion.txt`. External LibreOffice/Tesseract tests automatically skip if the corresponding programs or languages are not installed. Translation model integration must be verified after local model installation. GitHub Actions tests are defined in `.github/workflows/tests.yml`.

## GitHub, sponsorship and license

This package does **not** contain a final `LICENSE` file because the author has not selected an open-source license yet. A draft MIT license is in [docs/LICENSE_MIT_DRAFT.txt](docs/LICENSE_MIT_DRAFT.txt) for review. **Before making the repository public and applying for open-source-only sponsorship, the author should choose an OSI-approved license and add it as `LICENSE`.** A public repository with no license is not automatically open source.

- [GitHub upload instructions](docs/GITHUB_UPLOAD.md)
- [Ubuntu VPS deployment](docs/UBUNTU_VPS.md)
- [Security precautions](docs/SECURITY.md)
- [Sponsorship application summary](docs/SPONSORSHIP.md)

## Language / Arabic

Detailed explanations for students and the history of stages 4-7 are retained in [README_AR.md](README_AR.md). This software is intended for educational use; users remain responsible for verifying engineering calculations and material copyrights.
