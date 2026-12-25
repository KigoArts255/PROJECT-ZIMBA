# ZIMBA Reinvention — Change Log

**Date:** 23 December 2026
**Source of requirements:** `uploads/zimba_corrections for reinventions.pdf` pages 11–15 (ZIMBA Project
Reinvention) and the three attached reference images (`uploads/image.png`, `uploads/image.webp`,
`uploads/image-2.webp`).
**Companion document:** [ZIMBA_SRS.md](ZIMBA_SRS.md) — System Requirement Specifications in the
e-GA Tanzania format.

## 1. Scope

### In scope (implemented)

1. Wake greeting **"Welcome Sir"** when woken by the wake word or **3 claps** (was "Yes?" / 2 claps).
2. Scan installed Windows applications and open any requested app.
3. Use the internet — **web search** (and reading a public page) when an AI model is configured / when asked.
4. Interact locally with the PC for user requests:
   - launch and manage Windows applications,
   - work with files and folders,
   - search the computer,
   - control supported Windows settings,
   - browser-assisted tasks (open safe web addresses),
   - review calendars and upcoming events,
   - assist with email and communication (draft only),
   - organize information (organize files, events, memories).
5. Before a **level 2** action, ask permission ("Sir, can I …?") and let the user confirm by replying **"so"**.
6. **Level 3:** open PowerShell / cmd and execute the given task (validated tool flow; page Confirm
   button only, never voice).
7. Prefer a **male voice**.
8. While listening, **stream recognized words** to the screen so the user can correct them; the final
   words populate the editable input instead of auto-sending.
9. **"mute"** keyword stops voice responses.
10. Remind the user to plug the PC into the charger when the **battery is below 10%**.
11. Provide a **simple way to start ZIMBA** (`start.bat`).
12. This change log and the e-GA-format SRS.
13. Make these documents **downloadable** — generated PDF, Word and Markdown copies offered from the
    page's Activity drawer through token-protected API routes.

### Out of scope

- **PDF pages 1–10** contain corrections for a separate giveaway/website (Mumangi / Kingdom), not for
  the ZIMBA assistant. They were deliberately not implemented and no files for that site were changed.
- Cloud AI provider keys, wake-word model replacement (Whisper/Piper), full browser automation,
  sending email automatically, and a Windows installer were not requested and are not part of this work.

---

## 2. Requirement → implementation mapping

