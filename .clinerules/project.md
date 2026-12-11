# Contest Hub Project Rules

- Workspace: `d:\專題\contest-hub`
- Python venv: `.venv\bin\python.exe` (MSYS2/UCRT64) or `.venv\Scripts\python.exe`
- Stack: Python, Flask, SQLite, Bootstrap 5 (CDN), GitHub Pages (`docs/`), GitHub Actions
- Never run `git reset --hard`, `git clean -fd`, or `git push` without explicit user instruction.
- Never put dev docs or private user uploads/PDFs inside `docs/`.
- Keep `upcoming.json` and `/api/upcoming` backward-compatible for ESP32.
- Keep all 5 `.ics` feeds and `gcal_sync.py` working with stable UIDs/Event IDs.
- Always update `dev_docs/TASKS.md`, `dev_docs/PROGRESS.md`, `dev_docs/NEXT_SESSION.md` after completing subtasks.
