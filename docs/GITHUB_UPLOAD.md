# Upload ENG OSAMA to GitHub (beginner-friendly)

## First: keep the project private until you review it

1. Download `ENG_OSAMA_GitHub_Ready_v0.7.zip` and **extract** it. Do not upload the ZIP as the only file: GitHub would not show the code.
2. Open the extracted `ENG_OSAMA` folder and confirm that you see `bot.py`, `README.md`, `.gitignore`, `.env.example`, the `docs` folder, and the `.github` folder.
3. Check that NONE of these are present: `.bot-token`, `.admin-id`, `.env` with actual credentials, `data/bot.db`, `.venv/`, `.translation-venv/`, `translation_models/`, or personal files.
4. Sign in to https://github.com/ and select **New repository**. Suggested name: `ENG-OSAMA`.
5. Choose **Private** initially, and create a repository without automatically adding a README, `.gitignore`, or license (the package already has those except final license).

## Browser-only upload

1. Open your new repository and choose **uploading an existing file** or **Add file > Upload files**.
2. Drag or select the **contents** of the extracted `ENG_OSAMA` folder, not the outer ZIP file. Keep the subfolders and hidden dotfiles such as `.gitignore` and `.github/workflows/tests.yml`.
3. Review the upload list and commit the files to the main branch. You may need to upload files in batches if your browser has limits.
4. Verify that `README.md` renders on GitHub and that all `*.py`, `requirements*.txt`, `README_AR.md`, and `docs` are visible.
5. Inspect the file list and commit once again for leaked secrets. Do not upload `.bot-token` or the real `.env`.

## For the open-source hosting application

1. Decide on an OSI-approved license. The project includes `docs/LICENSE_MIT_DRAFT.txt` for review; it is not yet active. If you approve MIT, copy its final text into a new root file named `LICENSE` and replace the copyright placeholder appropriately.
2. Consider copyright permissions for educational material shared through the bot. Source code licensing is separate from third-party textbooks, lecture notes, student uploads, and media.
3. After you are satisfied with the secrets audit and license, change repository visibility to **Public** under GitHub repository Settings > General > Danger Zone (the interface labels can change).
4. Use the public link, usually `https://github.com/YOUR_USERNAME/ENG-OSAMA`, when applying to isHosting or Simafri.

## Why a repository does not run the bot

GitHub stores code; it is **not** a permanent 24/7 Python server. You still need a compatible Linux VPS with outgoing Telegram API access to run this version continuously. The bot uses long polling and does not require inbound webhooks or a public HTTPS endpoint.