| # | Requirement | Implementation | Tests |
|---|---|---|---|
| 1 | Say "Welcome Sir" on wake word or 3 claps | `backend/app/audio/voice.py` (`wake_greeting`), `backend/app/audio/claps.py` (`clap_count=3` + run-length handling), `config.py` (`ZIMBA_WAKE_GREETING`, `ZIMBA_CLAP_COUNT`), `backend/calibrate.py`, page clap hint | `tests/test_claps.py`, `tests/test_voice.py` (`test_three_claps_wake_and_greet`), `tests/test_ai.py` (empty input → "Welcome Sir") |
| 2 | Scan installed apps and open any of them | `backend/app/tools/apps.py`: Windows defaults + Start Menu/Desktop `.lnk` + Uninstall registry `DisplayIcon`, aliases and unique prefix matching; `.lnk` opened via `os.startfile`; `ZIMBA_SCAN_APPS`; `main.py` passes `scan=settings.scan_apps` | `tests/test_tools.py` (`test_app_registry_scans_trusted_shortcuts_and_skips_noise`, `test_open_application_only_via_registry`) |
| 3 | Internet access / web search | `backend/app/tools/web.py` (`web_search` via DuckDuckGo Lite, `web_fetch` with redirect handling and SSRF guard), rules for "search the web for …", "look up … online"; AI providers can call both tools when configured | `tests/test_web.py`, `tests/test_ai.py` rule intents |
| 4a | Launch/manage Windows apps | `open_application` (L1), `list_running_apps` (L0), `close_application` (L2, protected Windows processes and ZIMBA itself refused) | `tests/test_tools.py`, `tests/test_processes.py` |
| 4b | Work with files and folders | `list_directory` (L0), `move_path`, `copy_path`, `rename_path`, `organize_folder` (L2); existing search/read/create/delete | `tests/test_files_tools.py`, `tests/test_tools.py` |
| 4c | Search your computer | existing `search_files` (unchanged) plus `list_directory` | existing tests |
| 4d | Control supported Windows settings | `open_windows_setting` (L1) with a strict allowlist of `ms-settings:` pages and aliases; unknown names refused with the list of supported settings | `tests/test_windows_tools.py` |
| 4e | Browser-assisted tasks | `open_website` (L1) http/https only, optional scheme, rejects non-web links and invalid ports; `web_fetch` for reading | `tests/test_windows_tools.py`, `tests/test_web.py` |
| 4f | Calendar / upcoming events | `add_calendar_event` (L1), `list_upcoming_events` (L0), SQLite storage (`store.add_event` / `list_events`), rule date/time parsing | `tests/test_calendar.py`, `tests/test_ai.py` (`test_rule_calendar_event_parsing`) |
| 4g | Email / communication assistance | `draft_email` (L1) opens a `mailto:` draft in the default mail app; never sends | `tests/test_windows_tools.py` |
| 4h | Organize information | `organize_folder` (by Images/Documents/Audio/Video/Archives/Code/Programs/Other, no overwrite), calendar events, existing memories | `tests/test_files_tools.py` |
| 5 | Level 2 permission question, confirm with "so" | `ToolManager._permission_question` ("Sir, can I …?"), `PendingAction.level`/`voice_confirm`, `Orchestrator._try_voice_confirmation` (intercepts "so" and cancel words), page card with "so" hint | `tests/test_ai.py` (`test_offline_end_to_end`, `test_level_2_confirmation_accepts_so_with_punctuation_and_cancel_word`, `test_so_only_approves_the_latest_pending_action`) |
| 6 | Level 3 PowerShell / cmd | `backend/app/tools/shell.py` (`run_shell`, L3, fixed exe, single argv item, `shell=False`, timeout + process-tree kill, output cap); `voice_confirm=False`; orchestrator refuses "so" with `LEVEL_3_VOICE_REFUSAL`; page card click-only | `tests/test_shell.py` |
| 7 | Male voice | `ZIMBA_VOICE_GENDER=male`; `SpeechHost` `-VoiceGender`; `scripts/speech_host.ps1` picks a male SAPI voice first; page `speechSynthesis` fallback prefers male local voices | `tests/test_voice.py` (`test_status_reports_state`), `host.py` encoding tests |
| 8 | Stream recognized words; no auto-send | `speech_host.ps1` emits `hearing` JSON for `SpeechHypothesized`; `VoiceService` publishes `hearing` only while awake and not speaking; `frontend/app.js` writes `hearing` and final `heard` text into `#input`, focuses it, does not send | `tests/test_voice.py` (`test_hearing_words_stream_only_while_awake_and_not_speaking`); browser recognition interim results handled too |
| 9 | "mute" keyword stops voice | `set_voice_muted` tool (L1); mute/unmute phrases in `rules.py`; `VoiceService.muted` drops `say()`, suppresses greeting, still listens; `POST /api/voice/muted`; Voice button toggles mute | `tests/test_voice.py` (`test_mute_*`, `test_mute_endpoint_over_http`), `tests/test_windows_tools.py` (mute tool) |
| 10 | Battery reminder below 10% | `backend/app/services/battery.py` `BatteryWatcher`; wired in `main.py` lifespan; `GET /api/battery`; page handles `battery` event (banner + reply + speak if backend silent) | `tests/test_battery.py`, `tests/test_api.py` (`test_battery_endpoint_*`) |
| 11 | Simple start | `start.bat` → `scripts/start.ps1` (first-run setup, start server, open page); README quick start updated | PowerShell parser check; see §8 |

---

## 3. Detailed changes

### 3.1 Configuration — `backend/app/config.py`, `backend/.env.example`

New fields (all validated at startup, bad values raise `ConfigError`):

| Setting | Env var | Default | Allowed |
|---|---|---|---|
| `clap_count` | `ZIMBA_CLAP_COUNT` | `3` | 1–5 |
| `wake_greeting` | `ZIMBA_WAKE_GREETING` | `Welcome Sir` | 1–80 chars, one line |
| `voice_gender` | `ZIMBA_VOICE_GENDER` | `male` | male / female / any |
| `confirm_level` | `ZIMBA_CONFIRM_FROM_LEVEL` | `2` | 2–3 |
| `scan_apps` | `ZIMBA_SCAN_APPS` | `on` | bool |
| `battery_watch` | `ZIMBA_BATTERY_WATCH` | `on` | bool |
| `battery_threshold` | `ZIMBA_BATTERY_THRESHOLD` | `10` | 1–50 |
| `battery_poll_seconds` | `ZIMBA_BATTERY_POLL_SECONDS` | `30` | 5–3600 |
| `shell_timeout_seconds` | `ZIMBA_SHELL_TIMEOUT` | `30` | 1–120 |

