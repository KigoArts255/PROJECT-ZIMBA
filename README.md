# ZIMBA

A secure, modular, voice-enabled assistant for your computer. The AI never touches the
operating system directly: every action goes through a validated, permission-checked,
audited tool.

```
AI thinks -> Tool Manager validates -> Permission system authorizes -> Computer executes -> ZIMBA reports
```

## Quick start (Windows 10/11, Python 3.12+)

**The simplest way: double-click `start.bat`** in the project folder. On the first run it sets
everything up, then starts ZIMBA and opens the page in your browser. Next time it just starts.

From a terminal you can do the same things in two steps:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1   # once
powershell -ExecutionPolicy Bypass -File scripts\start.ps1   # start + open the page
```

Or double-click `setup.bat`, then `run.bat` (server only; open http://127.0.0.1:8000 yourself).
Running the .ps1 files directly fails on most PCs because Windows blocks scripts by default, so
keep the `-ExecutionPolicy Bypass` part, or use the `.bat` files.

If your internet is slow or blocked, put a `wheels` folder (packages downloaded for Windows,
Python 3.14) in the project root: setup then installs from it with no internet. Add `-Dev` to
setup if you also want the test tools.

It works immediately in **offline mode** (built-in commands, no API key, no internet). To enable
open conversation and web search powered by an AI model, edit `backend\.env`:

```env
AI_PROVIDER=anthropic   # or openai, ollama
AI_API_KEY=your-key     # not needed for ollama
```

Linux/macOS: `cd backend && python -m venv ../.venv && ../.venv/bin/pip install -r requirements-dev.txt && ../.venv/bin/python run.py`

## What it can do now

| Command | Tool | Level |
|---|---|---|
| "How is my computer performing?" / "What time is it?" | get_system_information / get_time | 0 |
| "Find files named report" / "Read notes.txt" / "List files in docs" | search_files / read_file / list_directory | 0 |
| "What apps can you open?" / "List running apps" | list_applications / list_running_apps | 0 |
| "List upcoming events" / "What's on my calendar?" | list_upcoming_events | 0 |
| "Open notepad" (any installed Windows app is scanned) | open_application | 1 |
| "Open Bluetooth settings" / "Open website example.com" | open_windows_setting / open_website | 1 |
| "Search the web for weather in Dodoma" (web_fetch reads a public page for the AI model) | web_search / web_fetch | 1 |
| "Draft email to ann@example.com about the meeting" | draft_email (opens a draft, never sends) | 1 |
| "Mute" / "Unmute" | set_voice_muted | 1 |
| "Add event meeting tomorrow at 5pm" | add_calendar_event | 1 |
| "Remind me in 10 minutes to stretch" / "Remember that …" | set_reminder / remember | 1 |
| "Create a folder projects" / "Move a.txt to b.txt" / "Copy …" / "Rename …" / "Organize this folder" | create_folder, create_file, move_path, copy_path, rename_path, organize_folder | 2 |
| "Close notepad" | close_application | 2 |
| "Delete old.txt" | delete_file | 3 |
| "Run powershell Get-Date" / "Run dir in cmd" | run_shell (page Confirm only, never voice) | 3 |

Level 2 actions ask **"Sir, can I …?"** first. You can click Confirm, or reply **"so"** (typed
or spoken). Level 3 actions (delete, PowerShell/Command Prompt) can only be confirmed with the
page Confirm button — never by voice. Files are only touched inside your safe folders (default
`Documents\ZIMBA`; change with `ZIMBA_SAFE_DIRS`). Applications are found by scanning Windows
defaults, Start Menu/Desktop shortcuts and installed-app registry entries, plus `data\apps.json`.

Keep safe folders narrow. ZIMBA can read and delete anything inside them, so do not point
`ZIMBA_SAFE_DIRS` at your whole user folder (`C:\Users\you`) or anywhere holding `.ssh`,
browser profiles or `AppData`. A dedicated folder such as `Documents\ZIMBA` is the safe choice.

## Security model

- Applications launch from a registry with an argument list, never a shell string.
- PowerShell/Command Prompt is a level 3 tool: only the fixed `powershell.exe`/`cmd.exe` is used,
  the command is a single argument with `shell=False`, output is size-limited, and it only runs
  after you click Confirm on the page (never by voice reply).
- Every tool argument is schema-validated (unknown fields rejected).
- Paths are resolved (symlinks and `..` included) and must stay inside safe folders. File moves,
  copies and renames never overwrite, refuse symbolic links and refuse executable/script extensions.
- Level 2 actions ask first and can be approved by clicking Confirm or replying **"so"**;
  level 3 actions need a single-use, expiring click-only confirmation.
- Web search/fetch only use http/https public addresses; local and private network addresses are
  refused, including on redirects. Fetched pages are treated as untrusted data.
- Tool output, files, web pages and memories reach the model labelled as untrusted data.
- Agent loop is bounded by step count and time.
- API requires a token, binds to 127.0.0.1, rejects unexpected Host headers, is rate limited,
  and the page is served with a strict Content-Security-Policy.
- Audit trail in SQLite and `logs\`, with secrets redacted. API keys live only in `.env`.
- Memory stores only what you explicitly ask it to remember, and refuses passwords and keys.

## Wake ZIMBA by voice, fully offline

On Windows, ZIMBA listens for two signals and wakes on either:

- **Three claps** in a row (about half a second apart; change with `ZIMBA_CLAP_COUNT`).
- **Saying "Zimba"** (or "Hey Zimba"). You can say the command in the same breath: "Zimba, open notepad".

When it wakes it says **"Welcome Sir"** (change with `ZIMBA_WAKE_GREETING`), listens for your
command, runs it, and speaks the answer in a **male voice** when one is installed
(`ZIMBA_VOICE_GENDER`). It listens for a follow-up for a few seconds and goes back to sleep. If
the page is not open, waking opens it in your browser. Clapping three times while it is talking
interrupts it.

While you speak, the words being recognized stream into the command box. When you finish, the
final words stay in the box for you to correct (nothing is sent until you press Send).
Say or type **"mute"** (or "be quiet") to stop spoken replies; "unmute" turns them back on.
Listening keeps working while muted. The **Voice** button in the page does the same.

A level 2 confirmation question ("Sir, can I …?") can be answered aloud with **"so"**.
Level 3 actions (delete, PowerShell/Command Prompt) are **never** confirmed by voice — always
click Confirm. When the battery drops **below 10%** and the charger is not plugged in, ZIMBA
reminds you once (spoken, shown on the page and sent as a page event).

Everything is offline. Claps are detected from the raw microphone signal. Speech recognition and
spoken replies use the speech engine that is built into Windows, so nothing is sent over the
internet, no model is downloaded, and audio is never saved.

Setup and tuning:

- `scripts\calibrate.ps1` (or `calibrate.bat`) shows how loud your claps are and suggests a
  `ZIMBA_CLAP_LEVEL`. Most laptop microphones need this once.
- `scripts\autostart.ps1` starts ZIMBA hidden when you sign in, so clap or "Zimba" always works.
  Turn it off with `-Disable`; `scripts\stop.ps1` stops it now.
- The **Microphone off** button in the page closes the microphone completely.
- All options are in `backend\.env.example` (wake words, clap count, greeting, voice gender,
  confirmation level, battery threshold, shell timeout, app scanning).
- If Windows blocks the microphone: Settings > Privacy & security > Microphone > allow desktop apps.
- If "Zimba" is not recognized well, raise or lower `ZIMBA_WAKE_CONFIDENCE`, or use the claps.

Limits: recognition quality is that of the built-in Windows engine, which is good for short
commands but not as good as cloud or Whisper models. Open-ended conversation offline needs a local
model through Ollama (`AI_PROVIDER=ollama`); the built-in commands work without it. On other
systems the clap wake still works, and the page's mic button uses the browser's recognizer,
which in Chrome needs internet. Web search needs an internet connection; open conversation needs
an AI provider configured.

## Tests

```powershell
scripts\test.ps1
```

## Layout

```
backend/app/{ai,api,security,memory,tools}   core packages
backend/tests                                 pytest suite (see docs/CHANGES.md)
frontend/                                     served by the backend
data/ logs/                                   runtime (git-ignored where sensitive)
```


---

## Re-engineered interface (27 November 2026)

The frontend has been refreshed into a responsive, JARVIS-inspired command workspace while preserving the existing backend API and JavaScript integration contracts.

- `docs/REENGINEERING_CHANGELOG.md` — audit, exact file changes, and verification results.
- `docs/JARVIS_FEATURE_ROADMAP.md` — staged feature plan inspired by cinematic JARVIS capabilities.
- `_original_backup/` — original frontend files for rollback.

The refreshed interface remains dependency-free and uses local system fonts and CSS effects. The assistant core illustration is decorative; live operational status continues to come from the existing backend voice and health endpoints.

### Verification

From `backend/`:

```powershell
python -m pytest -q
```

Frontend JavaScript syntax check (requires Node.js):

```powershell
node --check ..\frontend\app.js
```

The provided backend test suite passed with 140 tests in the development environment. Windows voice hardware and real-world speech behavior still require testing on the target PC.


---

## Home Screen interface (10 December 2026)

The page is now the orb "home screen": the orb shows asleep, listening, thinking and speaking; the line under it shows
what ZIMBA is saying; the bar at the bottom takes typed commands. The **Activity** button opens the action ledger and
the conversation. Delete-type actions show a **Confirm / Cancel** card, and only a click confirms them.

Details are in `docs/REENGINEERING_CHANGELOG.md` (Revision 1.2). The previous interface is in
`_original_backup/frontend_v1.1/` (copy its three files into `frontend/` to roll back). Only `frontend/` changed.

---

## ZIMBA reinvention (23 December 2026)

Implements the assistant requests from pages 11–15 of `uploads/zimba_corrections for reinventions.pdf`
and the three reference images: "Welcome Sir" greeting on the wake word or three claps, installed-app
scanning, web search, local PC capabilities (settings, files, running apps, calendar, email drafts,
shell), level 2 permission questions confirmed by "so", level 3 PowerShell/cmd (page Confirm only),
male voice preference, live recognized words streamed for correction, the "mute" keyword, and the
battery reminder below 10%.

- [docs/CHANGES.md](docs/CHANGES.md) — detailed change log, requirement mapping and verification.
- [docs/ZIMBA_SRS.md](docs/ZIMBA_SRS.md) — System Requirement Specifications in the e-GA Tanzania format.
- **Downloadable copies:** open **Activity → Documents** on the page to download the SRS and the
  change log as PDF, Word or Markdown. Generated files also sit in `docs/` (`ZIMBA_SRS.pdf`,
  `ZIMBA_SRS.docx`, `CHANGES.pdf`, `CHANGES.docx`); rebuild them after editing either Markdown
  source with `python scripts\export_docs.py` (Word uses only the standard library; PDF needs
  `pymupdf`, installed globally or in `.venv`).
- Start with `start.bat` (one step).
