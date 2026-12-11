# Change log

## v0.7 - GitHub-ready source package (2026-12-11)

- Preserve the original v0.7 bot's seven development stages and tests.
- Add English project overview, GitHub instructions, Ubuntu 24.04 VPS installation helper, systemd service example, sponsorship summary and security notes.
- Expand .gitignore to exclude secrets, personal data, SQLite databases, caches, virtual environments and downloaded Argos models.
- Add placeholder-only .env.example; support for BOT_TOKEN and ADMIN_ID was already present in existing code.
- Add GitHub Actions Python tests.
- Add backwards-compatible pypdf duplicate-object compression keyword fallback for installations older than pypdf 6.21, while retaining the existing behavior with the pinned v6 dependency.
- Clarify user-visible missing token and Linux conversion setup messages.
- Include a proposed MIT license for review, NOT an activated LICENSE file.

This is not a VPS deployment and not a new version with live AI assistant functionality.