`.env.example` documents each one with comments.

### 3.2 Security and confirmations — `security/permissions.py`, `tools/manager.py`

- `PendingAction` now carries `level` and `voice_confirm`; `ConfirmationStore.create(...)` accepts them.
- `ConfirmationStore.peek(token)` inspects a pending action without consuming it;
  `latest(voice_confirm=None)` returns the most recent pending action.
- `ToolManager` asks for confirmation when `level >= settings.confirm_level` (default 2) **or**
  the tool is level 3. Level 2 descriptions are phrased as a polite question:
  "Sir, can I create the folder …?".
- `voice_confirm = level < 3`: only level 2 may be approved by saying/typing "so". Level 3 is
  click-only.
- `Outcome` has `voice_confirm`, exposed in `as_dict()` and in the orchestrator confirmation payload
  (`token`, `tool`, `description`, `expires_in`, `level`, `voice_confirm`).
- `create_folder` / `create_file` now run name and blocked-extension prechecks **before** asking, so
  unsafe names are refused immediately and never produce a confirmation card.
- `ToolContext` gained `voice` and `battery`; `ToolManager.attach_voice` / `attach_battery` wire them.

### 3.3 Tool catalogue

All tools are schema-validated pydantic models (`extra="forbid"`), audited, and level-tagged.

| Tool | Level | Confirmation | Notes |
|---|---|---|---|
| `web_search` | 1 | none | DuckDuckGo Lite HTML parsed to title/url/snippet; decodes `uddg` links; HTTP/network errors reported cleanly |
| `web_fetch` | 1 | none | http/https only; resolves host and rejects non-global IPs on every redirect; text/html/json/xml only; 2 MB cap; output truncation marker |
| `open_windows_setting` | 1 | none | Allowlist of 40+ `ms-settings:` pages with aliases ("screen" → display, "wifi" → network-wifi, etc.) |
| `open_website` | 1 | none | Normalises bare domains to `https://`; rejects non-http schemes, credentials, whitespace, invalid ports, scheme-like input such as `javascript:` |
| `run_shell` | **3** | page click only | `powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command <cmd>` or `cmd.exe /d /c <cmd>`; argv list, `shell=False`, cwd = first safe folder, timeout capped by `ZIMBA_SHELL_TIMEOUT`, kills process tree on timeout, 6000-char output cap |
| `list_directory` | 0 | none | Sorted dirs-first listing, entry cap |
| `move_path`, `copy_path`, `rename_path`, `organize_folder` | 2 | click or "so" | Inside safe folders only; no overwrite; no symbolic links; blocked executable/script extensions; refuse top-level safe folders; refuse folder into itself; organize creates type subfolders and renames collisions `name (2).ext` (max 500 files) |
| `list_running_apps` | 0 | none | Filters protected Windows processes and ZIMBA's own process |
| `close_application` | 2 | click or "so" | Refuses protected names (`explorer.exe`, `svchost`, `lsass`, …) and ZIMBA itself before asking; resolves registered exe names; terminates matches, then kills survivors |
| `add_calendar_event` | 1 | none | Date `YYYY-MM-DD`, time `17:00`/`5pm`/`5:30 pm`; time-only in the past rolls to tomorrow; date-only defaults 09:00 |
| `list_upcoming_events` | 0 | none | Next N days (1–365), ordered |
| `draft_email` | 1 | none | Validates address, builds `mailto:` with subject/body, opens default mail app; never sends |
| `set_voice_muted` | 1 | none | Mute/unmute via running `VoiceService` |
| existing `get_time`, `get_system_information`, `list_applications`, `search_files`, `read_file`, `list_memories` | 0 | none | unchanged behaviour |
| existing `open_application`, `set_reminder`, `remember`, `forget_memory` | 1 | none | app registry scanning added (see 3.4) |
| existing `create_folder`, `create_file` | 2 | click or "so" (now asks first) | unchanged safe-name rules |
| existing `delete_file` | 3 | page click only | unchanged |

`backend/app/tools/registry.py` aggregates all tool groups; `main.py` and manager use it automatically.

