# Infrastructure sponsorship overview

Project: **ENG OSAMA** | Bot: https://t.me/ENG_OSAMA_IQ_BOT

ENG OSAMA is a free educational Telegram bot being developed to help civil engineering students across Iraq discover and share academic material in Arabic and English. Features already implemented include catalog management, student submission/moderation, bilingual metadata search, an engineering glossary, optional offline translation, and file conversion utilities. Specialized engineering AI assistants are a planned future addition, not an existing feature.

## Requested VPS profile

- Ubuntu 24.04 LTS; x86_64 preferred for binary package support.
- 2 virtual CPU, at least 4 GB RAM, 30-50 GB SSD.
- SSH access, sudo for installing Python, LibreOffice, Tesseract and Argos dependencies.
- Outbound connectivity to Telegram API, package repositories and optional third-party APIs.
- Persistent disk for SQLite and language models, and continuous 24/7 bot process support.
- Renewable, fully sponsored service **without a payment card** and without automatic paid upgrades.

The bot currently uses Telegram **long polling** and thus does not require a public inbound HTTPS webhook. If a sponsor provides fewer resources, performance and availability of optional translation/OCR features must be tested before deployment.

## Source code and licensing

The source code has been released under the OSI-approved **MIT License**, recorded in the root [`LICENSE`](../LICENSE) file (copyright 2026 Osama / ENG OSAMA). Repository: https://github.com/o5zy/ENG-OSAMA . The owner has approved public release; GitHub repository visibility must be verified as Public before an open-source sponsorship application is submitted. The MIT license covers the project's code and original documentation, not third-party educational materials.

## Data protection

Only source code and public documentation belong in the repository. Private credentials, student data, SQLite databases and user-generated documents are deliberately excluded. File conversion is admin/trusted-user-only pending stronger cloud isolation.
