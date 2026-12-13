# ZIMBA

A secure, modular, voice-enabled assistant for your computer. The AI never touches the
operating system directly: every action goes through a validated, permission-checked,
audited tool.

```
AI thinks -> Tool Manager validates -> Permission system authorizes -> Computer executes -> ZIMBA reports
```

## Quick start (Windows 10/11, Python 3.12+)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File scripts\run.ps1
```

You can also double-click `setup.bat`, then `run.bat`. Running the .ps1 files directly fails on most PCs because Windows blocks scripts by default, so keep the `-ExecutionPolicy Bypass` part.

Run the two commands one after the other, and only start `run.ps1` once setup prints
"Setup complete". If your internet is slow or blocked, put a `wheels` folder (packages
downloaded for Windows, Python 3.14) in the project root: setup then installs from it
with no internet. Add `-Dev` to setup if you also want the test tools.

Open http://127.0.0.1:8000 in Chrome or Edge, or just wake ZIMBA by voice (next section). It works
immediately in **offline mode** (built-in commands, no API key, no internet). To enable open conversation, edit `backend\.env`:

```env
AI_PROVIDER=anthropic   # or openai, ollama
AI_API_KEY=your-key     # not needed for ollama
```

Linux/macOS: `cd backend && python -m venv ../.venv && ../.venv/bin/pip install -r requirements-dev.txt && ../.venv/bin/python run.py`

## What it can do now

| Command | Tool | Level |
|---|---|---|
| "How is my computer performing?" | get_system_information | 0 |
| "What time is it?" | get_time | 0 |
| "Find files named report" / "Read notes.txt" | search_files / read_file | 0 |
| "Open notepad" | open_application | 1 |
| "Remind me in 10 minutes to stretch" | set_reminder | 1 |
| "Remember that I prefer dark mode" | remember | 1 |
| "Create a folder projects" | create_folder / create_file | 2 |
| "Delete old.txt" | delete_file (asks you to confirm) | 3 |

Files are only touched inside your safe folders (default `Documents\ZIMBA`; change with
`ZIMBA_SAFE_DIRS`). Applications are only opened if registered: Windows defaults are
detected, and you can add more in `data\apps.json` (see `data\apps.example.json`).

Keep safe folders narrow. ZIMBA can read and delete anything inside them, so do not point
`ZIMBA_SAFE_DIRS` at your whole user folder (`C:\Users\you`) or anywhere holding `.ssh`,
browser profiles or `AppData`. A dedicated folder such as `Documents\ZIMBA` is the safe choice.

## Security model

- No shell access. Applications launch from a registry with an argument list, never a shell string.
- Every tool argument is schema-validated (unknown fields rejected).
- Paths are resolved (symlinks and `..` included) and must stay inside safe folders.
- Level 3 actions need a single-use, expiring confirmation from you.
- Tool output, files and memories reach the model labelled as untrusted data.
- Agent loop is bounded by step count and time.
- API requires a token, binds to 127.0.0.1, rejects unexpected Host headers, is rate limited,
  and the page is served with a strict Content-Security-Policy.
- Audit trail in SQLite and `logs\`, with secrets redacted. API keys live only in `.env`.
- Memory stores only what you explicitly ask it to remember, and refuses passwords and keys.

## Wake ZIMBA by voice, fully offline

On Windows, ZIMBA listens for two signals and wakes on either:

- **Two claps** in a row (about half a second apart).
- **Saying "Zimba"** (or "Hey Zimba"). You can say the command in the same breath: "Zimba, open notepad".

When it wakes it says "Yes?", listens for your command, runs it, and speaks the answer. It then
listens for a follow-up for a few seconds and goes back to sleep. If the page is not open, waking
opens it in your browser. Clapping twice while it is talking interrupts it.

Everything is offline. Claps are detected from the raw microphone signal. Speech recognition and
spoken replies use the speech engine that is built into Windows, so nothing is sent over the
internet, no model is downloaded, and audio is never saved. Voice commands go through the same
permission checks as typed ones, and **deleting still needs you to click Confirm** (it is never
confirmed by voice, so background speech or a TV cannot approve it).

Setup and tuning:

- `scripts\calibrate.ps1` (or `calibrate.bat`) shows how loud your claps are and suggests a
  `ZIMBA_CLAP_LEVEL`. Most laptop microphones need this once.
- `scripts\autostart.ps1` starts ZIMBA hidden when you sign in, so clap or "Zimba" always works.
  Turn it off with `-Disable`; `scripts\stop.ps1` stops it now.
- The **Microphone off** button in the page closes the microphone completely.
- All voice options are in `backend\.env.example` (wake words, sensitivity, timeouts).
- If Windows blocks the microphone: Settings > Privacy & security > Microphone > allow desktop apps.
- If "Zimba" is not recognized well, raise or lower `ZIMBA_WAKE_CONFIDENCE`, or use the double clap.

Limits: recognition quality is that of the built-in Windows engine, which is good for short
commands but not as good as cloud or Whisper models. Open-ended conversation offline needs a local
model through Ollama (`AI_PROVIDER=ollama`); the built-in commands work without it. On other
systems the double clap still works, and the page's mic button uses the browser's recognizer,
which in Chrome needs internet.

## Tests

```powershell
scripts\test.ps1
```

## Layout

```
backend/app/{ai,api,security,memory,tools}   core packages
backend/tests                                 95 tests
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