### 3.4 Application scanning — `backend/app/tools/apps.py`

- `AppRegistry(..., scan=True, scan_dirs=None)`:
  - Windows defaults (`notepad`, `calculator`, `explorer`, `chrome`, `edge`, `vscode`),
  - `.lnk` shortcuts from user/global Start Menu Programs, user/public Desktop (Startup folder skipped;
    names containing "uninstall", "readme", "license", etc. skipped),
  - installed desktop apps from the three Uninstall registry keys via `DisplayIcon` (only existing
    absolute `.exe` paths; updater/setup/uninstall entries skipped),
  - `data/apps.json` entries still override/add.
- Name resolution: normalised exact key, aliases (`google chrome` → `chrome`, `vs code` → `vscode`,
  `file explorer` → `explorer`, …), then unique prefix match (`paint pro` → `paint pro (64-bit)`).
- `.lnk` shortcuts are opened by Windows (`os.startfile`); executables are launched with a list argv,
  never a shell string. The model can only name an app; it never supplies a path.

### 3.5 Rules and orchestrator

- `backend/app/ai/rules.py`:
  - empty input → "Welcome Sir";
  - rewritten `HELP_REPLY` describing the new capabilities;
  - new offline intents: mute/unmute, web search (3 phrasings), Windows settings, website open,
    PowerShell/cmd run (two phrasings), running apps list, close app, list/create/move/copy/rename/
    organize/delete/read/search files, calendar add (date/time extraction, "today"/"tomorrow"/ISO dates)
    and list, draft email (to/subject/about/saying), existing intents preserved.
- `backend/app/ai/orchestrator.py`:
  - before calling the provider, `_try_voice_confirmation` handles `"so"` and cancel words
    (`cancel`, `cancel that`, `cancel it`, `no`, `no thanks`, `never mind`, `forget it`):
    - `"so"` executes the **latest** pending level 2 action only;
    - `"so"` against a level 3 action returns a refusal and leaves the token pending for the page;
    - cancel works on any pending action;
  - confirmation reply text says either "Say or type 'so', or click Confirm." (level 2) or
    "This is a level 3 action, so click Confirm on the page to allow it." (level 3);
  - confirmation payload adds `tool` so the page can settle the matching card when chat tool events
    complete the action.

### 3.6 Voice and audio

- `backend/app/audio/claps.py`: `ClapDetector(audio_rate, min_level=..., clap_count=3)`; a run of
  exactly `clap_count` claps fires once; shorter runs don't fire; longer runs are spoiled (ignored)
  and reset; existing double-clap behaviour available by passing `clap_count=2`.
- `backend/app/audio/voice.py`:
  - uses `settings.clap_count`; greeting `settings.wake_greeting` ("Welcome Sir");
  - `muted` state: `set_muted()`, `_on_muted()` stops current speech and publishes `muted`;
    `say()` is ignored when muted; wake while muted still sets command mode and listens without a
    spoken greeting; listening/mic privacy switch unchanged;
  - forwards `hearing` host events only while awake, listening and not speaking;
  - status adds `muted`, `clap_count`, `voice_gender`.
- `backend/app/audio/host.py`: `SpeechHost(..., voice_gender="male")` passes `-VoiceGender`.
- `scripts/speech_host.ps1`:
  - `-VoiceGender` selects a SAPI voice by gender preference (male first, then default);
  - `SpeechHypothesized` events are emitted as `{"type":"hearing","text":...}` JSON lines;
  - protocol documented at the top (`MODE wake|command|barge|off`, `SAY <base64>`, `STOP`, `QUIT`).
- `backend/calibrate.py`: uses `settings.clap_count`; messages say "clap N times".

### 3.7 Battery watcher — `backend/app/services/battery.py`

- `BatteryWatcher(settings, hub, voice=None, sensor=None)` polls `psutil.sensors_battery()` (or an
  injected sensor) every `battery_poll_seconds` on a daemon thread.
- Low = not plugged in **and** percent strictly below `battery_threshold` (default 10).
- On the first low reading of a cycle: marks notified, speaks "Sir, the battery is at N percent,
  below 10 percent. Please plug in the charger." via `voice.say(message, listen_after=False)`,
  publishes hub event `battery` with `percent`, `charging`, `threshold`, `message`, `spoken`.
