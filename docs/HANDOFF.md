# ZIMBA handoff for the next AI model

Read this first. It is the full state of the project so work can continue without the
original conversation.

## Goal
Build ZIMBA, a secure voice-enabled personal PC assistant, from the user's requirements
guide (`ZIMBA_Professional_Requirements_and_Development_Guide.md`, 55 sections).
Target OS Windows 10/11, Python 3.12+, FastAPI backend. The user wants it built the way a
senior software-engineering professor would: simple, tested, bug-free as far as possible.

## Standing user preferences (follow these)
- UI/UX: use motion (animated) icons, never plain icons or emojis.
- UI/UX: no purple and no purple gradients.
- No AI-template tells: no blurry glow backgrounds, no lorem ipsum, no identical 3x3 icon
  card grids, no icon next to every button, no over-animation.
- Include: empty/loading/error/overflow states, strict type scale, generous whitespace,
  thin high-contrast borders, visible focus rings, keyboard navigation.
- When Claude usage nears 85%, write an MD file like this one so another model can continue.

## Architecture (implemented)
```
frontend (static HTML/CSS/JS, served by FastAPI)
  -> /api/chat -> Orchestrator (app/ai/orchestrator.py)
       -> AIProvider (app/ai/providers.py: openai, anthropic, ollama, offline RuleProvider,
          FallbackProvider with retry)
       -> ToolManager (app/tools/manager.py): schema validation -> permission level ->
          confirmation (level 3) -> handler -> audit
       -> Store (app/memory/store.py, SQLite)
```
Protocol between orchestrator and any provider: the model returns ONE JSON object
`{"reply": str, "tool_call": null | {"name": str, "arguments": {...}}}`. This keeps every
provider interchangeable and avoids provider-specific tool-calling formats.
Tool results go back as role "tool" text labelled "untrusted data"; HTTP providers send it
as user-role text.

## Tools (app/tools/builtin.py)
L0: get_time, get_system_information, list_applications, search_files, read_file, list_memories
L1: open_application, set_reminder, remember, forget_memory
L2: create_folder, create_file (never overwrites, blocks executable extensions)
L3: delete_file (single files only, needs confirmation token via /api/confirm)

## Offline voice (app/audio, scripts/speech_host.ps1)
- ClapDetector (claps.py): pure-Python onset detector; rejects speech (gradual rise, no quick decay),
  steady noise, single claps, and 3+ claps. Tuned with ZIMBA_CLAP_LEVEL; calibrate.py measures a mic.
- SpeechHost (host.py) runs speech_host.ps1: Windows SAPI recognition + synthesis, JSON lines over
  stdout, commands over stdin (MODE wake|command|off, SAY <base64>, STOP, QUIT).
- VoiceService (voice.py): one worker thread owns all state. asleep -> wake (clap/voice/button) ->
  "Yes?" -> command listening -> heard -> page chats -> reply spoken -> follow-up listening -> sleep.
- EventHub (hub.py) + /api/voice/events long-poll feed the page; the page replays the last 20 s on
  load so a wake that launched the browser is not lost. Voice never confirms Level 3 actions.
- Mic is opened only by the backend; "Microphone off" (/api/voice/listening) closes it.

## Security decisions worth keeping
- PathPolicy resolves symlinks, rejects system dirs/filesystem roots as safe dirs.
- Apps launch from a registry (data/apps.json + Windows defaults), list argv, no shell.
- API: X-Zimba-Token header, TrustedHostMiddleware, rate limit, CSP, docs endpoints disabled.
  The index page injects the token; no inline scripts or styles (CSP forbids them).
- Audit redacts secrets; `remember` refuses passwords/keys.
- File names: create_file/create_folder reject any path part containing ':' or ending in a
  dot/space (Windows rewrites "evil.exe." to "evil.exe"; ':' is an alternate data stream).
  Created-file blocklist also covers .js/.hta/.wsf/.vbe/.jse/.url/.scf/.pif and similar;
  .js stays readable.
- Open decision: after read_file, an injected instruction could still trigger unconfirmed
  create_file/remember/set_reminder. Consider confirming create_file after a read in-turn.
- Open decision: safe dirs may still be broad (e.g. the user folder); README warns, code does not block.

## Status
- 140 pytest tests pass (backend/tests). Run: `cd backend && python -m pytest`.
- Live smoke test done on Linux with headless Chromium: no console errors, no horizontal
  overflow at 1280px and 390px.
- Offline voice (wake by double clap or "Zimba") is built and tested with fakes and a headless
  browser on Linux. NOT verified on Windows, with a real microphone, or with the real SAPI speech
  engine (scripts/speech_host.ps1 has never run). Verify first: clap detection via
  scripts\calibrate.ps1, then wake word recognition ("Zimba" is an out-of-vocabulary word for SAPI).
- NOT verified on Windows or with real cloud API keys or real Windows app launching.

## Not built yet (guide phases)
1. Better offline voice quality: replace SAPI with faster-whisper/Vosk (STT) and Piper (TTS) behind
   the same VoiceService events, and a trained wake word (openWakeWord) for "Zimba". A model could
   not be bundled because the build sandbox could not download one.
2. Phase 4 remainder: close_application, control_volume, take_screenshot, lock computer,
   move/copy/rename files (pywin32, pycaw, pyautogui). Add as new Tool entries with levels.
3. Phase 7: scheduler. Reminders currently deliver by polling /api/notifications every 10s
   while the page is open. Add APScheduler or Windows toast for background delivery.
4. Phase 8: Playwright browser automation (open_website, read page) with confirmation for
   sensitive actions and strict untrusted-content handling.
