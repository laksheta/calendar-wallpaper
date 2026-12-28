# Agent instructions

- Keep the root `README.md` short. Open with a brief description, embed an overview visual from `visuals/` immediately after the intro (with descriptive alt text; caption concept visuals and mockups), summarize current status, and link key files under **Project files**. Put detailed setup or troubleshooting notes in `docs/` and link them from the root README.
- Keep detailed checks and measurements in [tests/README.md](tests/README.md). Record build, software test, and live desktop/Lively checks separately with date, setup, and observed outcome. Report which checks you ran and which remain pending.
- Keep decisions, measurements, blockers, and next steps inside the repository so future sessions never depend on external chat history.
- When finishing a task or milestone, follow `.agents/skills/verify-and-ship/SKILL.md` to run applicable checks, update `tests/README.md` and `README.md`, commit cleanly, and push completed work to the configured remote.
- Keep Git commits focused on one coherent change. Start the subject with an imperative verb, keep the first line short, and omit the trailing period. Add a blank line and body only when reasoning or trade-offs need explanation.

## Project-specific notes

- **Stack / target:** Python 3.14 local sync server (`app/sync.py`) + static HTML/JS wallpaper (`app/index.html`) for Windows 11 Lively Wallpaper, timezone WIB (`Asia/Jakarta`).
- **Run / build:** `.\.venv\Scripts\python.exe app\sync.py` (serves `http://127.0.0.1:8765/`).
- **Test / verify:** `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` and Edge timeline check `.\.venv\Scripts\python.exe tests\check_timeline.py`.
- **Constraints / gotchas:** Never commit `app/calendars.local.json` (contains private Google Calendar secret iCal URLs; keep git-ignored). Clock and week bounds must stay anchored to `Asia/Jakarta` regardless of browser timezone.