- No repeat events while still low; resets when plugged in or at/above threshold; keeps the active
  reminder message in `latest` so `GET /api/battery` still shows it.
- Missing/failing sensor is safe (`available: false`).

### 3.8 API — `backend/app/main.py`

- Uses `AppRegistry(..., scan=settings.scan_apps)`, attaches voice and battery to the tool manager.
- Starts/stops `BatteryWatcher` in the lifespan when `battery_watch` is on.
- New endpoints (token-protected like the rest):
  - `POST /api/voice/muted` `{ "muted": bool }` → `{ "ok": true, "muted": bool }`
  - `GET /api/battery` → latest battery status object.
  - `GET /api/docs` → published documents (`ZIMBA_SRS`, `CHANGES`) with formats, sizes and URLs.
  - `GET /api/docs/{filename}` → attachment download for an allowlisted name/format; 404 otherwise.
- Disabled voice status now includes `muted`, `clap_count`, `voice_gender` and uses
  `hub.replay_from()` for `since`.

### 3.9 Frontend — `frontend/app.js`, `frontend/index.html`, `frontend/styles.css`

All changes stay CSP-clean (`textContent` only, no inline script/style, no external assets, no
purple/emojis, no new dependencies).

- **Listening words:** backend `hearing` events and browser interim results write into `#input`;
  final `heard` / final browser result puts the text in the box, focuses it on desktop, sets the
  "Check the words" state, and does **not** send. The user presses Send (or Enter) to submit.
- **Asleep hint:** shows "Clap N times or say \"Zimba\" to wake me." from `status.clap_count`.
- **Mute:** Voice button toggles `/api/voice/muted` when backend voice is on and reflects
  `status.muted`; becomes "Voice muted". Browser speech stops when muted.
- **Male voice preference:** local browser voice selection prefers male English voice names.
- **Confirmations:** card title shows "(level N)"; level 2 cards say `You can also answer "so"
  aloud or type "so".`; level 3 cards say `This is a level 3 action: only a click here confirms it,
  never your voice.` Cards track their tool and settle automatically when chat `tool_events` report
  the result (typed or spoken "so"), and expiry timers are cleared when settled.
- **Battery events:** banner in warn tone, reply line, ledger entry, and browser speech only if the
  backend did not already speak it (`event.spoken`).
- **Long-poll:** page keeps polling voice events whenever online (so battery events arrive even
  when voice is disabled).
- New quick-command chips: "Search the web", "Open settings", "Running apps", "Mute".
- **Documents section** in the Activity drawer: lists the SRS and change log with PDF / Word /
  Markdown buttons (with file sizes); each button fetches the file with the `X-Zimba-Token` header
  and saves it through a temporary `<a download>` link (object URL revoked afterwards). Loaded when
  the service is online or the drawer opens, retried on the next health check if it failed.
- Asset version bumped to `v=20261223-docs`; `.banner[data-tone="warn"]` and `.docs-list` /
  `.doc-item` / `.doc-btn` styles added.

### 3.10 One-step start

- **`start.bat`** (project root): double-click to start ZIMBA. Runs `scripts/start.ps1`, keeps the
  window open on errors.
- **`scripts/start.ps1`**:
  - runs `scripts/setup.ps1` automatically if `.venv\Scripts\python.exe` is missing;
  - copies `backend\.env.example` → `backend\.env` if missing;
  - reads `ZIMBA_PORT` from `.env` (default 8000) and opens `http://127.0.0.1:<port>/` in the
    default browser once the server answers (started in a background job, cleaned up on exit);
  - then runs `scripts/run.ps1` (unchanged; still used by autostart).
- Existing `setup.bat`, `run.bat`, `calibrate.bat`, `stop.bat`, `scripts\autostart.ps1` remain valid.

### 3.11 Downloadable documents

- **`scripts/export_docs.py`** (new, stdlib-only for Word): converts `docs/ZIMBA_SRS.md` and
  `docs/CHANGES.md` into `.docx` (WordprocessingML package with heading/code/quote/table styles,
  repeated header rows, footer with page X of Y fields, hyperlinks) and `.pdf` (PyMuPDF Story using
  the local Segoe UI / Consolas fonts, A4, page footer "Page X of Y", fonts subset). Options:
  `--only ZIMBA_SRS|CHANGES`, `--formats docx,pdf` (default both). If PyMuPDF is missing the Word
  files are still written and the PDF step is skipped with a notice.