5. Phase 9: richer agent planning; vector memory (Chroma/FAISS); privacy filter before cloud
   calls; PostgreSQL option; Gemini provider; streaming responses; React+TypeScript
   frontend (the guide recommends it; current UI is dependency-free static files).
6. Guide tables not yet created: users, tasks, tools, permissions, settings.
7. Packaging: Windows installer or autostart script.

## Rules for continuing
- Add every new capability as a Tool with a pydantic args model, a PermissionLevel, and tests.
- Never add shell=True or let model text become a path to an executable.
- Keep tests green before and after each change; add a security test for each new tool.
- Keep UI free of purple, emojis and plain icons; use animated SVG icons sparingly.


## Update 10 Dec 2026: Home Screen frontend (rev 1.2)
- `frontend/` is now the orb home screen design wired to the same API. Backend untouched. Rollback: `_original_backup/frontend_v1.1/`.
- The page must stay CSP-clean: no inline script/style, no external fonts, no innerHTML for model text.
- `frontend/app.js` has one `view()` function that maps backend state (online, busy, speaking, awake, mic) to orb state,
  label and caption. Change states there, not in event handlers.
- Level 3 confirmations are a card under the caption; the drawer holds ledger and history.
- Browser-tested against a stand-in server (48 checks). Real Windows mic and SAPI are still unverified.


## Update 23 Dec 2026: Reinvention (PDF pages 11-15 + 3 images)

Full details and requirement mapping are in `docs/CHANGES.md`; the e-GA-format SRS is `docs/ZIMBA_SRS.md`.
Summary for continuing work:

- **Start:** double-click `start.bat` (runs `scripts/start.ps1`: setup on first run, starts the
  server, opens the page). `scripts/run.ps1` still runs the server only (used by autostart).
- **Wake:** 3 claps by default (`clap_count`, `ClapDetector(clap_count=...)`, calibrate.py updated)
  or the wake word; greeting is `settings.wake_greeting` = "Welcome Sir". Male SAPI voice is
  preferred (`ZIMBA_VOICE_GENDER`, `-VoiceGender` in speech_host.ps1; browser fallback prefers
  male local names).
- **Mute:** `VoiceService.muted`, `"muted"` queue command, `POST /api/voice/muted`, tool
  `set_voice_muted` (mute/unmute words in rules.py). Say/unmute; listening still works when muted.
- **Hearing stream:** speech_host.ps1 emits `{"type":"hearing","text":...}` for intermediate
  recognitions; VoiceService publishes `hearing` only while awake and not speaking; the page
  writes streamed words into the command box and leaves the final `heard` text there for
  correction (no auto-send).
- **Confirmations:** `PendingAction.level` + `.voice_confirm` (`voice_confirm = level < 3`).
  The manager asks for level >= `confirm_level` (default 2) or level 3, phrased "Sir, can I ...?".
  Orchestrator intercepts `"so"` (level 2 only, latest pending) and cancel words before the
  provider. Level 3 `"so"` returns `LEVEL_3_VOICE_REFUSAL` and keeps the token pending.
  Confirmation payload includes `tool`; the page resolves a card when chat `tool_events` carry
  the same tool. `create_folder`/`create_file` prechecks now reject bad names / blocked suffixes
  before a confirmation is requested.
- **New tools** (`app/tools/registry.py`): web.py (`web_search` DuckDuckGo Lite, `web_fetch`,
  SSRF guard blocks non-global IPs on every hop), windows.py (`open_windows_setting` allowlist,
  `open_website` http/https only, rejects scheme-like input and bad ports), files.py
  (`list_directory` L0; `move_path`/`copy_path`/`rename_path`/`organize_folder` L2, no overwrite,
  no symlinks, blocked extensions), processes.py (`list_running_apps` L0; `close_application` L2,
  protected Windows processes and ZIMBA itself refused), calendar.py (local events in SQLite via
  `store.add_event`/`list_events`), email.py (`draft_email` opens mailto draft, never sends),
  shell.py (`run_shell` L3, fixed exe argv, `shell=False`, timeout + `_kill_tree`),
  control.py (`set_voice_muted`). `apps.py` scans Windows defaults, Start Menu/Desktop `.lnk`
  and Uninstall registry DisplayIcon, with aliases/prefix matching (`ZIMBA_SCAN_APPS`).
- **Battery:** `app/services/battery.py` `BatteryWatcher` (injectable sensor, one `battery` event
  per low cycle below 10%, resets when charging/above threshold, `spoken` flag, keeps active
  reminder message in `latest`). `GET /api/battery`. Frontend shows banner + message + speaks if
  backend did not.
- **Rules:** HELP_REPLY rewritten; intents for mute, web search, Windows settings, shell,
  running/close apps, list/move/copy/rename/organize files, calendar add/list (date/time parsing),
  draft email, open website. `""` -> "Welcome Sir".
- **Tests:** 301 collected, 297 pass, 4 skipped (`cd backend && ..\.venv\Scripts\python.exe -m pytest`).
  New files: test_web, test_shell, test_windows_tools, test_files_tools, test_processes,
  test_calendar, test_battery; extended test_ai, test_api, test_voice, test_tools, test_claps.
- **Bugs fixed during tests:** `_destination_problem` in files.py had the folder-into-itself check
  reversed (`source in destination.parents`); `normalise_web_url` accepted `javascript:` after
  prefixing `https://` and did not validate ports; `/api/battery` dropped the active reminder
  message on later polls.
- **Not yet verified:** real Windows microphone + SAPI male voice, real `hearing` streaming from
  SAPI, real battery sensor, real app scanning on a full desktop, real PowerShell/cmd execution
  through the UI, and the updated page in a real browser. Tests mock all OS/network calls.
- **Out of scope:** PDF pages 1-10 are corrections for a separate giveaway website (Mumangi /
  Kingdom), not part of ZIMBA.
