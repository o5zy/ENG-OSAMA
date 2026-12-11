# Security and privacy notes

- **Never commit:** `.bot-token`, `.admin-id`, a real `.env`, `data/`, `conversion-users.txt`, translation models, virtual environments, logs, backups, real student submissions, personal information, or SSH keys. `.gitignore` is defense-in-depth, not a substitute for reviewing commits.
- If a live BotFather token was exposed anywhere, revoke and rotate it with BotFather immediately; simply deleting a GitHub file is insufficient because Git history retains it.
- The bot rejects publishing without administrator permission and keeps pending student contributions private. A real public launch still needs abuse controls and administration.
- File conversion: allow only the owner and trusted test users as the current code does. DOCX and PDF parsers may have vulnerabilities. The worker has size/timeout limits and uses a separate Python environment, but **it is not a process sandbox**. Production-grade public conversion requires stronger isolation, CPU/memory limits, limited network access, malware handling and patching.
- Lock down the VPS SSH access, run the bot as a non-root user, limit access to the bot's working directory and protect the systemd credentials file with `chmod 600`.
- `data/bot.db` contains user IDs, contribution data and Telegram file IDs. Protect it and back it up privately. Do not upload it to GitHub or publish it as an artifact.
- Third-party documents, lecture notes, videos and images may carry their own copyright and privacy restrictions. Open sourcing the bot software does not grant redistribution rights over third-party content.
- Do not promise the AI assistants until implemented. Do not promise free VPS service after a sponsor's trial, approval or renewal ends.