- **Generated files** sit beside the Markdown sources:
  `docs/ZIMBA_SRS.docx`, `docs/ZIMBA_SRS.pdf`, `docs/CHANGES.docx`, `docs/CHANGES.pdf`.
  Re-run `python scripts\export_docs.py` after editing either Markdown document.
- **API** (`backend/app/main.py`):
  - `GET /api/docs` returns `{ "documents": [ { "name", "title", "formats": [ { "format",
    "filename", "media_type", "size", "url" } ] } ] }`, offering only files that exist on disk in
    the order PDF, Word, Markdown.
  - `GET /api/docs/{filename}` serves the file as an attachment (`Content-Disposition: attachment`,
    `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`). The regex
    `^([A-Za-z0-9_]+)\.(md|pdf|docx)$` plus the `DOCUMENTS` allowlist (`ZIMBA_SRS`, `CHANGES`) means
    no other file under `docs/` (or outside it) can be requested; anything else returns 404.
  - Both routes require the API token (401 without it) like every other data route.
- **Tests** (`backend/tests/test_api.py`): auth loop includes both routes; listing/download test
  checks format metadata, attachment headers, PDF signature and Markdown content; traversal/unknown
  name test covers `README.pdf`, `.exe`, extension-less, `..%2F` and `..%5C` forms.

### 3.12 Other files touched

- `backend/app/memory/store.py`: calendar event table helpers `add_event`, `list_events`.
- `backend/app/tools/base.py`: `ToolContext.voice`, `ToolContext.battery`.
- `backend/tests/conftest.py`: test env sets `ZIMBA_VOICE=off`, `ZIMBA_SCAN_APPS=off`,
  `ZIMBA_BATTERY_WATCH=off` so tests never touch real OS services.
- Tests updated for the new behaviour: `test_claps.py` (3-clap default, plus explicit legacy
  `clap_count=2` tests), `test_voice.py` ("Welcome Sir", 3 claps, mute, hearing), `test_ai.py`
  ("Welcome Sir", level 2 confirm/"so", new intents), `test_api.py` (auth for new routes, CSP
  cache-control prefix, battery endpoint), `test_tools.py` (confirmation helper, scanned apps).
- New tests: `test_web.py`, `test_shell.py`, `test_windows_tools.py`, `test_files_tools.py`,
  `test_processes.py`, `test_calendar.py`, `test_battery.py`.
- `scripts/export_docs.py`, `docs/ZIMBA_SRS.{docx,pdf}`, `docs/CHANGES.{docx,pdf}` added for the
  downloadable documents; `README.md` points to them.

---

## 4. Security notes and deliberate limitations

- **Shell is never `shell=True`.** Only `powershell.exe`/`cmd.exe` are chosen by code; the command
  is one argv element. `run_shell` is level 3 and can only be approved by clicking Confirm on the
  page. A voice "so" is explicitly refused with a message and leaves the token pending.
- **Voice "so" is level 2 only.** "so" executes only the **latest** pending action so a stale or
  background confirmation cannot be approved out of order. Cancel words work on any pending action.
- **Web fetch SSRF guard:** every hop is checked; scheme must be http/https; credentials refused;
  host must resolve only to global IPs. Fetched text is returned to the model labelled untrusted.
- **File operations** stay inside `ZIMBA_SAFE_DIRS`, resolve symlinks, never overwrite, refuse
  moving/copying folders into themselves, refuse symbolic links, refuse creating/moving to blocked
  executable/script suffixes. `organize_folder` skips symlinks and caps at 500 files.
- **Closing apps** refuses system process names and ZIMBA's own process. Closing a name can match
  several processes (reported count in the result).
- **Battery reminder** is rate-limited to once per low-battery cycle.
- **Email** opens a `mailto:` draft only; nothing is sent automatically. Address, subject and body
  are URL-encoded; newlines in address/subject rejected.
- **Open website** rejects non-http(s) schemes, credentials, whitespace, invalid ports, and bare
  scheme-like strings (`javascript:`, `mailto:`). It does not block opening a public URL in the
  browser (the browser's own protections apply).
- **Not done / limitations:**
  - `web_search` relies on DuckDuckGo Lite HTML; if its markup changes results may become empty
    (handled as "No web results found").
  - Assistant-level "control Windows settings" means opening supported Settings pages, not toggling
    arbitrary registry settings.
  - Calendar/events are local SQLite only (no Outlook/Google sync).
  - `close_application` matches by process name or registered exe; unusual apps with unrelated
    process names may need the process name rather than the app display name.
  - "Mute" affects spoken replies; listening/clap wake still works (by design, so you can unmute by
    voice).
  - `web_fetch` is available to the AI model; the offline rule set has no dedicated phrase for it.

---

## 5. How to run

1. Double-click **`start.bat`** (first run installs dependencies, then opens the page).
2. Or from PowerShell:

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1   # once
   powershell -ExecutionPolicy Bypass -File scripts\start.ps1
   ```

3. Or `setup.bat` then `run.bat` (server only; open http://127.0.0.1:8000).

To enable AI-driven conversation and model-chosen web reads, edit `backend\.env`:

```env
AI_PROVIDER=anthropic   # or openai, ollama
AI_API_KEY=your-key     # not needed for ollama
```

## 6. How to verify

From `backend/`:

```powershell
..\.venv\Scripts\python.exe -m pytest -q
```

Frontend syntax check (Node.js):

```powershell
node --check frontend\app.js
```

PowerShell parse check for the launcher scripts (optional):

```powershell
$e = $null; [System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path scripts\start.ps1), [ref]$null, [ref]$e); $e.Count
```

Manual checks on a Windows PC with a microphone:

- Wake by saying "Zimba" or clapping 3 times → hear "Welcome Sir" in a male voice.
- Say "search the web for weather in Dodoma" with an AI provider configured (or click the
  "Search the web" chip) → results are spoken/shown.
- Say/type "create a folder inbox" → "Sir, can I create the folder …?" → reply "so" → folder is
  created; the confirmation card settles. Try deleting a file → card says level 3 and voice "so"
  is refused; click Confirm to proceed.
- Say "run powershell Get-Date" → level 3 card; voice "so" refused; click Confirm runs it.
- Say or type "mute" → no more spoken replies; "unmute" restores them. Voice button mirrors this.
- While listening, words appear in the command box; the final sentence stays there for editing and
  does not send until you press Send.
- Unplug the charger with battery under 10% → one spoken + on-page "plug in the charger" reminder.
- Say "open Bluetooth settings", "open website example.com", "list running apps", "draft email to
  ann@example.com about the meeting", "add event meeting tomorrow at 5pm", "list upcoming events",
  "organize this folder".
- Open **Activity → Documents** and click PDF, Word or Markdown for the SRS and the change log; the
  file downloads and a "Downloaded …" banner appears. After editing either Markdown file, run
  `python scripts\export_docs.py` to rebuild the PDF/Word copies.

## 7. Verification performed in this workspace

- `backend` test suite: **299 passed, 4 skipped** (303 collected), including all new tool suites,
  document download endpoints and security checks. Skips are platform/privilege-dependent (e.g.
  symlink creation, Windows-only behaviour) and pre-existing.
- `node --check frontend/app.js` passed.
- PowerShell parser check passed for `scripts/start.ps1`, `run.ps1`, `setup.ps1`,
  `speech_host.ps1`.
- `.env.example` and config validation covered by tests.
- `scripts/export_docs.py` generated `docs/ZIMBA_SRS.pdf` (45 pages), `docs/ZIMBA_SRS.docx`,
  `docs/CHANGES.pdf` (10 pages) and `docs/CHANGES.docx`; the DOCX packages were checked for ZIP/XML
  integrity and rendered PDF pages were inspected (no text past the margins).

## 8. Not verified here (needs the target Windows PC)

- Real microphone clap detection at 3 claps and SAPI wake-word recognition.
- Real SAPI **hearing** streaming (`SpeechHypothesized`) and **male voice** selection in
  `speech_host.ps1` (the script was syntax-checked; its JSON protocol is covered by host tests).
- Real battery sensor events on a laptop.
- Real application scanning on a full desktop and launching `.lnk` shortcuts.
- Real PowerShell/cmd execution through the UI (handler logic tested with a fake `Popen`).
- The updated page in a real browser, including the Documents download buttons (no browser visual
  preview was run here); layout/CSP remain unchanged in structure.
- Opening the generated Word files in Microsoft Word and the PDFs in a desktop PDF viewer (rendered
  page images and DOCX XML/ZIP integrity were checked here).
- Local calendar persistence across restarts uses the existing SQLite store (unit-tested with the
  test store; no manual restart check).
