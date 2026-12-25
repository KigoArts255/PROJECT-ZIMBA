# ZIMBA SYSTEM REQUIREMENT SPECIFICATIONS

| THE UNITED REPUBLIC OF TANZANIA |
|:---:|
| [Insert Institution Logo] / [Insert Institution's Name] |
| Document Title |
| **ZIMBA** |
| **SYSTEM REQUIREMENT SPECIFICATIONS** |

**Document No.:** ZIMBA/SRS/001  **Version:** 1.0  **Date:** 23 December 2026

> This document follows the e-GA Tanzania System Requirement Specifications (SRS) template
> (eGA/EXT/SAM/011). Items shown in square brackets (for example, the institution name, logo and
> signatories) are to be completed by the institution before formal approval. The requirements
> describe the ZIMBA desktop assistant as implemented on 23 December 2026, including the
> reinvention requests in `uploads/zimba_corrections for reinventions.pdf` (pages 11–15) and the
> three attached reference images.

## Approval

| Name | Title | Signature | Date |
|---|---|---|---|
| [Name] | [Title e.g. Project Sponsor / CEO] | [Signature] | [Date] |
| [Name] | [Title e.g. Project Manager] | [Signature] | [Date] |
| [Name] | [Title e.g. System Owner / User Representative] | [Signature] | [Date] |

## Document Control

| Version | Date | Comment | Author(s) |
|---|---|---|---|
| 1.0 | 23 December 2026 | Initial issue — ZIMBA reinvention requirements (wake greeting, 3 claps, app scanning, web access, local PC control, level 2 "so" confirmation, level 3 PowerShell/cmd, male voice, hearing stream, mute, battery reminder, one-step start) | ZIMBA Project Team |

## ACRONYMS

| Acronym | Description |
|---|---|
| AI | Artificial Intelligence |
| API | Application Programming Interface |
| cmd | Windows Command Prompt |
| CSP | Content Security Policy |
| e-GA | e-Government Authority (United Republic of Tanzania) |
| FR | Functional Requirement |
| HTTP / HTTPS | Hypertext Transfer Protocol / Hypertext Transfer Protocol Secure |
| JSON | JavaScript Object Notation |
| L0 / L1 / L2 / L3 | ZIMBA permission levels: 0 read-only, 1 ordinary action, 2 confirmation required, 3 highest risk (click-only confirmation) |
| LLM | Large Language Model |
| NFR | Non-Functional Requirement |
| OS | Operating System |
| REST | Representational State Transfer |
| SAPI | Microsoft Speech Application Programming Interface |
| SQLite | Embedded relational database engine |
| SRS | System Requirement Specifications |
| SSRF | Server-Side Request Forgery |
| UI | User Interface |
| URI / URL | Uniform Resource Identifier / Uniform Resource Locator |
| UX | User Experience |

# INTRODUCTION

## Overview

ZIMBA is a locally hosted desktop assistant for Windows 10/11. It combines a browser-based chat
interface, an optional fully offline voice interface (wake word or claps, speech recognition and
spoken replies through the Windows SAPI engine) and a set of permission-controlled tools that act
on the user's PC. ZIMBA can open installed applications, work with files inside safe folders,
open supported Windows Settings pages, open web addresses, search the web, draft email, keep a
local calendar, and run PowerShell or Command Prompt tasks at the highest permission level.

ZIMBA is owned and operated by the user on their own computer. This document is prepared for the
ZIMBA project under `[Insert Institution's Name]` and follows the e-GA Tanzania SRS format. The
goals of the system are to reduce the time spent on routine desktop tasks, provide a hands-free
interface with explicit consent before risky actions, and keep the user's data and control on the
local machine.

## Purpose

The purpose of this document is to define all functional, non-functional and performance
requirements for **ZIMBA**. It serves as the formal agreement between the users and the
development team, ensuring a clear, consistent and shared understanding of the system's intended
operations and capabilities. It is the authoritative reference for design, testing and acceptance
of the reinvention release dated 23 December 2026.

## Rationale

This document establishes a formal reference point for all required functions and capabilities of
the product. It is necessary for effective scope management, risk reduction and the resolution of
potential ambiguities or conflicts prior to design or change. It also serves as the authoritative
input for the Software Design Document (SDD) and provides the definitive criteria for system
testing and formal acceptance upon implementation. A precise specification is especially important
for ZIMBA because some functions can change or delete files or run shell commands, and their
safety depends on clearly stated permission levels, confirmation rules and boundaries.

## Scope

This document defines the functionalities, constraints and performance requirements of ZIMBA. The
system provides a unified local desktop assistant that:

- wakes on a wake word or three claps and greets the user with **"Welcome Sir"**;
- accepts typed and spoken commands, streaming recognized words to the screen for correction;
- scans installed Windows applications and opens a requested application by name;
- accesses the internet for web search and public page reading when an AI model is configured;
- interacts locally with the PC: launching and managing applications, listing and managing files
  and folders inside safe folders, searching the computer, opening supported Windows Settings
  pages, opening safe web addresses in the default browser, recording and listing calendar events,
  drafting email in the default mail client, and organizing information;
- asks **"Sir, can I …?"** before level 2 actions and accepts **"so"** as confirmation;
- runs PowerShell or Command Prompt tasks at level 3 with page-click-only confirmation;
- stops spoken replies on the **"mute"** keyword and prefers a male voice;
- reminds the user to plug in the charger when the battery is below 10%;
- starts with one double-click (`start.bat`).

**Out of scope:** pages 1–10 of the source PDF are corrections for a separate giveaway website
(Mumangi / Kingdom) and are not part of ZIMBA. Also out of scope are cloud-hosted multi-user
deployment, full browser automation, automatic email sending, synchronizing with external
calendar services, toggling arbitrary Windows registry settings, a Windows installer, and
replacing the built-in Windows speech engine with a cloud or Whisper/Piper model.

## Intended Audience

The intended audiences include, but are not limited to: the Project Sponsor and Project Steering
Committee; the system owner and primary user; System Designers and System Architects; System
Developers; System Security Experts; Quality Assurance Specialists; Hardware and Network
Specialists; Subject Matter Experts; and support staff who install or maintain ZIMBA on a
Windows PC.

## References

- Government of the United Republic of Tanzania, e-Government Authority (e-GA), *System Requirement Specifications (SRS) Template*, Document No. eGA/EXT/SAM/011, Version 1.1, November 2025.
- e-Government Authority, *e-Government Security Architecture – Standards and Technical Guidelines*, e-GA/EXT/ISA/001.
- Government of the United Republic of Tanzania, *e-Government Act*, No. 10 of 2019.
- Government of the United Republic of Tanzania, *Personal Data Protection Act*, 2022.
- IEEE Software Engineering Standards Committee, *IEEE Std 830-1998 — Recommended Practice for Software Requirements Specifications*, 20 October 1998.
- ZIMBA Project, *ZIMBA Project Reinvention* (source requirements), `uploads/zimba_corrections for reinventions.pdf`, pages 11–15, and reference images `uploads/image.png`, `uploads/image.webp`, `uploads/image-2.webp`.
- ZIMBA Project, *ZIMBA Reinvention — Change Log*, `docs/CHANGES.md`, 23 December 2026.
- ZIMBA Project, *README*, `README.md` (quick start, capability table, security model, voice usage).
- ZIMBA Project, *Handoff Notes*, `docs/HANDOFF.md`, and *Re-engineering Change Log*, `docs/REENGINEERING_CHANGELOG.md`.

# Overall Description

This section provides a high-level overview of the proposed system, describing its context,
functionality, user environment and design constraints. It gives stakeholders and developers a
clear understanding of ZIMBA's intended operation, major features, target users and how it fits
within the user's existing Windows environment.

## Product Overview

ZIMBA is a new local capability rather than a replacement for an existing institutional system.
It runs as a small Python web service on the user's Windows PC, bound to the loopback address
`127.0.0.1`, with a static browser page as the chat and control interface. The service is the
single point of control: every typed or spoken command passes through an orchestrator, which
applies local rules first and may then ask an AI provider (OpenAI, Anthropic or a local Ollama
model) to choose among registered tools. Tool calls are schema-validated, audited and permission
checked. Read-only and ordinary actions (levels 0 and 1) run directly; level 2 actions ask for
permission first; level 3 actions require a click on the page and are never approved by voice.

Voice is optional and offline. A small PowerShell speech host uses the speech engine built into
Windows for wake-word recognition, dictation and spoken output, while a clap detector reads the
raw microphone signal to wake ZIMBA after three claps. A background battery watcher uses the
operating system's battery sensor. All application data (audit trail, memories, calendar events,
API token) stays on the local machine.

**Figure 1 — Logical architecture**

```text
+--------------------- Browser UI (static page, CSP-clean) ---------------------+
|  chat  |  streamed hearing words / editable input  |  confirmation cards   |
|  voice status & mute button  |  battery banner  |  ledger / history       |
+------------------------------------+------------------------------------------+
                                     | HTTP/JSON on 127.0.0.1 (token protected)
+------------------------------------v------------------------------------------+
|  Local ZIMBA service (FastAPI)                                                |
|  Orchestrator: offline rules -> optional AI provider -> tool calls            |
|  Tool Manager: schema validation, permission levels, confirmation tokens,     |
|                audit trail                                                    |
+------+---------------------+--------------------+----------------------+------+
       |                     |                    |                      |
  Voice Service        Battery Watcher      SQLite store          Tool groups
  (wake, clap count,   (psutil sensor,      (audit, memories,     web, shell,
   mute, hearing)       low-battery rule)    events, token)        windows, files,
       |                                                           processes,
  Speech host (PowerShell + Windows SAPI)                          calendar, email,
  and microphone (clap detector)                                   control, builtin
       |                                                                |
  Windows OS: apps, settings, default browser/mail, filesystem, shell, processes
       |
  Internet (optional): DuckDuckGo Lite, AI provider endpoints (HTTPS)
```

## Current Practices

The baseline is manual and semi-automated desktop work. A user manages applications, files,
settings, calendar, email drafts and web lookups by hand through separate Windows interfaces.
Simple actions require several steps (finding the right shortcut, navigating folders, opening
Settings, switching to a browser or mail client), and command-line tasks require opening a
terminal and knowing the exact command. Voice assistants already available on the market are
mostly cloud-based, require a continuous internet connection and an account, and generally do
not confine file access, ask for consent before local changes, or provide a click-only safeguard
for shell commands. The limitations that motivate ZIMBA are therefore: repetitive manual steps,
lack of a single voice-and-chat control point for the local PC, privacy concerns with cloud
assistants, and risk when powerful actions (delete, shell) are exposed without explicit consent.

## Product Objectives

1. Provide a responsive, hands-free assistant that wakes on a wake word or three claps and greets the user with "Welcome Sir".
2. Automate common desktop requests: opening installed applications, managing files within safe folders, opening supported settings and web pages, and searching the web.
3. Apply defence in depth: tiered permissions, confirmation before risky actions, a click-only rule for level 3, path confinement, SSRF protection and audit logging.
4. Keep the user in control of what is heard and typed: stream recognized words for correction and never auto-send the final transcript.
5. Respect privacy by default: offline operation for voice and built-in commands, local data storage, no audio recording, and secrets kept only in `.env`.
6. Provide a simple installation and startup experience (`start.bat`) and clear configuration through a documented `.env` file.
7. Be verifiable: every requirement maps to implemented code and automated tests, with unverified hardware items explicitly listed.

## Expected Benefits

- **Time savings:** fewer clicks and window switches for routine tasks such as opening apps, searching files, opening settings and drafting email.
- **Safer automation:** level 2 actions require an explicit "Sir, can I …?" question; level 3 actions (delete, PowerShell/cmd) can only be confirmed by clicking Confirm, so background speech cannot approve them.
- **Privacy and local control:** voice uses the Windows speech engine offline, audio is never saved, files are confined to safe folders, and audit data stays in local SQLite.
- **Accessibility:** voice output and live transcription make the assistant usable for users who prefer speaking over typing, and the editable transcript allows correction before sending.
- **Awareness:** a single reminder is raised when the laptop battery drops below 10% and the charger is not connected.
- **Extensibility:** tools are registered, schema-validated and level-tagged, so new capabilities can be added without reworking the orchestrator or UI.
- **Reliability and transparency:** network failures, denied permissions, unknown apps and invalid settings return clear messages; all tool use is recorded in the audit trail.

## Product Scope

**In scope (delivered):**

- Wake by wake word or three claps, greeting "Welcome Sir", interruption while speaking, opening the page on wake.
- Live recognized-word streaming into the editable command box; final words stay for correction and are not sent until the user presses Send or Enter.
- "Mute" / "unmute" by keyword, page Voice button and API; male voice preference for offline SAPI and browser speech.
- Application registry scanning (Windows defaults, Start Menu/Desktop shortcuts, installed-application registry entries, `data/apps.json`), opening applications, listing running applications and closing them after confirmation.
- Web search through DuckDuckGo Lite and public page reading for the AI model, with redirect-by-redirect address validation.
- Opening supported Windows Settings pages from an allowlist; opening http/https web addresses in the default browser.
- File and folder work inside `ZIMBA_SAFE_DIRS`: list, search, read, create, move, copy, rename, organize by type and delete (level 3).
- PowerShell / Command Prompt execution as a level 3 tool with fixed executables, a single argv element, `shell=False`, a timeout, process-tree termination and an output cap.
- Permission levels 0–3, level 2 question and "so" confirmation (latest pending action only), cancel words, and click-only level 3 confirmation.
- Local calendar events (add, list upcoming) and reminders/memories.
- Email draft creation in the default mail client via `mailto:` (never sent automatically).
- Battery monitoring with a one-time reminder per low-battery cycle below the configured threshold (default 10%).
- One-step start via `start.bat`; optional sign-in autostart; calibration script for claps.
- Documentation: README, `docs/CHANGES.md`, this SRS and handoff notes.

**Out of scope:** anything in pages 1–10 of the source PDF (separate giveaway website); remote or
multi-user access; full browser automation (clicking or filling third-party sites); sending
email; external calendar/contact sync; arbitrary registry editing; bundled speech models; native
Windows installer; and mobile clients.

## Product Functions

The envisioned ZIMBA will provide the following major functions:

| S/N | Module | Functionalities |
|---:|---|---|
| 1 | Wake Word & Voice Interaction (VOC) | Wake word or 3-clap wake; "Welcome Sir" greeting; command and follow-up window; live recognized-word streaming into an editable input; mute/unmute keyword; male voice preference |
| 2 | Application Scanning & Management (APP) | Scan Windows defaults, Start Menu/Desktop shortcuts and installed-app registry entries; open any registered app by name; list running apps; close an app after confirmation |
| 3 | Web & Internet Access (WEB) | Web search (DuckDuckGo Lite); read a public page for the AI model; open a web address in the default browser; offline/AI mode reporting |
| 4 | Local PC Control (PC) | Open supported Windows Settings pages from an allowlist; report system information and current time; support browser-assisted tasks through safe web-address opening (WEB-003) and computer search (FS-001) |
| 5 | File & Folder Management (FS) | List, search and read inside safe folders; create folder/file; move, copy, rename; organize a folder by file type; delete (level 3) |
| 6 | Shell Execution (SHL) | Run PowerShell or Command Prompt tasks at level 3; single argv, no shell, timeout, output cap, click-only confirmation |
| 7 | Permission & Confirmation (PRM) | Permission levels 0–3; "Sir, can I …?" question before level 2; "so" confirmation; cancel; click-only level 3; single-use expiring tokens; audit |
| 8 | Calendar, Reminders & Memory (CAL) | Add and list local calendar events; set reminders; remember/forget/list explicit memories while refusing secrets |
| 9 | Email & Communication (MAIL) | Create an email draft in the default mail client; validate and encode address, subject and body; never send automatically |
| 10 | Battery Monitoring (BAT) | Poll the battery; remind once per low cycle to plug in the charger when below the threshold (default 10%) while not charging; expose status |
| 11 | Startup & Operations (OPS) | One-step start (`start.bat`); first-run setup; `.env` creation and validated configuration; open the page when the server answers; optional autostart |

## User Classes and Characteristics

ZIMBA is designed for a single-user Windows PC, with supporting roles for installation and
security review. Each class has distinct responsibilities, access privileges and technical
proficiency. The following user classes have been identified:

| User Type | User Characteristics |
|---|---|
| Primary User / System Owner ("Sir") | Single local operator of the PC and the assistant. Has full use of all permitted levels. Issues typed or spoken commands, answers the level 2 question with "so" (or clicks Confirm), and must personally click Confirm for level 3 actions. Expects clear, polite feedback and remains responsible for the security of the Windows account and physical device. **Critical to satisfy.** |
| System Administrator / Installer | Installs Python and project dependencies, runs `setup.bat`/`setup.ps1` or `start.bat`, edits `backend\.env`, sets `ZIMBA_SAFE_DIRS`, manages the API token, configures sign-in autostart and Windows microphone permissions, and may disable app scanning, voice, battery watching or lower the maximum permission level. Needs technical proficiency in Windows administration. **Critical to satisfy** for deployment. |
| Maintainer / Developer | Extends ZIMBA with new tools or intents, runs the pytest suite and frontend syntax checks, and must respect tool schema, permission levels, path confinement and CSP rules. High technical proficiency. |
| Security Reviewer / Auditor | Reviews the permission model, confirmation rules, audit trail, CSP headers, SSRF controls, network exposure and test evidence. Read-only interest in records; does not issue commands. **Critical to satisfy** for assurance and compliance. |
| ICT Support (institution) | Provides the Windows device and network environment, manages endpoint security and microphone/application policies, and handles backups or incident response where institutional policy applies. |
| Background speaker / other person nearby (not a user) | Not an authorised user. Speech from a TV, colleague or recording must not be able to approve level 3 actions; voice "so" is limited to the latest pending level 2 action, and other speech is treated as untrusted input. |

## Assumption and Dependencies

The implementation of ZIMBA considered the following assumptions and dependencies:

**Assumptions**

1. ZIMBA runs on the user's own Windows 10 or Windows 11 PC, under the user's Windows account, with a working microphone and speaker or headphone output for voice features.
2. The user has granted Windows microphone access to desktop applications and keeps the device physically secure while ZIMBA is running.
3. The primary user is the sole authorised operator of the local session; ZIMBA is not a multi-user or remote-access service.
4. Internet access is available and permitted when web search, page reading or a cloud AI provider is used. Built-in commands work without internet.
5. At least one Windows SAPI voice is installed; a male voice is used when available, otherwise ZIMBA falls back to the default installed voice.
6. Laptop hardware exposes a battery sensor through the operating system. On desktops without a battery, the battery reminder is simply unavailable and causes no error.
7. The PC clock and time zone are correct, so calendar date and time handling (including "time only in the past rolls to tomorrow") behaves as intended.
8. Start Menu, Desktop shortcuts and the uninstall registry entries are readable by the user, and installed applications can be launched under that account.
9. The user has the rights needed to run the Windows Settings pages, default browser, default mail client and any PowerShell/cmd commands they request.
10. The institution's security policies permit a locally hosted assistant that opens applications and runs user-approved shell commands on the user's own device.

**Dependencies**

1. Python 3.12 or later (tested with Python 3.14 on Windows) and a virtual environment created by `scripts\setup.ps1`.
2. Python packages declared by the project: FastAPI and Uvicorn (local HTTP service), Pydantic (schema validation), httpx (outbound HTTPS), psutil (processes and battery), python-dotenv (`.env` loading), plus the standard library (SQLite, subprocess, hmac, secrets).
3. Windows PowerShell 5.1 or later and `cmd.exe` (shell host, speech host and startup scripts). Because Windows blocks unsigned scripts by default, the `.bat` launchers and `-ExecutionPolicy Bypass` invocations are used.
4. Windows SAPI speech recognition and text-to-speech voices; default browser (Chrome or Edge recommended); default `mailto:` handler for email drafts.
5. DuckDuckGo Lite (`https://lite.duckduckgo.com/lite/`) as the web search source. If its page markup changes, search may return no results, which is reported to the user.
6. An optional AI provider: OpenAI, Anthropic or a local Ollama server. AI is required for open-ended conversation and for model-chosen `web_fetch`; without it ZIMBA runs in offline rule mode.
7. The local SQLite database at `data\zimba.db` (audit, memories, reminders, calendar events) and local directories `data\` and `logs\`.
8. A current browser that enforces Content-Security-Policy headers (Chrome or Edge).

## Design and Implementation Constraints

- **Regulatory and policy:** ZIMBA shall comply with the e-Government Security Architecture – Standards and Technical Guidelines (e-GA/EXT/ISA/001) and the Personal Data Protection Act, 2022. Personal data is processed locally, only for the user's own requests, and is not transmitted to third parties except as required for a user-requested web search or AI provider call.
- **Local-only network exposure:** the service binds to `127.0.0.1` by default, rejects unexpected `Host` headers, and requires the per-install API token in the `X-ZIMBA-Token` request header on every API route except `/api/health`. Only loopback access is supported; remote access is out of scope.
- **Windows-first design:** application scanning uses Windows Start Menu/Desktop shortcuts and the uninstall registry; settings use `ms-settings:` URIs; voice uses Windows SAPI; shell uses `powershell.exe` and `cmd.exe`.
- **Permission levels:** every tool is assigned a level from 0 (read-only) to 3 (highest risk). The behaviour is fixed as follows:

| Level | Meaning | Examples | Confirmation rule |
|---:|---|---|---|
| 0 | Read-only / information | time, system information, search/read/list files, list apps, list running apps, list events, list memories | None |
| 1 | Ordinary action with limited risk | open app, open Windows setting, open web address, web search/fetch, mute/unmute, reminder, remember, add calendar event, draft email | None |
| 2 | Change requiring explicit permission | create folder/file, move, copy, rename, organize folder, close application | ZIMBA asks "Sir, can I …?"; user clicks Confirm or replies/types "so" |
| 3 | High-risk / irreversible or powerful | delete file, run PowerShell or Command Prompt | Page Confirm button only; voice "so" is refused and the token stays pending |

`ZIMBA_CONFIRM_FROM_LEVEL` (2 or 3, default 2) may raise the threshold at which the level 2 question is asked; level 3 always requires page confirmation. `ZIMBA_MAX_PERMISSION_LEVEL` (0–3, default 3) caps the highest level that may be run. A level 2 "so" approves only the most recent pending action.
- **No shell string construction:** tools never use `shell=True` with model- or user-supplied text. `run_shell` uses the fixed executables `powershell.exe` or `cmd.exe` with the command as one argv element; applications launch from the registry with an argument list; shell-like settings and web links are rejected if they are not plain web URLs.
- **Path confinement:** all file tools resolve paths (including `..` and symbolic links) and refuse any target outside `ZIMBA_SAFE_DIRS` (default `Documents\ZIMBA`). Moves, copies and renames never overwrite; blocked executable/script extensions are refused; folders cannot be moved or copied into themselves; symbolic links are not created, moved or copied; top-level safe folders cannot be renamed, moved or deleted.
- **Data validation:** every tool argument is a Pydantic model with `extra="forbid"`; malformed requests, unknown tools and unexpected fields are rejected. Configuration is validated at startup and fails fast with a clear `ConfigError`.
- **Web safety:** `web_fetch` and `web_search` accept only `http`/`https`; credentials in URLs are refused; the host must resolve to global (public) IP addresses on every redirect hop, blocking loopback, private, link-local and reserved ranges. Fetched content is treated as untrusted data.
- **Untrusted content:** tool output, file contents, web pages and remembered text are labelled as untrusted data when passed to the AI model; the model cannot elevate permissions or approve its own actions.
- **Frontend constraints:** the page must be CSP-clean: scripts and styles loaded only from the same origin (`script-src 'self'`, `style-src 'self'`), no inline scripts or inline style attributes, no external assets, and all dynamic text written with `textContent` (never `innerHTML`). The design avoids purple and emojis. Static files are served with `Cache-Control: no-store`.
- **Offline baseline:** built-in rules, clap detection, SAPI voice, file tools, app launching, settings, shell and battery monitoring work without an AI provider or internet. Network features degrade with clear messages.
- **No automatic external side effects:** email is opened as a draft only; Windows settings are opened, not silently toggled; web pages are opened in the default browser and are subject to the browser's own protections.
- **Technology stack:** Python 3.12+ (FastAPI, Uvicorn, Pydantic, httpx, psutil, SQLite), vanilla HTML/CSS/JavaScript frontend, PowerShell 5.1+ scripts, Windows SAPI. No frontend framework, bundler or external CDN is used.
- **Platform and execution policy:** setup and start scripts are PowerShell `.ps1` files invoked by `.bat` wrappers so that a double-click works under the default Windows execution policy.

## Operating Environment

### Hardware Platform

- **Computer:** standard Windows desktop PC or laptop with an x64 processor. Minimum practical configuration: dual-core 2 GHz or better, 8 GB RAM recommended (4 GB minimum), and about 1 GB free disk space for Python, dependencies, logs and data.
- **Audio:** built-in or external microphone (the clap detector reads the raw signal and SAPI performs recognition); speakers or headphones for spoken replies. Voice features are optional; without audio devices, typed commands still work.
- **Battery:** laptop battery sensor exposed through Windows (read via `psutil.sensors_battery()`); not applicable to desktops.
- **Network:** network adapter for web search, page reading and cloud AI providers; internet is optional for offline operation.
- **Display:** any Windows-compatible display; the browser page adapts from phone width to desktop width, although the product is intended for desktop use.
- **Other:** standard keyboard and mouse or touchpad; the page is also usable with touch.

### Software Platform

ZIMBA runs entirely on the user's PC as a local service plus a static web page. It does not require
a database server, application server or cloud account.

| Component | Requirement | Purpose |
|---|---|---|
| Operating system | Windows 10 or Windows 11 (64-bit) | Application scanning, `ms-settings:`, `mailto:`, SAPI, PowerShell, shortcut launching |
| Python | 3.12 or later, in `.venv` created by setup | Runs the local FastAPI service, orchestrator, tools and voice/battery services |
| Local HTTP service | FastAPI + Uvicorn on `127.0.0.1:8000` (configurable by `ZIMBA_PORT`) | Serves the page and JSON API; long-poll voice events |
| Browser | Current Chrome or Edge (any browser enforcing CSP) | Chat interface, confirmation cards, streaming transcript, battery banner |
| SAPI / speech host | Windows built-in speech recognition and TTS voices; PowerShell 5.1+ | Offline wake word, dictation ("hearing" stream) and spoken replies in a preferred male voice |
| Data store | SQLite file at `data\zimba.db`; `data\apps.json`; `logs\` | Audit trail, memories, reminders, calendar events, app overrides, logs |
| Windows shell | PowerShell 5.1+ and `cmd.exe` | Level 3 shell tool and launcher scripts |
| Web search source | DuckDuckGo Lite over HTTPS | `web_search` results |
| AI provider (optional) | OpenAI, Anthropic, or local Ollama via `AI_PROVIDER`, `AI_API_KEY`, `AI_MODEL`, `AI_BASE_URL` | Open conversation and model-chosen tool calls; offline rules work without it |
| External protocols | HTTPS/TLS for outbound web and AI calls; `http://127.0.0.1` for the local UI | Secure external communication and loopback-only local API |

Data and messages exchanged: the browser sends chat messages, confirmation decisions, voice
control requests and event polls as JSON, and receives replies, confirmation requests, streamed
hearing text, state changes and battery events. The service sends commands to the speech host as
base64-encoded text over standard input, and receives `ready`, `hearing`, `heard`, `speaking`,
`stopped`, `error` and similar JSON lines over standard output. Outbound HTTPS requests carry
search queries or URLs (web) and conversation context (AI) only when the user uses those
features. Shared data within the process is held in memory (pending confirmations, voice state,
event replay buffer) and in SQLite (persistent records).

## External Interface Requirements

### User Interfaces (UI)

The user interface is a single local web page served at `http://127.0.0.1:<port>/`. It contains a
command input box with Send control, voice and microphone controls, a conversation/caption area,
confirmation cards, quick-command chips, a battery banner, and a drawer holding the ledger, audit
and history. Dynamic content is rendered safely with `textContent`.

| Req.ID | UI Characteristic | Description |
|---|---|---|
| ZIMBA-UI-001 | Clear and simple | The UI shall enable the user to interact with ZIMBA by typing or speaking, with a single command box and visible Send, Voice and Microphone controls, so that a first-time user can find how to issue a command and how to stop or mute voice. |
| ZIMBA-UI-002 | Concise | Labels, status messages and confirmation text shall be short and direct (for example, "Welcome Sir", "Sir, can I …?"), avoiding over-clarification and unnecessary noise. |
| ZIMBA-UI-003 | Consent and transparency | A confirmation card shall state the action and its level (for example, "(level 2)" or "level 3"); level 2 cards shall state that the user can answer "so" aloud or type "so" or click Confirm, while level 3 cards shall state that only a click confirms it, never the voice. |
| ZIMBA-UI-004 | Live listening feedback | While the user is speaking, recognized words shall appear in the command input; the final transcript shall remain in the box for correction and shall not be sent automatically. The page shall indicate that the user should check the words before sending. |
| ZIMBA-UI-005 | Safe rendering and CSP | The UI shall comply with the page Content-Security-Policy: only same-origin scripts and styles, no inline scripts or style attributes, no external assets, no purple styling and no emojis; dynamic text shall be inserted with `textContent`. |
| ZIMBA-UI-006 | Keyboard and focus | The command box shall accept typed input and Enter to send; when a final transcript arrives on a desktop-width screen the box shall be focused for correction; all key controls shall be operable from the keyboard. |
| ZIMBA-UI-007 | Status and awareness | The page shall show voice state (asleep, listening, awake, speaking, muted), the wake hint based on the configured clap count ("Clap N times or say \"Zimba\" to wake me."), and a battery warning banner when the battery is low and not charging. |
| ZIMBA-UI-008 | Error handling and recovery | Errors (network failure, expired confirmation, denied permission, "No web results found", voice not enabled) shall be shown as plain-language messages, and the UI shall return to a usable state without losing the user's typed text. |
| ZIMBA-UI-009 | Responsive layout | The page shall remain usable from phone width to desktop width without horizontal scrolling of primary controls; content shall fill the available width without outer card padding. |
| ZIMBA-UI-010 | Quick commands and history | The page shall provide quick-command chips (for example, "Search the web", "Open settings", "Running apps", "Mute") and a drawer with the ledger, audit entries and history, so common tasks are discoverable and past actions can be reviewed. |

### Hardware Interfaces

- The system shall use the standard Windows microphone input for voice: raw audio at the audio device's supported rate (default 16 kHz mono for the clap detector) and SAPI recognition for wake words and dictation. Audio shall not be written to disk.
- The system shall use the default Windows audio output for spoken replies and shall stop speech on mute, on a stop request, or on a barge-in (wake event during speech).
- The system shall read battery percentage and power-plug state from the operating system's battery sensor at the configured interval (default 30 seconds) and shall treat a missing battery as "not available" without error.
- The system shall use the standard network interface for outbound HTTPS requests and the loopback interface for browser-to-service communication.
- The system shall not require special drivers or dedicated hardware; standard keyboard, display and pointing devices suffice for typed use.

### Software Interfaces

| Interface | Technology / Component | Data and Direction | Purpose |
|---|---|---|---|
| Browser UI ↔ ZIMBA service | HTTP/1.1 JSON over `127.0.0.1`; `X-ZIMBA-Token` header; `/api/chat`, `/api/confirm`, `/api/voice/*`, `/api/battery`, `/api/docs`, `/api/audit`, `/api/memories`, `/api/tools`, `/api/notifications` | Commands, confirmations, voice control, status, events and document downloads | Chat, confirmations, voice control and event delivery; the Documents section downloads the SRS and change log as PDF, Word or Markdown |
| ZIMBA service ↔ speech host | Subprocess standard input/output, line-delimited JSON; `SAY <base64>`, `STOP`, `QUIT`; events `ready`, `hearing`, `heard`, `speaking`, `stopped`, `error` | Text commands and recognition events | Offline wake recognition, dictation streaming, spoken replies |
| ZIMBA service ↔ SQLite | Python `sqlite3` to `data\zimba.db` | Audit entries, memories, reminders, calendar events | Local persistence across restarts |
| ZIMBA service ↔ Windows applications | Start Menu/Desktop `.lnk` shortcuts, uninstall registry `DisplayIcon`, `data\apps.json`, `os.startfile`, argv lists | App metadata and launch requests | Installed-app scanning and opening |
| ZIMBA service ↔ Windows shell | `powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command <cmd>` or `cmd.exe /d /c <cmd>`, argv list with no shell | Approved command text; stdout/stderr | Level 3 PowerShell and Command Prompt tasks |
| ZIMBA service ↔ Windows OS | `ms-settings:` URIs; `mailto:` URIs; `psutil` for processes and battery; filesystem APIs; `webbrowser`/default browser | Settings, mail drafts, process list/termination, battery readings, file operations | Local PC interaction |
| ZIMBA service ↔ DuckDuckGo Lite | HTTPS GET to `https://lite.duckduckgo.com/lite/?q=...`; HTML parsed with httpx | Search query out; result page in | Web search results (title, URL, snippet) |
| ZIMBA service ↔ AI provider | HTTPS JSON to OpenAI, Anthropic or local Ollama (`AI_BASE_URL`) | Conversation and tool results out; assistant text and tool calls in | Open-ended conversation and tool selection when configured |
| ZIMBA service ↔ local filesystem | Python `pathlib` / `os`, confined to `ZIMBA_SAFE_DIRS` | Directory listings, file text, move/copy/rename/delete actions | File and folder management |
| Startup scripts ↔ service | PowerShell launcher, `start.bat`, `.env`, `/api/health`, browser launch | Port, process state, page URL | One-step start, first-run setup, autostart |

All data coming from tools, files, web pages and memories is passed to the AI model as untrusted
data. Data sharing between the frontend and backend uses the JSON API only; shared state within
the service is held in memory or in SQLite and is never exposed to other processes except the
speech host over its standard streams and the configured external HTTPS services.

### Communication Interfaces

- **Local API:** HTTP/1.1 over the loopback interface at `127.0.0.1:<ZIMBA_PORT>` (default 8000). Requests and responses are JSON. Every route except `/api/health` requires the header `X-ZIMBA-Token: <api-token>`; the token is 32 random URL-safe bytes generated on first run (or supplied via `ZIMBA_API_TOKEN`, minimum 16 characters). A missing or wrong token receives HTTP 401. Interactive routes are rate-limited per client (default 60 requests per minute, configurable with `ZIMBA_RATE_LIMIT`) and return HTTP 429 when exceeded. The `Host` header must match the allowed hosts (`127.0.0.1`, `localhost`, `[::1]`, and the port in use; configurable with `ZIMBA_ALLOWED_HOSTS`, wildcard `*` forbidden).
- **Event delivery:** the UI polls `GET /api/voice/events?after=<n>&wait=<seconds>` (long-poll, wait up to 25 s, default 15 s) and receives ordered JSON events (state changes, `hearing`, `heard`, `muted`, `battery`, tool events). A monotonically increasing sequence number (`last`) allows the page to resume without gaps.
- **Security headers:** the page is served with `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'`, `X-Content-Type-Options: nosniff`, and `Cache-Control: no-store, no-cache, must-revalidate, max-age=0` on `/` and `/frontend/`.
- **External HTTPS:** outbound web search, page reading and AI provider calls use HTTPS (TLS) with host certificate verification. The local Ollama option uses `http://127.0.0.1:11434` on the loopback interface only. External requests carry only the user's query/URL (web) or the conversation context (AI) needed for the requested feature.
- **Shell and speech host:** communication uses process standard streams and JSON lines; no network socket is opened for these interfaces. Speech text is base64-encoded (`SAY <base64>`) so arbitrary spoken text cannot inject host protocol commands.
- **Windows protocols:** `ms-settings:` and `mailto:` URIs are passed to Windows as one argument to the default handler; newlines in email addresses/subjects are rejected; web links are restricted to `http`/`https`.
- **Error and status responses:** JSON error bodies (`{"detail": "..."}`) with appropriate HTTP status codes (400/401/404/409/410/422/429/500) are used consistently; unexpected errors return a generic message and are recorded in `logs\errors.log`.

## General Requirements

This section defines the overarching requirements that ZIMBA must satisfy to meet the needs of
the user and the institution. In line with `[Insert Institution's Name]` strategic objectives and
operational standards, the system shall provide the following:

| S/N | Component | Description |
|---:|---|---|
| 1 | Help and guidance | ZIMBA shall answer "help" / "what can you do" with a plain-language list of its capabilities, examples and safety rules, and the page shall provide quick-command chips for common tasks. |
| 2 | Voice interface | ZIMBA shall support optional offline voice interaction on Windows (wake word, three claps, spoken replies, live transcript) and shall keep working for typed commands when voice is disabled or unavailable. |
| 3 | Consent and permissions | ZIMBA shall enforce permission levels 0–3 on every tool, ask permission before level 2 actions, and require a page click before level 3 actions; voice approval shall never be accepted for level 3. |
| 4 | Reminder, notification and alerts | ZIMBA shall provide reminders set by the user, and shall raise one spoken and on-page reminder per low-battery cycle when the battery is below the configured threshold (default 10%) and the charger is not connected. |
| 5 | Data validation | ZIMBA shall validate all inputs, tool arguments and configuration values against required types, ranges, formats and allowlists, and reject unknown fields. |
| 6 | Audit trail | ZIMBA shall record tool calls and outcomes, permission decisions and security-relevant events in a local SQLite audit table with secrets redacted, viewable through `/api/audit`. |
| 7 | Offline operation | Built-in commands, file tools, app opening, settings, shell, battery and offline voice shall work without internet or an AI provider; network-dependent features shall report a clear message when unavailable. |
| 8 | Configuration management | All behaviour shall be configurable through `backend\.env` (documented in `.env.example`) with safe defaults, validated at startup, and reloaded only on restart. |
| 9 | Error handling and recovery | Invalid requests, unavailable services, expired confirmations, missing devices and network failures shall produce clear messages without crashing the service or silently succeeding. |
| 10 | Privacy and data protection | Audio shall not be saved; personal data shall remain local unless the user invokes a network feature; secrets shall live only in `.env` and shall never be logged, shown in the UI, or stored in memory entries. |
| 11 | Logging and diagnostics | ZIMBA shall write operational logs to `logs\` and expose `/api/health` so the user or support staff can verify the service is running and which AI provider is active. |
| 12 | Extensibility and security by design | New tools shall be added through the registered tool groups with schema, level and audit metadata; the architecture shall keep `shell=False`, path confinement, loopback binding and CSP as non-negotiable controls. |

# SYSTEMS REQUIREMENTS SPECIFICATION

This chapter outlines the detailed requirements that define the expected behaviour, performance and
constraints of ZIMBA. It provides a structured and comprehensive specification of what the system
must do (functional requirements), how well it must perform (non-functional requirements) and
which requirements are planned for future implementation (deferred requirements). These
requirements form the foundation for system design, development, testing and validation, ensuring
that all stakeholders share a common understanding of the solution's intended capabilities and
limitations.

Requirement identifiers use the pattern `ZIMBA-<MODULE>-<NNN>` (for example, `ZIMBA-VOC-001`).
Functional requirements are grouped by module and presented in the e-GA table format: Req ID, Req
Name, Description, Actors, Pre-Conditions, Input, Business Rules, Requirements, Normal Flow,
Output, Post-Conditions and Impact on Other Functions. Where "shall" is used, the requirement is
mandatory.

## Functional Requirements

### 1. Wake Word & Voice Interaction (VOC)

#### ZIMBA-VOC-001 — Voice and clap wake with "Welcome Sir" greeting

| Field | Value |
|---|---|
| Req ID | ZIMBA-VOC-001 |
| Req Name | Voice and clap wake with "Welcome Sir" greeting |
| Description | ZIMBA shall wake when the user speaks an enabled wake word or claps the configured number of times (default three), and shall greet the user with the spoken phrase "Welcome Sir" before listening for a command. |
| Actors | Primary User; Voice Service; Clap Detector; Windows Speech Host (SAPI); Browser UI |
| Pre-Conditions | Windows 10/11; ZIMBA service running (started by `start.bat` or autostart); `ZIMBA_VOICE` set to `auto` (default, on for Windows) or `on`; microphone allowed and not switched off in the page; speakers available; for clap wake, `ZIMBA_CLAP_WAKE=on` (default). |
| Input | Wake word from `ZIMBA_WAKE_WORDS` (default `zimba, zimbah, zeemba, simba, zumba`), optionally with the command in the same breath ("Zimba, open notepad"); or a run of claps equal to `ZIMBA_CLAP_COUNT` (default 3, allowed 1–5) at or above `ZIMBA_CLAP_LEVEL` within the clap window. |
| Business Rules | e-GA/EXT/ISA/001 security architecture; greeting = `ZIMBA_WAKE_GREETING` (default "Welcome Sir", 1–80 printable characters on one line); wake confidence = `ZIMBA_WAKE_CONFIDENCE` (default 0.6); speech uses a male voice when available; recognition is offline via Windows SAPI and no audio is stored. |
| Requirements | 1. Detect a configured wake word with confidence at least the configured threshold.<br>2. Detect a run of exactly the configured number of claps; shorter runs shall not wake, and longer runs are spoiled and ignored.<br>3. On wake without a same-breath command, speak the configured greeting ("Welcome Sir") in a male-preferred voice.<br>4. Listen for a command for `ZIMBA_COMMAND_SECONDS` (default 8 s) and stay awake for `ZIMBA_AWAKE_SECONDS` (default 30 s) after the last utterance for follow-up commands.<br>5. If the page is not open, wake shall open it in the default browser.<br>6. A clap run or wake event during speech shall interrupt the speech and return to listening.<br>7. While muted, waking shall still enter command listening but shall not speak the greeting.<br>8. Audio shall not be written to disk. |
| Normal Flow | 1. Voice Service starts the speech host and the clap detector and subscribes to microphone audio.<br>2. The user says "Zimba" or claps three times.<br>3. The detector raises a wake event to the Voice Service.<br>4. Voice Service sets the state to awake and listening, publishes a state event and speaks "Welcome Sir".<br>5. The user speaks a command; words stream to the page and the final text is placed in the command box (ZIMBA-VOC-002).<br>6. The user sends the command; the orchestrator processes it, ZIMBA answers, and listens briefly for a follow-up before sleeping. |
| Output | Spoken greeting "Welcome Sir" (unless muted or a same-breath command is present); wake/state events delivered to the page; the page opened if it was not already open; listening for a command. |
| Post-Conditions | ZIMBA is awake and listening; the command box contains editable recognized text; if no speech occurs within the command and awake windows, ZIMBA returns to sleep. |
| Impact on Other Functions | Feeds the Orchestrator with voice-originated commands (subject to the same permission checks as typed commands); affects voice status (`/api/voice/status`), page state and event ordering; opening the page enables confirmation cards for level 2 and level 3 actions. |

#### ZIMBA-VOC-002 — Live recognized-word streaming into editable input

| Field | Value |
|---|---|
| Req ID | ZIMBA-VOC-002 |
| Req Name | Live recognized-word streaming and editable final transcript |
| Description | While the user is speaking, ZIMBA shall stream the words it recognizes onto the screen so the user can see and correct them; the final recognized words shall populate the editable command input and shall not be sent automatically. |
| Actors | Primary User; Windows Speech Host (SAPI); Voice Service; Browser UI (browser speech fallback) |
| Pre-Conditions | ZIMBA is awake and listening; the page is open and connected to the event long-poll; speech recognition is active in the speech host or the browser fallback. |
| Input | Intermediate recognition results (`SpeechHypothesized` from SAPI; interim results from the browser recognizer) and final recognition results (`heard` / final browser result). |
| Business Rules | e-GA/EXT/ISA/001; `hearing` events shall be forwarded only while ZIMBA is awake, listening and not speaking; the user must review and send the transcript; dynamic text shall be rendered with `textContent` only (CSP). |
| Requirements | 1. The speech host shall emit intermediate recognitions as JSON lines of the form `{"type":"hearing","text":"..."}` and final recognitions as `heard` events.<br>2. The Voice Service shall forward `hearing` events to the page only while awake, listening and not speaking.<br>3. The page shall write streamed words into the command input as they arrive and replace them with the final transcript.<br>4. On a final transcript the page shall keep the text in the input, focus it on desktop-width screens, show the "Check the words" state, and shall not submit the command.<br>5. The command shall be sent only when the user presses Send or Enter, using the text currently in the input. |
| Normal Flow | 1. User is awake and speaks "search the web for weather in Dodoma".<br>2. Intermediate words arrive as `hearing` events and appear progressively in the command box.<br>3. SAPI emits the final `heard` event; the full sentence replaces the partial text in the box.<br>4. The box stays focused and editable; the user corrects any word if needed.<br>5. The user presses Send (or Enter); only then is the message sent to `/api/chat`. |
| Output | Live recognized text in the command input; final transcript retained for editing; "Check the words" indicator. |
| Post-Conditions | The final words remain in the input until the user sends, clears or replaces them; no message is sent without an explicit user action. |
| Impact on Other Functions | Commands reach the Orchestrator only after an explicit send; mute and listening controls continue to work; browser and backend speech sources follow the same no-auto-send rule. |

#### ZIMBA-VOC-003 — Mute and unmute spoken replies

| Field | Value |
|---|---|
| Req ID | ZIMBA-VOC-003 |
| Req Name | Mute and unmute spoken replies |
| Description | ZIMBA shall stop all voice responses when the user says or types the keyword "mute", and shall resume spoken responses on "unmute". The page Voice button and the API shall provide the same control. Listening and clap wake shall keep working while muted so the user can unmute by voice. |
| Actors | Primary User; Orchestrator (offline rules or AI); Tool Manager (`set_voice_muted`, level 1); Voice Service; Browser UI |
| Pre-Conditions | Voice is configured (`ZIMBA_VOICE` auto/on); `ZIMBA_MAX_PERMISSION_LEVEL` is at least 1; for the page or API control, the page is connected with a valid token. |
| Input | Phrases "mute", "be quiet", "unmute"; the page Voice button; `POST /api/voice/muted` with `{"muted": true or false}`; tool call `set_voice_muted(muted=true/false)`. |
| Business Rules | Mute affects spoken output only; recognition and listening continue; muting shall stop current speech and suppress greetings and `say()` output; level 1 action (no confirmation); state lasts until changed or the service restarts; e-GA/EXT/ISA/001. |
| Requirements | 1. `VoiceService.say()` shall be ignored while muted; `set_muted(true)` shall stop any speech in progress.<br>2. While muted, the wake greeting ("Welcome Sir") shall be suppressed.<br>3. The Voice Service shall publish a `muted` state and include `muted` in its status.<br>4. `POST /api/voice/muted` shall return `{"ok": true, "muted": <bool>}`; it shall return HTTP 409 when voice is not enabled and require the API token and rate limit.<br>5. The page Voice button shall toggle the state and its label ("Voice muted") shall reflect `status.muted`; browser speech shall also stop when muted.<br>6. "unmute" shall restore spoken replies immediately. |
| Normal Flow | 1. User says or types "mute".<br>2. Offline rules call `set_voice_muted(muted=true)` at level 1.<br>3. Voice Service stops any current speech, sets muted and publishes the state.<br>4. ZIMBA answers on screen without speaking; subsequent replies are silent.<br>5. User says or types "unmute" (or clicks the Voice button); spoken replies resume and the next reply is spoken. |
| Output | Muted state and confirmation message on screen; silence while muted; state events and status flag. |
| Post-Conditions | Spoken replies are disabled (or re-enabled) until changed again; listening remains active. |
| Impact on Other Functions | Affects all speech from the Voice Service and battery reminder speech (message still shown and published as an event); does not change permissions, tool results or the orchestrator flow. |

#### ZIMBA-VOC-004 — Male voice preference

| Field | Value |
|---|---|
| Req ID | ZIMBA-VOC-004 |
| Req Name | Male voice preference for spoken replies |
| Description | ZIMBA shall prefer a male voice for spoken replies, selecting a male Windows SAPI voice when one is installed and a male voice for the browser speech fallback, without downloading voices or requiring internet access. |
| Actors | Primary User; Speech Host (SAPI); Browser UI; Configuration |
| Pre-Conditions | At least one SAPI voice is installed; `ZIMBA_VOICE_GENDER` is `male` (default), `female` or `any`; voice enabled for SAPI output. |
| Input | `ZIMBA_VOICE_GENDER` setting; the list of installed SAPI voices; spoken reply text. |
| Business Rules | Male is preferred, not required: if no male voice is installed ZIMBA falls back to the default voice and continues normally; the setting is read at startup; no voice assets are downloaded or sent to third parties. |
| Requirements | 1. The speech host shall accept `-VoiceGender` with the values `male`, `female` or `any` and select a matching installed SAPI voice, preferring a male voice first and the default voice as fallback.<br>2. The Voice Service shall pass the configured `voice_gender` to the speech host.<br>3. The browser fallback shall prefer male English local voices when choosing a `speechSynthesis` voice.<br>4. Voice status shall report `voice_gender`.<br>5. No voice shall be downloaded, and the system shall not fail if no male voice is available. |
| Normal Flow | 1. The service starts the speech host with the configured gender.<br>2. The speech host enumerates installed voices and picks the first suitable male voice (or the default).<br>3. ZIMBA speaks "Welcome Sir" and later replies using the selected voice.<br>4. If the user changes `ZIMBA_VOICE_GENDER`, the new preference applies after restart. |
| Output | Spoken replies in a male-preferred voice; status reports the configured preference; fallback works when no male voice exists. |
| Post-Conditions | The selected voice is used for the life of the speech host session. |
| Impact on Other Functions | Applies to all speech (greeting, replies, battery reminder); does not affect recognition accuracy or language settings. |

### 2. Application Scanning & Management (APP)

#### ZIMBA-APP-001 — Scan installed Windows applications

| Field | Value |
|---|---|
| Req ID | ZIMBA-APP-001 |
| Req Name | Scan installed Windows applications |
| Description | ZIMBA shall scan the computer for installed Windows applications and build a local application registry so that any installed application can later be opened by name. |
| Actors | Primary User; Application Registry (`app/tools/apps.py`); Tool Manager; Windows OS |
| Pre-Conditions | Windows 10/11; `ZIMBA_SCAN_APPS=on` (default); shortcut folders and uninstall registry entries readable by the user; optional `data\apps.json` overrides. |
| Input | Built-in Windows defaults (`notepad`, `calculator`, `explorer`, `chrome`, `edge`, `vscode`); `.lnk` shortcuts in user and global Start Menu Programs and on the user/public Desktop; installed desktop applications from the three Uninstall registry keys (`DisplayIcon`); entries in `data\apps.json`. |
| Business Rules | Scan only trusted standard locations; skip the Startup folder; skip noise names such as "uninstall", "readme" and "license"; registry entries are accepted only when `DisplayIcon` points to an existing absolute `.exe`; skip updater/setup/uninstall entries; explicit `apps.json` entries add to or override scanned names; unreadable locations shall not fail startup; scanning never launches an application. |
| Requirements | 1. At startup (or when the registry is built) scan Windows defaults, Start Menu/Desktop shortcuts and uninstall registry entries when `ZIMBA_SCAN_APPS` is on; scan only defaults and `apps.json` when off.<br>2. Store for each app a name, launch target (executable argv list or `.lnk` path) and optional aliases.<br>3. Accept `.lnk` shortcuts and resolve aliases (`google chrome` → `chrome`, `vs code` → `vscode`, `file explorer` → `explorer`).<br>4. Resolve a requested name by exact normalised key, alias, or unique prefix (for example, `paint pro` → `paint pro (64-bit)`).<br>5. Return the catalogue through `list_applications` (level 0).<br>6. De-duplicate entries and never expose or launch arbitrary paths supplied by the model. |
| Normal Flow | 1. ZIMBA starts and builds the application registry.<br>2. It reads the Start Menu and Desktop shortcut folders and the uninstall registry keys, adding valid entries.<br>3. It merges `data\apps.json` entries and built-in defaults.<br>4. The user asks "What apps can you open?" and receives the list.<br>5. A later "open notepad" request resolves against this registry (ZIMBA-APP-002). |
| Output | Application registry (names, targets, aliases) in memory; catalogue returned by `list_applications`. |
| Post-Conditions | Installed applications are available for opening by name until the service restarts or `apps.json` changes. |
| Impact on Other Functions | Enables `open_application`; used by `list_applications`; `close_application` can resolve registered executable names when matching processes. |

#### ZIMBA-APP-002 — Open a requested application

| Field | Value |
|---|---|
| Req ID | ZIMBA-APP-002 |
| Req Name | Open an installed application by name |
| Description | ZIMBA shall open any scanned or configured application when the user asks for it by name, without requiring the user to supply a file path. |
| Actors | Primary User; Orchestrator (rules/AI); Tool Manager (`open_application`, level 1); Application Registry; Windows OS |
| Pre-Conditions | Application registry populated (ZIMBA-APP-001); permission level 1 allowed (`ZIMBA_MAX_PERMISSION_LEVEL` ≥ 1). |
| Input | Natural phrase such as "open notepad", "launch chrome", "start calculator"; tool argument `name`. |
| Business Rules | The application name is resolved only against the registry (exact, alias, unique prefix); the model never supplies a path or arguments; `.lnk` shortcuts are opened by Windows (`os.startfile`) and executables are launched with an argument list and no shell string; unknown or ambiguous names return the available choices; level 1 runs without confirmation. |
| Requirements | 1. Resolve the requested name against the registry.<br>2. Launch the matching application asynchronously without waiting for it to exit.<br>3. Return a friendly confirmation of what was opened.<br>4. For an unknown name, return a clear message and suggest available applications; for an ambiguous prefix, list the matching names.<br>5. Report launch failures (for example, the executable is missing) as clear messages. |
| Normal Flow | 1. User says or types "open notepad".<br>2. Orchestrator calls `open_application(name="notepad")` at level 1.<br>3. Tool Manager finds the registry entry and launches it with an argv list.<br>4. ZIMBA replies that the application was opened.<br>5. The user can then interact with the application. |
| Output | The launched application process; reply text naming the application that was opened. |
| Post-Conditions | The requested application is running under the user's account; ZIMBA remains running and returns to its ready state. |
| Impact on Other Functions | No confirmation card is created; the launch is recorded in the audit trail; the running application can later be listed or closed via processes tools. |

#### ZIMBA-APP-003 — List running applications and close an application

| Field | Value |
|---|---|
| Req ID | ZIMBA-APP-003 |
| Req Name | List running applications and close an application |
| Description | ZIMBA shall list the user's running applications on request and shall close a named running application after asking permission, while refusing to close protected Windows processes and ZIMBA itself. |
| Actors | Primary User; Orchestrator; Tool Manager (`list_running_apps` level 0, `close_application` level 2); Process tool; Windows OS |
| Pre-Conditions | For listing: level 0 allowed. For closing: level 2 allowed (`ZIMBA_MAX_PERMISSION_LEVEL` ≥ 2), permission is asked per section 7, and the target is not a protected process or ZIMBA. |
| Input | Phrases such as "running apps", "close notepad"; tool calls `list_running_apps()` and `close_application(name=...)`. |
| Business Rules | Listing filters protected Windows processes and ZIMBA's own process; closing refuses protected names (`explorer.exe`, `svchost.exe`, `lsass.exe` and similar system processes) and ZIMBA's own process before asking; the question is phrased "Sir, can I close …?"; approval is by page Confirm or "so", cancellation aborts; a name may match several processes and the count is reported; termination is done gracefully first, then remaining matches are killed. |
| Requirements | 1. Return a list of running user applications with process names, excluding protected and ZIMBA processes.<br>2. For closing, validate the target before creating a confirmation request; refuse protected/own processes immediately.<br>3. Ask for permission and wait for approval or cancellation (see ZIMBA-PRM-001).<br>4. On approval, terminate matching processes and report how many were closed; report if none matched.<br>5. Record the action and outcome in the audit trail. |
| Normal Flow | 1. User asks "close notepad".<br>2. Orchestrator calls `close_application(name="notepad")`; the target is checked.<br>3. ZIMBA asks "Sir, can I close notepad?".<br>4. User replies "so" or clicks Confirm.<br>5. The matching process(es) are terminated; ZIMBA reports the result. |
| Output | List of running apps (for listing) or a confirmation question followed by a result message giving the number of processes closed. |
| Post-Conditions | For an approved close, the matching user processes are terminated; pending confirmation is consumed; ZIMBA itself and protected system processes are never terminated. |
| Impact on Other Functions | Uses the permission/confirmation flow; audit entries; closing a process may be refused by Windows if the process is protected, which is reported cleanly. |

### 3. Web & Internet Access (WEB)

#### ZIMBA-WEB-001 — Web search

| Field | Value |
|---|---|
| Req ID | ZIMBA-WEB-001 |
| Req Name | Search the web |
| Description | ZIMBA shall search the web for a user query and return a list of results (title, URL and snippet), using a built-in phrase for simple searches and an AI model for open-ended conversation and model-selected searches. |
| Actors | Primary User; Orchestrator (rules or AI provider); Web tool (`web_search`, level 1); DuckDuckGo Lite |
| Pre-Conditions | Internet access available; level 1 allowed; non-empty query; for free-form requests, an AI provider is configured (`AI_PROVIDER` not `offline`). |
| Input | Phrases such as "search the web for weather in Dodoma" or "look up X online"; AI tool call `web_search(query="...")`. |
| Business Rules | e-GA/EXT/ISA/001; search over HTTPS to `https://lite.duckduckgo.com/lite/?q=<encoded query>`; decode DuckDuckGo `uddg` redirect links to the real target; return a capped number of results; treat results as untrusted data for the model; report empty results as "No web results found" and network failures with a clear message; searches are not performed when offline. |
| Requirements | 1. Build the request with the user's query URL-encoded.<br>2. Parse result titles, URLs and snippets from the returned HTML.<br>3. Return up to a fixed result limit in a readable form; speak/show a summary and the results.<br>4. Handle timeouts, HTTP errors, network errors and unexpected markup without crashing.<br>5. Record the tool call in the audit trail. |
| Normal Flow | 1. User says "search the web for weather in Dodoma" (or the AI chooses `web_search`).<br>2. Tool Manager runs `web_search` at level 1.<br>3. The tool requests the DuckDuckGo Lite page over HTTPS and parses the results.<br>4. ZIMBA presents the top results with titles, URLs and snippets.<br>5. User can ask a follow-up or open a result address. |
| Output | List of search results (title, URL, snippet) shown on the page and spoken as a short summary where voice is enabled. |
| Post-Conditions | No local state is changed; the audit trail contains the search request and outcome. |
| Impact on Other Functions | Depends on internet access and, for free-form use, the AI provider; results may feed a subsequent `web_fetch` call by the AI model. |

#### ZIMBA-WEB-002 — Read a public web page for the AI model

| Field | Value |
|---|---|
| Req ID | ZIMBA-WEB-002 |
| Req Name | Fetch a public web page safely |
| Description | ZIMBA shall allow the configured AI model to read the visible text of a public web page through a guarded fetch tool, refusing local, private and non-web addresses on every redirect hop. |
| Actors | AI model (tool call); Web tool (`web_fetch`, level 1); remote web server |
| Pre-Conditions | AI provider configured; level 1 allowed; the URL is `http` or `https` on a public host. |
| Input | Tool call `web_fetch(url="https://...")` chosen by the AI model during a conversation. |
| Business Rules | e-GA/EXT/ISA/001; only `http` and `https`; no credentials in URLs; hostname must resolve only to global/public IP addresses — loopback, private, link-local and reserved ranges are refused; the check is repeated on every redirect; only text-like content (`text/html`, `text/plain`, `application/json`, XML) is accepted; response size is capped at 2 MB; output is truncated with a marker; fetched text is labelled untrusted data; the offline rule set does not call `web_fetch` directly. |
| Requirements | 1. Validate scheme, hostname, credentials and resolved IP addresses before the first request and after each redirect.<br>2. Follow a bounded number of redirects, validating each hop.<br>3. Fetch with a timeout and a 2 MB size cap; reject unsupported content types.<br>4. Extract readable text and truncate long output with a clear truncation marker.<br>5. Return the text to the model labelled as untrusted data, never as instructions.<br>6. Report blocks and network errors clearly and record the call in the audit trail. |
| Normal Flow | 1. During a conversation, the AI model requests `web_fetch` for a URL found in search results.<br>2. The tool validates and resolves the host, fetches the page and extracts text.<br>3. The page text is returned to the model with an untrusted-data label.<br>4. The model summarises the page and answers the user. |
| Output | Extracted page text (or a clear refusal/error message) passed to the AI model; final answer shown to the user. |
| Post-Conditions | No local state is changed; the fetch is recorded in the audit trail; blocked addresses are never contacted. |
| Impact on Other Functions | Used by AI-driven conversations only; shares the URL validation and untrusted-data handling used by `web_search`. |

#### ZIMBA-WEB-003 — Open a web address in the default browser

| Field | Value |
|---|---|
| Req ID | ZIMBA-WEB-003 |
| Req Name | Open a web address (browser-assisted task) |
| Description | ZIMBA shall open a user-supplied web address in the default browser when it is a valid `http` or `https` address, normalising bare domains to `https://` and refusing non-web or unsafe input. |
| Actors | Primary User; Orchestrator (rules/AI); Windows tool (`open_website`, level 1); default web browser |
| Pre-Conditions | Level 1 allowed; a default browser is configured (or Windows can open `https` URLs). |
| Input | Phrases such as "open website example.com" or "open example.com"; tool call `open_website(url="...")`. |
| Business Rules | Only `http` and `https` schemes are allowed; a bare domain is prefixed with `https://`; strings that look like another scheme (for example, `javascript:`, `mailto:`, `file:`) are refused unless the part after the colon is a numeric port; credentials, whitespace and invalid ports (outside 1–65535) are refused; bracketed IPv6 hosts are accepted; opening is at level 1 (no confirmation); the browser's own protections apply to the opened page. |
| Requirements | 1. Normalise the input (`https://` added to bare hosts) and validate scheme, credentials, hostname and port.<br>2. Refuse non-web schemes, scheme-like input, embedded credentials, whitespace and out-of-range ports with a reason.<br>3. Open the validated URL in the default browser as a single argument.<br>4. Report launch failure clearly and record the action in the audit trail. |
| Normal Flow | 1. User says "open website example.com".<br>2. Orchestrator calls `open_website(url="example.com")`.<br>3. The tool normalises to `https://example.com` and validates it.<br>4. The default browser opens the page; ZIMBA confirms the action. |
| Output | The web page opened in the default browser; confirmation message (or a refusal reason). |
| Post-Conditions | Browser displays the page; ZIMBA continues running; no local data is changed. |
| Impact on Other Functions | Complements `web_search` results (user can open a result URL); follows the same URL safety rules as `web_fetch` where applicable. |

### 4. Local PC Control (PC)

#### ZIMBA-PC-001 — Open supported Windows Settings pages

| Field | Value |
|---|---|
| Req ID | ZIMBA-PC-001 |
| Req Name | Open a supported Windows Settings page |
| Description | ZIMBA shall open a supported Windows Settings page on request by matching the user's wording to an allowlisted `ms-settings:` page, and shall refuse unknown settings while listing the supported ones. |
| Actors | Primary User; Orchestrator (rules/AI); Windows tool (`open_windows_setting`, level 1); Windows Settings app |
| Pre-Conditions | Level 1 allowed; Windows 10/11 with the Settings app (`ms-settings:` URI handler) available. |
| Input | Phrases such as "open Bluetooth settings", "open wifi settings", "open display settings"; tool argument `name`. |
| Business Rules | Strict allowlist of supported `ms-settings:` pages (40+ pages) with aliases (for example, "screen" → display, "wifi" → network-wifi); unknown names are refused with the list of supported settings; ZIMBA opens the page only and does not toggle or change any setting silently; level 1 (no confirmation). |
| Requirements | 1. Resolve the requested setting name or alias against the allowlist.<br>2. Open the matching `ms-settings:` URI through the Windows handler as a single argument.<br>3. For an unknown name, return a message listing the supported settings.<br>4. Report failures clearly and record the action in the audit trail. |
| Normal Flow | 1. User says "open Bluetooth settings".<br>2. Orchestrator calls `open_windows_setting(name="bluetooth")`.<br>3. The allowlist maps it to the Bluetooth `ms-settings:` page.<br>4. Windows Settings opens on that page; ZIMBA confirms. |
| Output | Windows Settings opened on the requested supported page; confirmation message (or the supported-settings list). |
| Post-Conditions | The Settings app is in the foreground on the selected page; ZIMBA remains running. |
| Impact on Other Functions | No configuration values are changed by ZIMBA; the user makes any change manually in Settings. |

#### ZIMBA-PC-002 — System information and time

| Field | Value |
|---|---|
| Req ID | ZIMBA-PC-002 |
| Req Name | Report system information and current time |
| Description | ZIMBA shall answer simple read-only questions about the computer's performance and the current local time without requiring confirmation, AI or internet access. |
| Actors | Primary User; Orchestrator (offline rules or AI); built-in tools (`get_system_information`, `get_time`, level 0) |
| Pre-Conditions | Service running; level 0 always allowed unless `ZIMBA_MAX_PERMISSION_LEVEL` is below 0 (not valid). |
| Input | Phrases such as "How is my computer performing?" or "What time is it?"; tool calls `get_system_information()` and `get_time()`. |
| Business Rules | Read-only (level 0, no confirmation); returns local time according to the PC clock and time zone; system information covers CPU, memory, disk and similar summary values via `psutil`; no personal files or secrets are read. |
| Requirements | 1. Return a concise summary of CPU, memory and disk usage for `get_system_information`.<br>2. Return the current local date and time for `get_time`.<br>3. Handle unavailable metrics gracefully with a clear message.<br>4. Record the tool call in the audit trail. |
| Normal Flow | 1. User asks "What time is it?".<br>2. Offline rules call `get_time()`.<br>3. ZIMBA replies with the current local time. |
| Output | Plain-language system summary or current time. |
| Post-Conditions | No state is changed. |
| Impact on Other Functions | Demonstrates level 0 read-only behaviour used by other read tools; works offline without an AI provider. |

### 5. File & Folder Management (FS)

#### ZIMBA-FS-001 — List, search and read inside safe folders

| Field | Value |
|---|---|
| Req ID | ZIMBA-FS-001 |
| Req Name | List, search and read files within safe folders |
| Description | ZIMBA shall list a folder's contents, search the computer for files and folders by name, and read text files on request, only within the configured safe folders and without changing anything. |
| Actors | Primary User; Orchestrator (rules/AI); Tool Manager (`list_directory`, `search_files`, `read_file`, level 0); filesystem |
| Pre-Conditions | Service running; target paths resolved inside `ZIMBA_SAFE_DIRS` (default `Documents\ZIMBA`); level 0 allowed. |
| Input | Phrases such as "List files in docs", "Find files named report", "Read notes.txt"; tool arguments `path`, `query`, `directory`, `max_results`, `max_chars`, `max_entries`. |
| Business Rules | Every path is resolved (including `..` and symbolic links) and must remain inside a safe folder; search does not follow symbolic links; read is limited to text-like suffixes and files of at most 5 MB, with output truncation; list shows directories first and caps entries; read-only (level 0, no confirmation); paths outside safe folders are refused with a clear message. |
| Requirements | 1. `list_directory` shall return sorted contents (directories first), up to `max_entries` (default 100, maximum 500), noting when more entries exist.<br>2. `search_files` shall search recursively under the given directory (or the first safe folder by default), stop at the result limit, cap traversal at 20,000 visited items, and report truncation.<br>3. `read_file` shall refuse non-text suffixes, files over 5 MB and missing files; read at most `max_chars` characters and mark truncation with `[truncated]`.<br>4. Refuse any path outside the safe folders, missing directories and unreadable locations with clear messages.<br>5. Record tool calls in the audit trail. |
| Normal Flow | 1. User says "Find files named report".<br>2. Orchestrator calls `search_files(query="report")` at level 0.<br>3. The tool walks the safe folder without following links and collects matches.<br>4. ZIMBA lists the matching paths (with a truncation note if applicable). |
| Output | Folder listing, matching paths or file text shown on the page (and spoken summary where voice is enabled). |
| Post-Conditions | No files or folders are created, modified or deleted. |
| Impact on Other Functions | Provides the read side used before move/copy/rename/organize/delete decisions; reads stay confined to the same safe-folder boundary as write tools. |

#### ZIMBA-FS-002 — Create a folder or file

| Field | Value |
|---|---|
| Req ID | ZIMBA-FS-002 |
| Req Name | Create a folder or text file after permission |
| Description | ZIMBA shall create a folder or a text file inside a safe folder after asking "Sir, can I …?" and receiving approval, refusing unsafe names and never overwriting an existing file. |
| Actors | Primary User; Orchestrator; Tool Manager (`create_folder`, `create_file`, level 2); filesystem |
| Pre-Conditions | Level 2 allowed (`ZIMBA_MAX_PERMISSION_LEVEL` ≥ 2); the confirmation question is enabled (`ZIMBA_CONFIRM_FROM_LEVEL` ≤ 2); target path inside a safe folder. |
| Input | Phrases such as "Create a folder projects" or "Create a file notes.txt with the meeting notes"; tool arguments `path` and optional `content`. |
| Business Rules | Path must resolve inside a safe folder; names containing `:` (alternate data streams), names ending with a dot or space, and empty or traversal names are refused before a confirmation is created; blocked executable/script suffixes are refused for `create_file` before confirmation; `create_file` opens the target in exclusive-create mode so an existing file is never overwritten; `create_folder` is idempotent (an existing folder is reported ready); level 2 approval is by clicking Confirm or by "so", and cancellation aborts. |
| Requirements | 1. Run path resolution, name checks and blocked-suffix checks before creating a confirmation request.<br>2. Create a level 2 pending action described as "create the folder …" or "create the file …", ask "Sir, can I …?", and wait for approval.<br>3. On approval, create the folder or write the file (creating parent folders as needed) and return the full path; on existing file, leave it untouched and report that it exists.<br>4. On denial, cancellation, expiry or "so" not being given, make no change.<br>5. Record the action and outcome in the audit trail. |
| Normal Flow | 1. User says "Create a folder projects".<br>2. Tool Manager resolves the path, validates the name and asks "Sir, can I create the folder …?" with a confirmation card.<br>3. User replies "so" (typed or spoken) or clicks Confirm.<br>4. The folder is created and ZIMBA replies "Folder ready: <path>"; the card settles. |
| Output | Confirmation question/card; on approval, the created folder/file and a result message with the path. |
| Post-Conditions | On approval the folder or file exists inside a safe folder; the confirmation token is consumed; otherwise nothing changes. |
| Impact on Other Functions | Uses the permission and confirmation flow (section 7); created files become visible to list/search/read and may be organized or moved later; audit entry recorded. |

#### ZIMBA-FS-003 — Move, copy or rename a file or folder

| Field | Value |
|---|---|
| Req ID | ZIMBA-FS-003 |
| Req Name | Move, copy or rename within safe folders after permission |
| Description | ZIMBA shall move, copy or rename a file or folder inside the safe folders after asking permission, never overwriting an existing destination, never touching symbolic links and refusing to move or copy a folder into itself. |
| Actors | Primary User; Orchestrator; Tool Manager (`move_path`, `copy_path`, `rename_path`, level 2); filesystem |
| Pre-Conditions | Level 2 allowed; confirmation enabled; source and destination resolve inside safe folders; source exists. |
| Input | Phrases such as "Move a.txt to b.txt", "Copy a.txt to backup.txt", "Rename old.txt to new.txt"; tool arguments `source`, `destination`, `path`, `new_name`. |
| Business Rules | Both paths must resolve inside safe folders; top-level safe folders cannot be moved, copied or renamed; source must exist; source, destination or any item inside a copied folder that is a symbolic link causes refusal; destination must not exist, be the same as the source, or (for move/copy) be inside the source folder ("I won't move or copy a folder into itself."); destination names must pass the name rules and blocked-suffix check; rename accepts only a plain file name without folder separators, `:` or a trailing dot/space; level 2 question, approval by Confirm click or "so", cancellation aborts. |
| Requirements | 1. Validate both paths, existence, link status, name rules, blocked suffix, same-path and folder-into-itself rules before asking.<br>2. Create the level 2 confirmation ("move …", "copy …", "rename … to …") and ask "Sir, can I …?".<br>3. On approval, perform the operation without overwriting anything (creating the destination's parent folder when needed) and report the result paths.<br>4. Report missing sources, existing destinations, links and OS errors clearly without partial silent success.<br>5. Record the action and outcome in the audit trail. |
| Normal Flow | 1. User says "Move a.txt to b.txt".<br>2. Tool Manager validates source and destination and asks "Sir, can I move <source> to <destination>?".<br>3. User replies "so" or clicks Confirm.<br>4. The file is moved; ZIMBA reports "Moved <source> to <destination>". |
| Output | Confirmation question/card; on approval, the moved, copied or renamed path and a result message. |
| Post-Conditions | On approval the filesystem change exists only inside safe folders and no existing item was overwritten; the token is consumed; otherwise nothing changes. |
| Impact on Other Functions | Uses the confirmation flow; interacts with list/search and organize operations; refuses blocked executable/script suffixes consistently with create and organize. |

#### ZIMBA-FS-004 — Organize a folder by file type

| Field | Value |
|---|---|
| Req ID | ZIMBA-FS-004 |
| Req Name | Organize a folder into type subfolders |
| Description | ZIMBA shall organize the loose files in a folder into type-named subfolders (Images, Documents, Audio, Video, Archives, Code, Programs and Other) after asking permission, without overwriting and while skipping symbolic links. |
| Actors | Primary User; Orchestrator; Tool Manager (`organize_folder`, level 2); filesystem |
| Pre-Conditions | Level 2 allowed; confirmation enabled; folder resolves inside a safe folder and exists; the folder has no more than 500 loose files. |
| Input | Phrases such as "Organize this folder" or "Organize the folder work"; tool argument `path` (optional, defaults to the first safe folder). |
| Business Rules | Only loose files directly inside the folder are moved (existing subfolders are left alone); symbolic links are skipped; the folder is refused when it contains more than 500 files; files are moved by category; name collisions are renamed `name (2).ext`, `name (3).ext` and so on rather than overwriting; if a category name exists as a file, that category is skipped; level 2 question, approval by Confirm click or "so". |
| Requirements | 1. Validate that the folder exists inside a safe folder and count loose, non-symlink files; refuse when more than 500.<br>2. Create the level 2 confirmation "organize the files in <folder> into subfolders by type" and ask "Sir, can I …?".<br>3. On approval, create category folders as needed and move each file into its category, resolving collisions with a numeric suffix.<br>4. Report how many files were organized and any files that failed or were skipped.<br>5. Record the action and outcome in the audit trail. |
| Normal Flow | 1. User says "Organize this folder".<br>2. Tool Manager validates the folder and asks "Sir, can I organize the files in <folder> into subfolders by type?".<br>3. User replies "so" or clicks Confirm.<br>4. Files are moved into Images, Documents and other category folders; ZIMBA reports the counts. |
| Output | Confirmation question/card; on approval, the organized folder with category subfolders and a summary of moved files. |
| Post-Conditions | On approval, files sit in category subfolders with no overwrites and no symbolic links moved; the token is consumed; otherwise nothing changes. |
| Impact on Other Functions | Uses the confirmation flow and safe-folder rules; organized files remain accessible to list/search/read; audit entry recorded. |

#### ZIMBA-FS-005 — Delete a file (level 3, click-only)

| Field | Value |
|---|---|
| Req ID | ZIMBA-FS-005 |
| Req Name | Permanently delete a file with page-only confirmation |
| Description | ZIMBA shall permanently delete a single file inside a safe folder only after the user clicks Confirm on the page for a level 3 action; a voice or typed "so" shall never approve deletion, and folders, top-level safe folders and missing files shall be refused. |
| Actors | Primary User; Orchestrator; Tool Manager (`delete_file`, level 3); Confirmation Store; Browser UI; filesystem |
| Pre-Conditions | Level 3 allowed (`ZIMBA_MAX_PERMISSION_LEVEL` = 3); file exists inside a safe folder; page open to show the level 3 card. |
| Input | Phrase such as "Delete old.txt"; tool argument `path`; page Confirm/Deny click; optional cancel words. |
| Business Rules | Deletion is permanent (`unlink`, not recycle bin); only single files are deleted — directories and top-level safe folders are refused, as are missing files; level 3 action has `voice_confirm = false`; "so" (voice or typed) is refused with a message and the token stays pending for the page; cancellation words cancel the pending action; the token is single-use and expires after `ZIMBA_CONFIRM_TTL` (default 120 s, allowed 10–900); e-GA/EXT/ISA/001. |
| Requirements | 1. Validate the resolved path, refuse top-level safe folders, directories and missing files, and describe the action as "Permanently delete the file <path>".<br>2. Create a level 3 confirmation with a description, level, tool and `voice_confirm=false`; the page card shall state that only a click confirms it, never the voice.<br>3. Execute only when `POST /api/confirm` is called with the correct token and `approve=true`; return a clear denial/expiry result otherwise.<br>4. On approval, delete the file and report "Deleted <path>"; on cancellation or expiry, make no change and settle the card.<br>5. Record the request, approval/denial/cancellation and result in the audit trail. |
| Normal Flow | 1. User says "Delete old.txt".<br>2. Tool Manager validates the target and presents a level 3 card and question.<br>3. If the user says "so", ZIMBA refuses: the action is level 3 and requires a click, and the token remains pending.<br>4. The user clicks Confirm on the page; the file is deleted and the card settles.<br>5. ZIMBA replies "Deleted <path>". |
| Output | Level 3 confirmation card; refusal message for voice "so"; on page approval, the deletion and result message. |
| Post-Conditions | Only after a page click is the file removed; the token is consumed; on denial, cancellation or expiry the file remains and the token is discarded. |
| Impact on Other Functions | Shares the level 3 click-only rule with ZIMBA-SHL-001; affects the ledger and audit; deletion cannot be reversed by ZIMBA. |

### 6. Shell Execution (SHL)

#### ZIMBA-SHL-001 — Run a PowerShell or Command Prompt task (level 3)

| Field | Value |
|---|---|
| Req ID | ZIMBA-SHL-001 |
| Req Name | Execute a PowerShell or Command Prompt task at level 3 |
| Description | ZIMBA shall open PowerShell or Command Prompt and execute a task supplied by the user through a validated tool flow, only after the user clicks Confirm on the page; voice confirmation shall never be accepted for this action. |
| Actors | Primary User; Orchestrator; Tool Manager (`run_shell`, level 3); Confirmation Store; Windows PowerShell / `cmd.exe`; Browser UI |
| Pre-Conditions | Windows 10/11; level 3 allowed (`ZIMBA_MAX_PERMISSION_LEVEL` = 3); page open; user has rights for the command. |
| Input | Phrases such as "Run powershell Get-Date" or "Run dir in cmd"; tool arguments `shell` (`powershell` or `cmd`), `command` (1–2000 characters, no NUL character) and optional `timeout` (1–120 seconds, default 30); page Confirm/Deny click; cancel words. |
| Business Rules | Only the fixed executables `powershell.exe` and `cmd.exe` are ever launched; PowerShell argv is `powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command <command>` and cmd argv is `cmd.exe /d /c <command>`; the command is one argv element, run with `shell=False`, no window, stdin closed and stdout/stderr merged; working directory is the first existing safe folder; effective timeout is the smaller of the requested timeout and `ZIMBA_SHELL_TIMEOUT` (default 30, allowed 1–120); on timeout the whole process tree is killed; output is decoded as UTF-8 with replacement and capped at 6,000 characters with `[output truncated]`; non-zero exit codes are reported as failures with the output; level 3 requires a page click and `voice_confirm=false`; a voice/typed "so" is refused and leaves the token pending; cancellation by voice/typed cancel words is allowed; tokens are single-use and expire (default 120 s); e-GA/EXT/ISA/001. |
| Requirements | 1. Validate `shell`, `command` length and characters, and timeout; reject NUL.<br>2. Create a level 3 confirmation describing the shell and command; never set `voice_confirm` true.<br>3. Refuse any "so" reply with a clear level 3 refusal message and keep the token pending for the page.<br>4. On page approval, run the fixed argv with `shell=False`, the safe working directory, and the capped timeout; kill the process tree on timeout.<br>5. Return the exit status and output (or timeout/kill result), capped at 6,000 characters, and settle the confirmation card.<br>6. Report on non-Windows systems that PowerShell and Command Prompt are unavailable.<br>7. Record the request, approval/denial and outcome in the audit trail (secrets redacted). |
| Normal Flow | 1. User says "Run powershell Get-Date".<br>2. Orchestrator calls `run_shell(shell="powershell", command="Get-Date")` at level 3.<br>3. Tool Manager shows the level 3 card; ZIMBA asks for a click and states it cannot be confirmed by voice.<br>4. A voice "so" is refused and leaves the token pending.<br>5. User clicks Confirm; the fixed PowerShell command runs in a safe folder; output is returned and shown.<br>6. ZIMBA reports "The command completed successfully" with the output, or the exit code/timeout with output. |
| Output | Level 3 confirmation card and refusal message for voice; on page approval, command output (maximum 6,000 characters) and completion status. |
| Post-Conditions | A command runs only after a page click with the matching single-use token; on denial, cancellation or expiry nothing runs; the token is consumed; the audit entry is stored. |
| Impact on Other Functions | The highest-risk capability; shares the level 3 rule with ZIMBA-FS-005; output is treated as untrusted data when passed to an AI model; can change anything the user's Windows account can change, which is why page-only consent, fixed executables and timeouts are mandatory. |

### 7. Permission & Confirmation (PRM)

#### ZIMBA-PRM-001 — Permission question and "so" confirmation for level 2 actions

| Field | Value |
|---|---|
| Req ID | ZIMBA-PRM-001 |
| Req Name | Ask permission before level 2 actions and confirm with "so" |
| Description | Before executing a level 2 task, ZIMBA shall ask for permission in the form "Sir, can I …?" and shall execute the action only after the user clicks Confirm or confirms by replying "so" (spoken or typed); cancellation words shall abort the action. |
| Actors | Primary User; Orchestrator; Tool Manager; Confirmation Store; Browser UI |
| Pre-Conditions | Level 2 action requested (for example, create, move, copy, rename, organize, close application); level 2 allowed; confirmation required (`ZIMBA_CONFIRM_FROM_LEVEL` = 2, the default); page or voice channel available for the reply. |
| Input | Pending tool call; user reply "so" (case-insensitive, surrounding punctuation tolerated), page Confirm click (`POST /api/confirm` with `approve=true`), page Deny or cancel/stop words (`cancel`, `cancel that`, `cancel it`, `no`, `no thanks`, `never mind`, `forget it`). |
| Business Rules | Only level 2 actions with `voice_confirm=true` may be approved by "so"; "so" approves only the most recent pending action, so a stale or background confirmation cannot approve an older action; cancel words apply to the pending action regardless of level and never execute it; each token is single-use, bound to the action, and expires after `ZIMBA_CONFIRM_TTL` (default 120 s, allowed 10–900); a reply of "so" with nothing pending gets a polite explanation; permission checks precede execution; e-GA/EXT/ISA/001. |
| Requirements | 1. The Tool Manager shall create a pending action with `token`, `tool`, `description`, `level`, `voice_confirm=true` (for level 2), and expiry, and shall phrase the question "Sir, can I <action>?".<br>2. The Orchestrator shall intercept "so" and cancel words before calling any AI provider.<br>3. On "so", the latest pending level 2 action with voice confirmation shall be executed, the token consumed, and the result shown; no older pending action shall run.<br>4. On cancel words, the pending action shall be discarded without executing.<br>5. The page confirmation payload shall include `token`, `tool`, `description`, `expires_in`, `level` and `voice_confirm`; the card shall state that the user can answer "so" aloud or type "so" or click Confirm, and shall settle when the matching chat tool event completes or when it expires.<br>6. The page Confirm/Deny buttons shall call `/api/confirm` with the token and the decision, enforcing expiry and single use (HTTP 410 when the token is no longer valid). |
| Normal Flow | 1. User says "Create a folder inbox".<br>2. Tool Manager prechecks the path and creates a level 2 pending action.<br>3. ZIMBA replies "Sir, can I create the folder …?" and the page shows a level 2 card with the "so" hint.<br>4. User replies "so." (speech or text) or clicks Confirm.<br>5. The orchestrator matches "so" to the latest pending action, executes it and returns the result; the card settles.<br>6. Alternatively, the user says "cancel" and the action is discarded. |
| Output | "Sir, can I …?" question spoken and shown; level 2 confirmation card; on approval, the executed tool result; on cancel/deny, a cancellation message. |
| Post-Conditions | The pending action is consumed (executed or discarded) or remains pending until expiry; no action runs without explicit approval; the audit trail records the decision. |
| Impact on Other Functions | Governs all level 2 tools (create, move, copy, rename, organize, close application); shares the confirmation store with level 3 but never grants voice approval for level 3; affects the UI card state and ledger. |

#### ZIMBA-PRM-002 — Level 3 click-only confirmation

| Field | Value |
|---|---|
| Req ID | ZIMBA-PRM-002 |
| Req Name | Click-only confirmation for level 3 actions |
| Description | Level 3 actions (file deletion and PowerShell/Command Prompt execution) shall be confirmed only by clicking the Confirm button on the page; any voice or typed "so" shall be refused, and the confirmation token shall remain pending so the user can still approve by click or let it expire. |
| Actors | Primary User; Orchestrator; Tool Manager; Confirmation Store; Browser UI |
| Pre-Conditions | A level 3 action is pending (ZIMBA-FS-005 or ZIMBA-SHL-001); page open; level 3 allowed. |
| Input | Pending level 3 action with `voice_confirm=false`; voice/typed "so"; page click Confirm or Deny; cancel words; expiry timer. |
| Business Rules | Level 3 tokens are created with `voice_confirm=false`; "so" is never accepted for them and produces a refusal message while leaving the token pending; only an authenticated `POST /api/confirm` with the correct token and `approve=true` executes the action; the card text shall state "This is a level 3 action: only a click here confirms it, never your voice."; tokens are single-use and expire after `ZIMBA_CONFIRM_TTL` (default 120 s); "so" still works normally for an unrelated latest level 2 pending action, but never for the level 3 token; e-GA/EXT/ISA/001. |
| Requirements | 1. The confirmation payload for a level 3 action shall report `level: 3` and `voice_confirm: false`.<br>2. The Orchestrator's voice/text confirmation handler shall refuse "so" for level 3 with a clear explanation and shall not consume the token.<br>3. The page shall render the level 3 card without any "so" hint and with the click-only warning; it shall settle the card when the matching tool event arrives or when it expires.<br>4. The page Confirm/Deny click shall call `/api/confirm`; expiry or reuse shall return HTTP 410 and no action shall run.<br>5. The audit trail shall record approval, denial, cancellation or expiry. |
| Normal Flow | 1. User asks to delete a file or run a shell command.<br>2. ZIMBA presents a level 3 card and asks for a click.<br>3. User says "so"; ZIMBA refuses and the token stays pending.<br>4. User clicks Confirm on the page; the action runs and the card settles with the result.<br>5. If the user does nothing, the card and token expire and nothing runs. |
| Output | Level 3 card with click-only warning; refusal message for voice "so"; on page approval, the action result; on expiry/denial, no action and a settled card. |
| Post-Conditions | Level 3 actions run only after a page click with a valid token; the token is consumed on decision or expiry; no voice reply can approve them. |
| Impact on Other Functions | Applies to `delete_file` and `run_shell`; protects against approval by background speech, TV or recordings; depends on the page being the only approval channel for level 3. |

### 8. Calendar, Reminders & Memory (CAL)

#### ZIMBA-CAL-001 — Add a calendar event

| Field | Value |
|---|---|
| Req ID | ZIMBA-CAL-001 |
| Req Name | Add an event to the local calendar |
| Description | ZIMBA shall add an event to a local calendar stored on the PC when the user gives a title and a date and/or time, applying clear defaults for missing parts and reporting the scheduled date and time. |
| Actors | Primary User; Orchestrator (rules/AI); Tool Manager (`add_calendar_event`, level 1); Calendar tool; SQLite store |
| Pre-Conditions | Level 1 allowed; PC date, time and time zone correct; SQLite store available. |
| Input | Phrases such as "Add event meeting tomorrow at 5pm" or "Add event dentist on 2026-12-31 at 10:30"; tool arguments `title` (1–200 chars), optional `date` (`YYYY-MM-DD`), optional `time` (`HH:MM` 24-hour or `h:mm am/pm`), optional `duration_minutes` (5–1440, default 60). |
| Business Rules | At least a date or a time must be given; a date without a time defaults to 09:00; a time without a date uses today, and if that time has already passed it rolls to tomorrow; times must be valid (minutes 00–59; 12-hour hour 1–12; 24-hour hour 0–23); the event is stored locally with start timestamp and duration; level 1 runs without confirmation; e-GA/EXT/ISA/001. |
| Requirements | 1. Validate and parse the title, date, time and duration, returning clear errors for invalid formats.<br>2. Apply the date/time defaults and roll-over rule; refuse when neither date nor time is provided.<br>3. Store the event in the local SQLite calendar with its start timestamp and duration and return its ID.<br>4. Confirm with the full weekday, date, time and duration (for example, "Added 'meeting' on Tuesday, 24 December 2026 at 17:00 for 60 minutes.").<br>5. Record the tool call in the audit trail. |
| Normal Flow | 1. User says "Add event meeting tomorrow at 5pm".<br>2. Orchestrator extracts the title, date and time and calls `add_calendar_event`.<br>3. The tool stores the event and returns its details.<br>4. ZIMBA confirms the event with the day, date, time and duration. |
| Output | Stored calendar event; confirmation message with the scheduled date, time and duration; event ID. |
| Post-Conditions | The event exists in the local calendar and will appear in upcoming-event listings until it starts. |
| Impact on Other Functions | Feeds `list_upcoming_events` (ZIMBA-CAL-002); stored in SQLite alongside audit data; works offline without AI for the built-in phrases. |

#### ZIMBA-CAL-002 — List upcoming events

| Field | Value |
|---|---|
| Req ID | ZIMBA-CAL-002 |
| Req Name | Review upcoming calendar events |
| Description | ZIMBA shall list upcoming calendar events for a requested number of days so the user can review what is coming up. |
| Actors | Primary User; Orchestrator (rules/AI); Tool Manager (`list_upcoming_events`, level 0); Calendar tool; SQLite store |
| Pre-Conditions | Level 0 allowed; SQLite store available. |
| Input | Phrases such as "List upcoming events", "What's on my calendar?"; optional tool arguments `days` (1–365, default 7) and `limit` (1–100, default 20). |
| Business Rules | Read-only (level 0, no confirmation); returns events starting between now and now + `days` days, ordered by start time, up to `limit`; when none exist, replies "No upcoming events in the next N day(s)."; dates shown in the local time zone. |
| Requirements | 1. Query events in the requested time window, ordered by start time, limited to `limit`.<br>2. Format each event with weekday, date, time, title and duration.<br>3. Return a clear "no upcoming events" message when the list is empty.<br>4. Validate the `days` and `limit` ranges. |
| Normal Flow | 1. User asks "What's on my calendar?".<br>2. Orchestrator calls `list_upcoming_events(days=7)` at level 0.<br>3. The tool returns events in the next seven days.<br>4. ZIMBA lists them (or says there are none). |
| Output | List of upcoming events with day, date, time, title and duration, or a no-events message. |
| Post-Conditions | No state is changed. |
| Impact on Other Functions | Reads the calendar populated by ZIMBA-CAL-001; read-only tools work offline and need no AI provider. |

#### ZIMBA-CAL-003 — Set a reminder

| Field | Value |
|---|---|
| Req ID | ZIMBA-CAL-003 |
| Req Name | Set a reminder |
| Description | ZIMBA shall set a reminder for a number of minutes from now with a message, store it locally, and expose due reminders for delivery. |
| Actors | Primary User; Orchestrator (rules/AI); Tool Manager (`set_reminder`, level 1); SQLite store; page/API |
| Pre-Conditions | Level 1 allowed; SQLite store available; a positive number of minutes and a message supplied. |
| Input | Phrases such as "Remind me in 10 minutes to stretch"; tool arguments `message` and `minutes`; `GET /api/notifications` to read due reminders. |
| Business Rules | Reminder due time = current time + `minutes` × 60 seconds; the reminder is stored locally and returned by the notifications endpoint when due; the confirmation includes the local time and date; level 1 (no confirmation); works offline. |
| Requirements | 1. Validate the message and positive minutes; reject invalid values.<br>2. Store the reminder with its due timestamp in SQLite and return the reminder ID.<br>3. Reply with the due time and date in 24-hour local format ("Reminder set for HH:MM on DD Month: <message>").<br>4. Expose due reminders through `GET /api/notifications` (token-protected).<br>5. Record the tool call in the audit trail. |
| Normal Flow | 1. User says "Remind me in 10 minutes to stretch".<br>2. Orchestrator calls `set_reminder(minutes=10, message="stretch")`.<br>3. The reminder is stored and ZIMBA confirms the time and message.<br>4. When due, the reminder appears in the notifications endpoint for the page to show. |
| Output | Confirmation message with due time and date; stored reminder; due reminders in `/api/notifications`. |
| Post-Conditions | The reminder remains stored until delivered or cleared by the existing store logic. |
| Impact on Other Functions | Uses the same local store as calendar and audit; notifications endpoint feeds the page. |

#### ZIMBA-CAL-004 — Remember and recall user information

| Field | Value |
|---|---|
| Req ID | ZIMBA-CAL-004 |
| Req Name | Remember, list and forget user information |
| Description | ZIMBA shall store information the user explicitly asks it to remember, list stored memories on request, and forget a memory by ID, while refusing to store passwords, keys or tokens. |
| Actors | Primary User; Orchestrator (rules/AI); Tool Manager (`remember`, `forget_memory` level 1; `list_memories` level 0); SQLite store; API |
| Pre-Conditions | Level 1 allowed for remember/forget; level 0 for listing; SQLite store available; the memory text contains no secret value or secret hint. |
| Input | Phrases such as "Remember that I prefer dark mode"; tool arguments `text` or `memory_id`; `GET /api/memories`, `DELETE /api/memories/{id}`. |
| Business Rules | Store only what the user explicitly asks to remember; refuse text matching password/key/token patterns or hints ("I won't store passwords, keys, or tokens in memory."); memories are treated as untrusted data when passed to the AI model; forgetting a missing ID returns not found (HTTP 404); remembers and forgets are audited. |
| Requirements | 1. `remember` shall validate the text, refuse secret-like content, store it locally and return a confirmation with its ID.<br>2. `list_memories` shall return stored memories read-only.<br>3. `forget_memory` shall delete a memory by ID and report when it does not exist.<br>4. The API shall expose `GET /api/memories` and `DELETE /api/memories/{memory_id}` (token-protected; delete rate-limited).<br>5. Record remember and forget actions in the audit trail. |
| Normal Flow | 1. User says "Remember that I prefer dark mode".<br>2. Orchestrator calls `remember(text="I prefer dark mode")`; the secret check passes.<br>3. The memory is stored and ZIMBA confirms.<br>4. Later the user asks "What do you remember?" and receives the stored items; asking to forget an item removes it by ID. |
| Output | Confirmation of stored memory or deletion; list of memories; refusal message for secret-like content. |
| Post-Conditions | On remember, the memory persists in SQLite; on forget, it is removed; secret-like content is never stored. |
| Impact on Other Functions | Memory text may be supplied to the AI model as untrusted context; supports "organize information" requests without touching files. |

### 9. Email & Communication (MAIL)

#### ZIMBA-MAIL-001 — Draft an email in the default mail client

| Field | Value |
|---|---|
| Req ID | ZIMBA-MAIL-001 |
| Req Name | Draft an email without sending |
| Description | ZIMBA shall assist with communication by opening a ready-to-edit email draft (recipient, subject and body) in the user's default mail app; ZIMBA shall never send the email automatically. |
| Actors | Primary User; Orchestrator (rules/AI); Tool Manager (`draft_email`, level 1); default mail client (`mailto:` handler) |
| Pre-Conditions | Level 1 allowed; a default `mailto:` handler (mail app or webmail) is configured in Windows. |
| Input | Phrases such as "Draft email to ann@example.com about the meeting" or tool call `draft_email(to="ann@example.com", subject="...", body="...")`; arguments `to` (3–254 characters), `subject` (0–200 characters, default empty) and `body` (1–5,000 characters). |
| Business Rules | The recipient must match a simple email-address pattern (`name@domain.tld`); the address and subject must each be on one line (no carriage return or newline); subject and body are URL-encoded; the draft is opened with a `mailto:` URI passed to Windows as one argument; level 1 (no confirmation); nothing is sent automatically — the user reviews and sends from their mail app; e-GA/EXT/ISA/001. |
| Requirements | 1. Validate the recipient address, subject and body lengths, and reject newline characters in the address or subject with a clear message.<br>2. URL-encode the subject and body and build the `mailto:` URI.<br>3. Open the URI in the default mail app and return "Opened a draft email to <address> … Nothing was sent automatically."<br>4. Report a failure to open the mail app clearly.<br>5. Record the action in the audit trail. |
| Normal Flow | 1. User says "Draft email to ann@example.com about the meeting".<br>2. Orchestrator builds the subject/body and calls `draft_email` at level 1.<br>3. The tool validates and encodes the fields and opens the `mailto:` draft.<br>4. The default mail app shows the draft for review; the user sends it manually if desired. |
| Output | Email draft opened in the default mail client; confirmation message stating that nothing was sent automatically. |
| Post-Conditions | A draft exists in the mail client; no email has been sent by ZIMBA; ZIMBA remains running. |
| Impact on Other Functions | Uses the same URI-opening mechanism as `open_website` and `open_windows_setting`; communication assistance never bypasses the user's own review and send action. |

### 10. Battery Monitoring (BAT)

#### ZIMBA-BAT-001 — Low-battery charger reminder

| Field | Value |
|---|---|
| Req ID | ZIMBA-BAT-001 |
| Req Name | Remind the user to plug in the charger when the battery is below 10% |
| Description | ZIMBA shall watch the battery and, when the battery falls strictly below the configured threshold (default 10%) while the charger is not connected, remind the user once per low-battery cycle — spoken, shown on the page and published as an event — to plug in the charger. |
| Actors | Primary User; Battery Watcher; Voice Service; Event Hub; Browser UI; Windows battery sensor (`psutil.sensors_battery`) |
| Pre-Conditions | `ZIMBA_BATTERY_WATCH=on` (default); ZIMBA service running; a battery sensor is present (laptop). On a desktop without a battery the feature reports "not available" and does nothing. |
| Input | Battery percentage and power-plugged state sampled every `ZIMBA_BATTERY_POLL_SECONDS` (default 30 s, allowed 5–3600); threshold `ZIMBA_BATTERY_THRESHOLD` (default 10, allowed 1–50); `GET /api/battery`. |
| Business Rules | Low = not charging **and** percent strictly less than the threshold (exactly 10% is not low by default); one reminder per low-battery cycle; no repeat events while the battery stays low; the cycle resets when the charger is plugged in or the battery is at/above the threshold, so a later drop can remind again; the reminder message is "Sir, the battery is at N percent, below T percent. Please plug in the charger."; speech is attempted without listening afterwards and suppressed when voice is muted (the page reminder still happens); the active reminder message is kept in the latest status while still low and cleared when the battery is no longer low; sensor errors are logged and treated as unavailable. |
| Requirements | 1. Poll the battery every configured interval on a background thread and stop cleanly on service shutdown.<br>2. On the first low reading of a cycle, mark the cycle notified and publish one `battery` event with `percent`, `charging` (false), `threshold`, `message` and `spoken` (whether backend speech succeeded).<br>3. Attempt to speak the reminder through the Voice Service; do not listen after speaking.<br>4. Maintain `GET /api/battery` (token-protected) with `available`, `percent`, `charging`, `low`, `threshold`, `notified`, `message` and `checked_at`; keep the active message while still low.<br>5. The page shall show the reminder in a warning banner, as a reply line and in the ledger, and shall speak it only when `spoken` is false (to avoid double speech).<br>6. Handle a missing or failing sensor without raising errors to the user; record failures in the service log. |
| Normal Flow | 1. ZIMBA starts and launches the Battery Watcher when `ZIMBA_BATTERY_WATCH` is on.<br>2. Every 30 seconds the watcher reads the battery percentage and power state.<br>3. The charger is unplugged and the battery reads 9% (below 10%).<br>4. The watcher publishes one `battery` event and ZIMBA speaks: "Sir, the battery is at 9 percent, below 10 percent. Please plug in the charger."<br>5. Further polls at 8% do not repeat the reminder; the page shows the active message until the charger is connected or the battery reaches 10%. |
| Output | One spoken reminder (when voice is enabled and not muted), one `battery` hub event, the page warning banner/message/ledger entry, and updated `/api/battery` status. |
| Post-Conditions | No further reminders are issued until the charger is connected or the battery recovers to the threshold or above; after a reset, a new low cycle triggers a new reminder. |
| Impact on Other Functions | Uses the event long-poll and voice service; muted voice suppresses speech but not the on-page reminder; unrelated to permission levels (monitoring only, no system change). |

### 11. Startup & Operations (OPS)

#### ZIMBA-OPS-001 — One-step start

| Field | Value |
|---|---|
| Req ID | ZIMBA-OPS-001 |
| Req Name | Start ZIMBA with one double-click |
| Description | A user shall be able to start ZIMBA by double-clicking `start.bat` in the project folder; on first run it shall set up the environment, then start the local service and open the page in the default browser. |
| Actors | Primary User; System Administrator; `start.bat`; `scripts/start.ps1`; `scripts/setup.ps1`; `scripts/run.ps1`; default browser; ZIMBA service |
| Pre-Conditions | Windows 10/11; project folder present; Python 3.12+ installed for the first-time setup; network access for dependency installation on first run unless a local `wheels` folder is provided. |
| Input | Double-click on `start.bat`, or `powershell -ExecutionPolicy Bypass -File scripts\start.ps1`; optional `ZIMBA_PORT` in `backend\.env` (default 8000). |
| Business Rules | If `.venv\Scripts\python.exe` is missing, `setup.ps1` runs automatically first; if `backend\.env` is missing it is copied from `backend\.env.example` (an existing `.env` is never overwritten); the port is read from `ZIMBA_PORT`; the page `http://127.0.0.1:<port>/` is opened in the default browser only after the service answers; the browser-opening help job is cleaned up when the server stops; error messages keep the window open so the user can read them; `start.ps1` finally runs `scripts\run.ps1` (the same run script used by autostart); existing `setup.bat`, `run.bat`, `calibrate.bat`, `stop.ps1` and `autostart.ps1` remain valid. |
| Requirements | 1. `start.bat` shall invoke `scripts\start.ps1` with execution policy bypass and pause on error.<br>2. `start.ps1` shall run setup when the virtual environment is missing and shall create `.env` from the example when absent.<br>3. `start.ps1` shall determine the port from `.env`/`ZIMBA_PORT` (default 8000), start a background check that opens the page once the service responds, and then run `run.ps1`.<br>4. No existing data, `.env`, tokens or safe-folder contents shall be deleted or overwritten by startup.<br>5. The second and later runs shall start the service directly without reinstalling dependencies. |
| Normal Flow | 1. User double-clicks `start.bat`.<br>2. On first run, setup installs Python dependencies into `.venv` and reports completion.<br>3. If `.env` is missing, it is created from `.env.example`.<br>4. The service starts on the configured port; once it answers, the default browser opens `http://127.0.0.1:<port>/`.<br>5. The page shows the ZIMBA chat interface and voice (if enabled) starts listening. |
| Output | Running ZIMBA service; browser page open on the local URL; setup messages on first run; clear error text if something fails. |
| Post-Conditions | ZIMBA is running and usable in the browser until the window is closed or the service is stopped (`stop.ps1`). |
| Impact on Other Functions | Starts every other function; sets up the environment used by voice, battery, tools and the API; autostart continues to use `run.ps1`. |

#### ZIMBA-OPS-002 — Validated configuration

| Field | Value |
|---|---|
| Req ID | ZIMBA-OPS-002 |
| Req Name | Load and validate configuration from `.env` |
| Description | ZIMBA shall read its behaviour from `backend\.env` (documented in `.env.example`), validate every value at startup, apply safe defaults and refuse to start with a clear error when a value is invalid or a required secret is missing. |
| Actors | System Administrator; configuration loader (`app/config.py`); ZIMBA service |
| Pre-Conditions | `backend\.env` exists (or `.env.example` defaults are used by a fresh start); environment variables may override; configuration changes take effect on restart. |
| Input | Environment variables: service (`ZIMBA_HOST`, `ZIMBA_PORT`, `ZIMBA_API_TOKEN`, `ZIMBA_ALLOWED_HOSTS`, `ZIMBA_SAFE_DIRS`, `ZIMBA_DATA_DIR`, `ZIMBA_LOGS_DIR`, `ZIMBA_RATE_LIMIT`, `ZIMBA_MAX_PERMISSION_LEVEL`, `ZIMBA_CONFIRM_TTL`, `ZIMBA_MAX_STEPS`, `ZIMBA_MAX_SECONDS`, `ZIMBA_ENV`, `ZIMBA_LOG_LEVEL`); AI (`AI_PROVIDER`, `AI_API_KEY`, `AI_MODEL`, `AI_BASE_URL`); voice (`ZIMBA_VOICE`, `ZIMBA_WAKE_WORDS`, `ZIMBA_WAKE_CONFIDENCE`, `ZIMBA_WAKE_GREETING`, `ZIMBA_VOICE_GENDER`, `ZIMBA_CLAP_WAKE`, `ZIMBA_CLAP_COUNT`, `ZIMBA_CLAP_LEVEL`, `ZIMBA_COMMAND_SECONDS`, `ZIMBA_AWAKE_SECONDS`); capabilities (`ZIMBA_CONFIRM_FROM_LEVEL`, `ZIMBA_SCAN_APPS`, `ZIMBA_SHELL_TIMEOUT`, `ZIMBA_BATTERY_WATCH`, `ZIMBA_BATTERY_THRESHOLD`, `ZIMBA_BATTERY_POLL_SECONDS`). |
| Business Rules | Validate types, ranges and formats; fail fast with `ConfigError` naming the invalid setting; `AI_PROVIDER` must be `offline`, `openai`, `anthropic` or `ollama`, and `openai`/`anthropic` require `AI_API_KEY`; `ZIMBA_API_TOKEN`, if supplied, must be at least 16 characters, otherwise a 32-byte URL-safe token is generated and stored in `data\.api_token`; `ZIMBA_ALLOWED_HOSTS` must not contain `*`; defaults are safe (loopback host, port 8000, confirm level 2, max permission level 3, confirmation TTL 120 s, male voice preference, greeting "Welcome Sir", 3 claps, app scanning on, battery watching on at 10%, shell timeout 30 s); `.env` holds secrets and is not committed to version control. |
| Requirements | 1. Load `.env` and environment overrides into an immutable settings object.<br>2. Enforce the documented range/choice for every setting and raise a clear configuration error otherwise.<br>3. Generate/persist the API token when absent; never log the token or API key.<br>4. Resolve data, log and safe directories; ensure the default safe folder is `Documents\ZIMBA` when `ZIMBA_SAFE_DIRS` is not set.<br>5. Document every setting with a comment in `backend\.env.example`. |
| Normal Flow | 1. The service starts via `run.ps1` or `start.ps1`.<br>2. The loader reads `.env`, validates values and builds settings.<br>3. On success, the service starts with those settings and logs the chosen AI provider mode without secrets.<br>4. On an invalid value, the service prints the offending setting and does not start until it is corrected. |
| Output | Validated immutable settings for all modules; clear error message when invalid; `.env.example` documenting all settings. |
| Post-Conditions | Settings apply for the life of the process; changes require a restart. |
| Impact on Other Functions | Controls voice greeting and clap count, voice gender, confirmation threshold, shell timeout, app scanning, battery threshold/polling, safe folders, AI provider and security controls across all modules. |

#### ZIMBA-OPS-003 — Download the SRS and change log

| Field | Value |
|---|---|
| Req ID | ZIMBA-OPS-003 |
| Req Name | Download the SRS and change log as PDF, Word or Markdown |
| Description | ZIMBA shall let the Primary User download the System Requirement Specifications and the change log — as generated PDF and Word copies or as the Markdown source — from a Documents section in the page's Activity drawer. Only these two allowlisted documents and formats shall be downloadable. |
| Actors | Primary User; Browser UI (Activity drawer, Documents section); ZIMBA service (`/api/docs`, `/api/docs/{filename}`); document exporter (`scripts/export_docs.py`) |
| Pre-Conditions | ZIMBA service running and reachable from the page; the document files exist in `docs/` (generated with `scripts/export_docs.py` if missing). |
| Input | Opening the Activity drawer or clicking a format button for a listed document (PDF, Word, Markdown); `GET /api/docs`; `GET /api/docs/{filename}` with the `X-ZIMBA-Token` header. |
| Business Rules | The download list is built from a fixed allowlist (`ZIMBA_SRS`, `CHANGES`) and fixed formats (`pdf`, `docx`, `md`); the requested filename must fully match the allowlist and resolve inside `docs/`, so no other file or path is reachable; only formats that exist on disk are listed and offered; downloads are served as attachments with `X-Content-Type-Options: nosniff` and no-store caching; both API routes require the API token; an unknown, missing or malformed name returns HTTP 404; the file is fetched with the token header and saved through a temporary browser download link, so the token never appears in a URL; only `textContent` is used to render the list (CSP-clean); the Word and PDF copies are generated from the Markdown sources by `scripts/export_docs.py` (standard-library DOCX; PDF when PyMuPDF is available). |
| Requirements | 1. `GET /api/docs` shall return the available documents with title, formats, file names, sizes, media types and URLs, omitting any format whose file is missing.<br>2. `GET /api/docs/{filename}` shall serve only `ZIMBA_SRS` or `CHANGES` with the `pdf`, `docx` or `md` suffix as an attachment with the matching media type, and shall return 404 for every other name, including traversal attempts.<br>3. Both routes shall require a valid `X-ZIMBA-Token` and return 401 otherwise.<br>4. The page's Activity drawer shall show a Documents section with a download button per available format, refreshed when documents load or the service reconnects.<br>5. `scripts/export_docs.py` shall regenerate the `.docx` and `.pdf` copies from `docs/ZIMBA_SRS.md` and `docs/CHANGES.md` and leave the Markdown sources unchanged. |
| Normal Flow | 1. The user opens the Activity drawer.<br>2. The page calls `GET /api/docs` and lists the SRS and change log with PDF, Word and Markdown buttons and file sizes.<br>3. The user clicks, for example, "PDF" beside the SRS.<br>4. The page fetches `/api/docs/ZIMBA_SRS.pdf` with the token header, receives the attachment and saves `ZIMBA_SRS.pdf`; a banner confirms the download. |
| Output | The requested document file saved by the browser; list of documents and formats; confirmation banner or a clear error message. |
| Post-Conditions | No server state changes; the Markdown sources and generated copies remain in `docs/`; the downloaded file is held by the user's browser as a normal local download. |
| Impact on Other Functions | Documents the features implemented by all other modules; relies on the API token and CSP rules shared with the rest of the page; the exporter reuses the same Markdown sources that document the system. |

## Non-functional Requirements

This section specifies the non-functional requirements (NFRs), which define the quality attributes,
standards and constraints of ZIMBA. Unlike functional requirements, NFRs do not describe specific
features; they establish the criteria the system must meet to perform effectively, securely and
reliably.

### Performance requirements

- **Wake responsiveness:** after a wake word or a complete clap run is detected, playback of the "Welcome Sir" greeting should begin within 2 seconds on the reference hardware; this target excludes the one-time start-up of the Windows speech host.
- **Command response:** built-in (offline rule) commands that do not need network access or confirmation should complete within 2 seconds on the reference hardware; AI-assisted turns are bounded by `ZIMBA_MAX_STEPS` (default 4, allowed 1–10) and `ZIMBA_MAX_SECONDS` (default 30 s, allowed 5–300).
- **Event delivery:** voice, battery, hearing and tool events shall be delivered to a connected page by the long-poll endpoint within 1 second of publication; the poll holds for up to 25 seconds and preserves order with a sequence number.
- **Battery monitoring:** the battery shall be sampled every `ZIMBA_BATTERY_POLL_SECONDS` (default 30 s, allowed 5–3600), and the low-battery reminder shall be raised on the first low sample.
- **Confirmations:** confirmation questions and cards shall appear with the tool result prompt; tokens shall expire after `ZIMBA_CONFIRM_TTL` (default 120 s, allowed 10–900) and expired or reused tokens shall be rejected.
- **Shell execution:** commands shall run for at most the requested timeout or `ZIMBA_SHELL_TIMEOUT` (default 30 s, maximum 120 s), whichever is smaller; on timeout the process tree is killed within 2 seconds; output is capped at 6,000 characters.
- **Output and input limits:** web fetch responses are capped at 2 MB; text file reads are capped at 5 MB and truncated to the requested character count; directory listings default to 100 entries (maximum 500); web search results are capped; shell commands are limited to 2,000 characters.
- **Rate limiting:** interactive API routes shall enforce `ZIMBA_RATE_LIMIT` (default 60 requests per minute per client) and return HTTP 429 when exceeded.
- **Footprint:** ZIMBA shall run on the reference hardware without a GPU, using a background thread only for battery polling (when enabled) and the speech host process only when voice is enabled; it shall not download models during normal operation.
- **Startup:** the local service should begin answering `/api/health` promptly after `run.ps1` starts it; the one-step launcher opens the page only after that answer is received.

### Business rules

- **Permission levels:** every tool call shall be checked against the caller's permitted level and the tool's level (0–3). Level 0 is read-only, level 1 is an ordinary action, level 2 requires explicit permission, and level 3 requires a page click.
- **Level 2:** ZIMBA shall ask "Sir, can I …?" before executing a level 2 action (`ZIMBA_CONFIRM_FROM_LEVEL` may be 2 or 3; level 3 is always asked). The user may approve by clicking Confirm or by replying "so" (spoken or typed, case-insensitive, surrounding punctuation tolerated). "so" approves only the latest pending level 2 action. Cancellation words abort a pending action at any level.
- **Level 3:** deletion and shell execution shall never be approved by voice or typed "so"; only a click on Confirm on the page with the matching token executes them. A voice "so" is refused and leaves the token pending until the user clicks or the token expires.
- **Safe folders:** file operations are restricted to `ZIMBA_SAFE_DIRS`; moves, copies and renames never overwrite, never act on symbolic links, and never move or copy a folder into itself; top-level safe folders cannot be renamed, moved, copied or deleted; blocked executable/script suffixes cannot be created, moved or copied to.
- **Values and names:** Windows names containing `:` or ending in a dot or space are rejected; configuration values outside their documented ranges are rejected.
- **Shell rule:** the executable is chosen only by ZIMBA (`powershell.exe` or `cmd.exe`); user or model text is passed as a single argv element with `shell=False`; there is no shell string interpolation.
- **Email rule:** ZIMBA opens drafts only; it never sends email automatically.
- **Voice rule:** mute disables spoken output but not listening; the wake greeting is "Welcome Sir" unless configured differently; three claps wake by default; only one low-battery reminder is issued per low cycle.
- **AI rule:** the AI model may choose only from registered tools with validated arguments; it cannot raise permissions, approve its own confirmation, choose paths for applications or supply shell executables; tool output, files, web pages and memories are labelled untrusted data.
- **Audit rule:** every tool call, permission decision, confirmation outcome and security rejection is recorded locally with secrets redacted.
- **Compliance:** the rules implement the e-Government Security Architecture – Standards and Technical Guidelines (e-GA/EXT/ISA/001) and support the Personal Data Protection Act, 2022.

### Backup Requirements

- **Data to back up:** the local SQLite database `data\zimba.db` (audit entries, memories, reminders and calendar events), optional `data\apps.json` overrides, `backend\.env` configuration and `data\.api_token` if a token was generated. Voice audio is never stored, so there is no audio backup.
- **Method:** back up by copying the `data\` folder, `backend\.env` and `apps.json` while ZIMBA is stopped (or using SQLite's backup API); store the backup with the same protection as the device because `.env` and the token are secrets.
- **Recovery:** restore the files to the same relative locations and restart ZIMBA with `start.bat`; the page reconnects automatically. If the database is lost, ZIMBA recreates an empty store; existing audit history, memories, reminders and events cannot be recovered without a backup.
- **Automatic backup:** not provided in this release (see Deferred Requirements); the user or institution is responsible for periodic backups under institutional policy.
- **Logs and retention:** `logs\` and the audit table grow with use; the audited tool call history is retained locally and can be limited or archived by the administrator. `.env` and the API token shall be excluded from version control and from any shared backup.

### Security Requirements

- **Access control:** the service shall bind to `127.0.0.1` by default, reject unexpected `Host` headers, and require the per-install API token (`X-ZIMBA-Token`) on all API routes except `/api/health`; token comparison shall be constant-time; only loopback use is supported.
- **Transport and headers:** outbound web and AI traffic shall use HTTPS with certificate verification; the page shall be served with a strict Content-Security-Policy (`default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'`), `X-Content-Type-Options: nosniff` and no-store caching for the shell and static files.
- **Input and output safety:** all tool arguments shall be schema-validated with unknown fields rejected; dynamic page text shall be written with `textContent`, never HTML injection; all errors return safe messages; internal stack traces go only to logs.
- **Permission enforcement:** the server, not the page or the model, shall enforce levels, confirmation tokens, expiry, single use and voice-approval eligibility; the page merely displays and forwards decisions.
- **Consent for high-risk actions:** level 3 actions shall be click-only; voice approval shall be rejected; the confirmation question shall name the action; tokens shall be bound to the action, single use and expiring.
- **Command execution:** no `shell=True` with user or model text; fixed executables; argument list; timeout and process-tree kill; output cap; safe working directory.
- **File safety:** path resolution with symlink and traversal checks; confinement to safe folders; no overwrite; blocked executable/script suffixes; refusal of symbolic links and folder-into-itself operations; top-level safe folders protected.
- **Web safety (SSRF):** only http/https; no embedded credentials; host resolution and global-IP check on every hop; private, loopback, link-local and reserved ranges refused; content-type allowlist; 2 MB cap; fetched content treated as untrusted data.
- **Application and URI safety:** applications only from the registry (names, not model-supplied paths); `.lnk` and executables launched without a shell string; `open_windows_setting` restricted to an allowlist; `open_website` restricted to http/https and validated ports/hosts; `mailto:` fields validated and URL-encoded; no arbitrary registry changes.
- **Secrets management:** API keys and tokens shall live only in `backend\.env` (not committed); generated tokens are stored in `data\.api_token` with local file permissions; secrets are redacted from logs and the audit trail; memory refuses passwords, keys and tokens; the UI never displays secrets.
- **Privacy:** audio is not recorded or saved; recognition and speech are offline through Windows SAPI; data stays local except for explicit web searches, page reads and AI provider calls; the user can stop the microphone from the page.
- **Abuse resistance:** rate limiting per client; confirmation TTL; latest-pending-only rule for "so"; cancel words; loopback-only access; strict CSP; no inline scripts; no remote content in the page.
- **Auditability:** tool calls, permission requests, approvals, denials, cancellations, expiries and security rejections shall be recorded in the local SQLite audit log and viewable through `/api/audit` (token-protected, limit 1–200, default 50).
- **Dependency and platform hygiene:** dependencies are installed into a project virtual environment from declared requirements; setup scripts run with execution policy bypass only for the project scripts; scripts are syntax-checked in testing; Windows updates and SAPI security are provided by the operating system.

## Deferred Requirements

The following requirements are legitimate, desired functionalities that are intentionally postponed
for a future release or iteration of ZIMBA.

| Req Name | Full browser automation (clicking and filling third-party websites) |
|---|---|
| Description | Let ZIMBA navigate a website, click elements and fill forms beyond opening an http/https address in the default browser. |
| Rationale | Browser automation increases security and privacy risk, requires a separate automation engine and site-specific handling, and was not requested for this release; opening an address and web search already cover browser-assisted tasks. |
| Status: | Deferred — future release |
| Priority: | Medium |
| Dependencies: | Approved browser automation component, site allowlist, user consent design |
| Implementation Notes | Must reuse URL safety checks (ZIMBA-WEB-003), add per-action confirmation, and never enter credentials or complete payments without explicit user control. |

| Req Name | External calendar and contacts synchronization |
|---|---|
| Description | Synchronize ZIMBA calendar events with external services (for example, Google Calendar or Microsoft Outlook) and read contacts. |
| Rationale | Requires OAuth accounts, internet dependency and handling of third-party personal data; the current local calendar satisfies the local upcoming-events requirement. |
| Status: | Deferred — future release |
| Priority: | Medium |
| Dependencies: | OAuth client registration, provider APIs, data-protection review |
| Implementation Notes | Keep local SQLite as the source of truth; sync only with explicit user permission; store tokens encrypted/protected outside `.env` where feasible. |

| Req Name | Direct email sending and richer mail integration |
|---|---|
| Description | Send email directly from ZIMBA or read the user's inbox, rather than only opening a `mailto:` draft. |
| Rationale | Sending on the user's behalf is a high-impact external action; the draft-only design keeps the user in control and avoids storing mail credentials. |
| Status: | Deferred — future release |
| Priority: | Medium |
| Dependencies: | Mail provider authentication (OAuth/SMTP), confirmation and audit design |
| Implementation Notes | Must require page-only confirmation (similar to level 3), show the full recipient/subject/body before sending, and never auto-send. |

| Req Name | Programmatic control of Windows settings values |
|---|---|
| Description | Change Windows settings (for example, turn Bluetooth or Wi-Fi on/off, change brightness) instead of only opening the allowlisted Settings pages. |
| Rationale | Toggling settings through registry or undocumented APIs is device- and version-specific and risks breaking the system; opening the official Settings page is the safe, reliable interpretation of "control supported Windows settings". |
| Status: | Deferred — future release |
| Priority: | Low |
| Dependencies: | Windows API research, per-setting confirmation, rollback design, hardware testing |
| Implementation Notes | Any change must be a separate level 2+ tool with a clear "Sir, can I …?" question and cannot modify arbitrary registry keys. |

| Req Name | Cloud or neural speech recognition and voice models |
|---|---|
| Description | Use improved speech recognition (for example, Whisper) and neural text-to-speech voices instead of the built-in Windows SAPI engine. |
| Rationale | Higher accuracy and voice quality, especially for varied accents, require model downloads or cloud services and more disk/RAM; Windows SAPI keeps voice fully offline with no model distribution. |
| Status: | Deferred — future release |
| Priority: | Medium |
| Dependencies: | Local model runtime or cloud speech service, privacy review, model packaging |
| Implementation Notes | Keep SAPI as the offline default; make any cloud speech opt-in with clear disclosure; preserve the live "hearing" stream and "mute" behaviour. |

| Req Name | Automatic backup and restore |
|---|---|
| Description | Scheduled automatic backup of the SQLite database, configuration and app overrides, with a restore command. |
| Rationale | Manual copy while the service is stopped is sufficient for a single-user local tool in this release; automatic backup needs a chosen destination and retention policy. |
| Status: | Deferred — future release |
| Priority: | Low |
| Dependencies: | Backup location policy, SQLite backup API, retention rules |
| Implementation Notes | Use SQLite's online backup API; exclude logs by default; protect backups because `.env` and the token are contained. |

| Req Name | Multi-user accounts and remote access |
|---|---|
| Description | Support several user profiles, authentication, and access from another device on the network. |
| Rationale | ZIMBA is designed for a single local user on a trusted PC; remote access would require a different security architecture (TLS, user authentication, authorisation) and was not requested. |
| Status: | Deferred — future release (subject to security architecture approval) |
| Priority: | Low |
| Dependencies: | e-GA security architecture review, authentication design, TLS termination |
| Implementation Notes | Would require per-user permission levels, per-user confirmation channels, encrypted transport and a new threat model; loopback-only binding must remain the default. |

| Req Name | Native Windows installer and automatic updates |
|---|---|
| Description | Package ZIMBA as an MSI/EXE installer with start-menu shortcuts and an automatic update mechanism. |
| Rationale | The PowerShell setup/start scripts and `start.bat` already provide a working one-step setup and run experience; signing and update infrastructure are out of scope for this release. |
| Status: | Deferred — future release |
| Priority: | Low |
| Dependencies: | Code-signing certificate, packaging tooling, update signing and verification |
| Implementation Notes | The installer must keep `.env` and user data on upgrade and must not silently change permission or safe-folder settings. |

# APPENDICES

## Appendix I — Requirements Traceability Matrix

Every functional requirement in this SRS maps to implemented code and automated tests (or, for the
launcher script, to a syntax check and a first-run manual check). "Tests" refers to files under
`backend/tests/` unless stated otherwise.

| Req ID | Requirement | Implementation (primary components) | Verification |
|---|---|---|---|
| ZIMBA-VOC-001 | Wake word or 3-clap wake with "Welcome Sir" greeting | `app/audio/voice.py`, `app/audio/claps.py`, `scripts/speech_host.ps1`, `app/config.py`, `backend/calibrate.py`, page wake hint | `test_claps.py`, `test_voice.py`, `test_ai.py` |
| ZIMBA-VOC-002 | Live recognized-word streaming into editable input, no auto-send | `scripts/speech_host.ps1`, `app/audio/voice.py`, `frontend/app.js` | `test_voice.py` |
| ZIMBA-VOC-003 | Mute/unmute spoken replies by keyword, button and API | `app/audio/voice.py`, `app/tools/control.py`, `app/ai/rules.py`, `app/main.py`, `frontend/app.js` | `test_voice.py`, `test_windows_tools.py`, `test_ai.py` |
| ZIMBA-VOC-004 | Male voice preference | `scripts/speech_host.ps1`, `app/audio/host.py`, `frontend/app.js`, `app/config.py` | `test_voice.py`; PowerShell parser check |
| ZIMBA-APP-001 | Scan installed Windows applications | `app/tools/apps.py`, `app/tools/builtin.py`, `app/main.py` | `test_tools.py` |
| ZIMBA-APP-002 | Open a requested application by name | `app/tools/builtin.py`, `app/tools/apps.py`, `app/ai/rules.py` | `test_tools.py` |
| ZIMBA-APP-003 | List running applications and close an app after permission | `app/tools/processes.py`, `app/ai/rules.py` | `test_processes.py` |
| ZIMBA-WEB-001 | Web search | `app/tools/web.py`, `app/ai/rules.py` | `test_web.py`, `test_ai.py` |
| ZIMBA-WEB-002 | Fetch a public web page safely (SSRF guard) | `app/tools/web.py` | `test_web.py` |
| ZIMBA-WEB-003 | Open a web address in the default browser | `app/tools/windows.py`, `app/ai/rules.py` | `test_windows_tools.py` |
| ZIMBA-PC-001 | Open supported Windows Settings pages | `app/tools/windows.py`, `app/ai/rules.py` | `test_windows_tools.py` |
| ZIMBA-PC-002 | System information and current time | `app/tools/builtin.py` | `test_tools.py` |
| ZIMBA-FS-001 | List, search and read inside safe folders | `app/tools/builtin.py`, `app/tools/files.py`, path guard | `test_tools.py`, `test_files_tools.py` |
| ZIMBA-FS-002 | Create a folder or file after permission | `app/tools/builtin.py`, `app/tools/manager.py` | `test_tools.py`, `test_ai.py`, `test_files_tools.py` |
| ZIMBA-FS-003 | Move, copy or rename inside safe folders after permission | `app/tools/files.py`, `app/tools/manager.py` | `test_files_tools.py` |
| ZIMBA-FS-004 | Organize a folder by file type | `app/tools/files.py` | `test_files_tools.py` |
| ZIMBA-FS-005 | Delete a single file (level 3, click-only) | `app/tools/builtin.py`, `app/ai/orchestrator.py`, `frontend/app.js` | `test_tools.py`, `test_ai.py`, `test_shell.py` |
| ZIMBA-SHL-001 | Run PowerShell or Command Prompt task (level 3) | `app/tools/shell.py`, `app/ai/orchestrator.py`, `app/tools/manager.py`, `frontend/app.js` | `test_shell.py`, `test_ai.py` |
| ZIMBA-PRM-001 | Level 2 "Sir, can I …?" question and "so" confirmation | `app/tools/manager.py`, `app/security/permissions.py`, `app/ai/orchestrator.py`, `frontend/app.js` | `test_ai.py`, `test_security.py`, `test_api.py` |
| ZIMBA-PRM-002 | Click-only confirmation for level 3 actions | `app/security/permissions.py`, `app/ai/orchestrator.py`, `app/tools/manager.py`, `frontend/app.js` | `test_shell.py`, `test_ai.py`, `test_security.py` |
| ZIMBA-CAL-001 | Add a local calendar event | `app/tools/calendar.py`, `app/memory/store.py`, `app/ai/rules.py` | `test_calendar.py`, `test_ai.py` |
| ZIMBA-CAL-002 | List upcoming calendar events | `app/tools/calendar.py`, `app/memory/store.py` | `test_calendar.py` |
| ZIMBA-CAL-003 | Set a reminder | `app/tools/builtin.py`, `app/ai/rules.py`, `app/main.py` | `test_tools.py`, `test_api.py` |
| ZIMBA-CAL-004 | Remember, list and forget information (no secrets) | `app/tools/builtin.py`, `app/memory/store.py`, `app/main.py` | `test_tools.py`, `test_api.py` |
| ZIMBA-MAIL-001 | Draft an email in the default mail client (never sent) | `app/tools/email.py`, `app/ai/rules.py` | `test_windows_tools.py`, `test_ai.py` |
| ZIMBA-BAT-001 | Low-battery charger reminder below 10% | `app/services/battery.py`, `app/main.py`, `frontend/app.js` | `test_battery.py`, `test_api.py` |
| ZIMBA-OPS-001 | One-step start via `start.bat` | `start.bat`, `scripts/start.ps1`, `scripts/run.ps1`, `scripts/setup.ps1` | PowerShell parser check; first-run manual check (see Appendix V) |
| ZIMBA-OPS-002 | Load and validate configuration from `.env` | `app/config.py`, `backend/.env.example`, `app/main.py` | `test_config_store_audit.py` |
| ZIMBA-OPS-003 | Download the SRS and change log (PDF, Word, Markdown) | `app/main.py` (`/api/docs`, `/api/docs/{filename}`), `frontend/app.js`, `frontend/index.html`, `scripts/export_docs.py`, `docs/ZIMBA_SRS.*`, `docs/CHANGES.*` | `test_api.py`; `node --check frontend/app.js`; DOCX XML integrity check; PDF page render check |

User-interface requirements (ZIMBA-UI-001 to ZIMBA-UI-010) are implemented in `frontend/index.html`,
`frontend/app.js` and `frontend/styles.css`, and are partially covered by the API/voice tests and the
`node --check` syntax check; visual and interaction behaviour needs a real browser check (Appendix V).

## Appendix II — Tool Catalogue and Permission Levels

| Tool | Level | Confirmation | Summary |
|---|---:|---|---|
| `get_time` | 0 | Not required | Current local date and time |
| `get_system_information` | 0 | Not required | CPU, memory, disk, battery and network summary |
| `list_applications` | 0 | Not required | List applications ZIMBA may open |
| `search_files` | 0 | Not required | Search file/folder names inside safe folders |
| `read_file` | 0 | Not required | Read a text file inside safe folders |
| `list_directory` | 0 | Not required | List contents of a safe folder |
| `list_running_apps` | 0 | Not required | List user applications (filtered) |
| `list_upcoming_events` | 0 | Not required | Upcoming local calendar events |
| `list_memories` | 0 | Not required | List saved memories |
| `open_application` | 1 | Not required | Open a registered application by name |
| `set_reminder` | 1 | Not required | Remind the user after N minutes |
| `remember` | 1 | Not required | Save a fact the user explicitly asked to remember (secrets refused) |
| `forget_memory` | 1 | Not required | Delete a saved memory by ID |
| `open_windows_setting` | 1 | Not required | Open an allowlisted Windows Settings page |
| `open_website` | 1 | Not required | Open an http/https address in the default browser |
| `web_search` | 1 | Not required | Search the web (DuckDuckGo Lite) |
| `web_fetch` | 1 | Not required | Read a public page's text for the AI model (SSRF-guarded) |
| `set_voice_muted` | 1 | Not required | Mute or unmute spoken replies |
| `add_calendar_event` | 1 | Not required | Add a local calendar event |
| `draft_email` | 1 | Not required | Open a `mailto:` email draft (never sent) |
| `create_folder` | 2 | "Sir, can I …?" — click or "so" | Create a folder inside a safe folder |
| `create_file` | 2 | "Sir, can I …?" — click or "so" | Create a new text file (never overwrite) |
| `move_path` | 2 | "Sir, can I …?" — click or "so" | Move a file/folder inside safe folders (no overwrite) |
| `copy_path` | 2 | "Sir, can I …?" — click or "so" | Copy a file/folder inside safe folders (no overwrite) |
| `rename_path` | 2 | "Sir, can I …?" — click or "so" | Rename a file/folder inside safe folders (no overwrite) |
| `organize_folder` | 2 | "Sir, can I …?" — click or "so" | Group loose files into type subfolders (max 500) |
| `close_application` | 2 | "Sir, can I …?" — click or "so" | Close a user application (system/ZIMBA refused) |
| `delete_file` | 3 | Page Confirm click only; "so" refused | Permanently delete one file inside a safe folder |
| `run_shell` | 3 | Page Confirm click only; "so" refused | Run a PowerShell or Command Prompt command |

## Appendix III — Configuration Reference

All settings are read from `backend\.env` (see `backend\.env.example`). Values outside the allowed
range cause the service to refuse to start with a clear error.

| Setting (environment variable) | Default | Allowed / format | Effect |
|---|---|---|---|
| `ZIMBA_HOST` | `127.0.0.1` | loopback address | Service bind address (remote use is out of scope) |
| `ZIMBA_PORT` | `8000` | 1–65535 | Local page and API port |
| `ZIMBA_API_TOKEN` | generated in `data\.api_token` | at least 16 characters | Token required in `X-ZIMBA-Token` |
| `ZIMBA_ALLOWED_HOSTS` | loopback hosts (`127.0.0.1`, `localhost`, `[::1]` with the port) | comma-separated; `*` forbidden | Accepted `Host` headers |
| `ZIMBA_SAFE_DIRS` | `Documents\ZIMBA` | folder list | Root folders file tools may access |
| `ZIMBA_DATA_DIR` / `ZIMBA_LOGS_DIR` | `data\` / `logs\` | folder path | SQLite, token and log locations |
| `ZIMBA_RATE_LIMIT` | `60` | 1–10000 per minute | Limit on interactive API routes per client |
| `ZIMBA_MAX_PERMISSION_LEVEL` | `3` | 0–3 | Highest tool level ZIMBA may run |
| `ZIMBA_CONFIRM_FROM_LEVEL` | `2` | 2 or 3 | Ask before level 2 and 3, or only level 3 |
| `ZIMBA_CONFIRM_TTL` | `120` | 10–900 seconds | Lifetime of a confirmation token |
| `ZIMBA_MAX_STEPS` | `4` | 1–10 | Maximum agent loop steps per message |
| `ZIMBA_MAX_SECONDS` | `30` | 5–300 seconds | Maximum agent loop time per message |
| `AI_PROVIDER` | `offline` | `offline`, `openai`, `anthropic`, `ollama` | AI mode (offline rules or provider) |
| `AI_API_KEY` | empty | required for `openai`/`anthropic` | Provider secret (never logged) |
| `AI_MODEL` / `AI_BASE_URL` | provider defaults | model name / URL | AI model and endpoint |
| `ZIMBA_VOICE` | `auto` | `auto`, `on`, `off` | Voice mode (`auto` = on for Windows) |
| `ZIMBA_WAKE_WORDS` | `zimba, zimbah, zeemba, simba, zumba` | comma-separated plain words | Wake words |
| `ZIMBA_WAKE_CONFIDENCE` | `0.6` | 0–1 | Minimum confidence for wake recognition |
| `ZIMBA_WAKE_GREETING` | `Welcome Sir` | 1–80 characters, one line | Spoken wake greeting |
| `ZIMBA_VOICE_GENDER` | `male` | `male`, `female`, `any` | Offline SAPI voice preference |
| `ZIMBA_CLAP_WAKE` | `on` | `on` / `off` | Enable clap wake |
| `ZIMBA_CLAP_COUNT` | `3` | 1–5 | Claps in a row needed to wake |
| `ZIMBA_CLAP_LEVEL` | `0.05` | 0.005–0.9 | Minimum loudness that counts as a clap |
| `ZIMBA_COMMAND_SECONDS` | `8` | 3–30 seconds | Time to wait for a command after waking |
| `ZIMBA_AWAKE_SECONDS` | `30` | 5–600 seconds | Time to stay awake after the last utterance |
| `ZIMBA_SCAN_APPS` | `on` | `on` / `off` | Scan Start Menu/Desktop shortcuts and uninstall registry entries |
| `ZIMBA_SHELL_TIMEOUT` | `30` | 1–120 seconds | Default and maximum shell command time |
| `ZIMBA_BATTERY_WATCH` | `on` | `on` / `off` | Enable low-battery monitoring |
| `ZIMBA_BATTERY_THRESHOLD` | `10` | 1–50 percent | Percentage below which the charger reminder fires |
| `ZIMBA_BATTERY_POLL_SECONDS` | `30` | 5–3600 seconds | Battery sampling interval |

## Appendix IV — Local API Endpoints

All routes are served on `http://127.0.0.1:<ZIMBA_PORT>`. Except for `/api/health`, the page and
static assets, every route requires the header `X-ZIMBA-Token: <api-token>`.

| Method | Path | Token | Rate-limited | Purpose |
|---|---|---|---|---|
| GET | `/` | No (serves the page, CSP headers, embeds the token for the page script) | No | Chat/control page |
| GET | `/frontend/*` | No | No | Frontend JS/CSS assets (no-store cache) |
| GET | `/api/health` | No | No | Status, version and active AI provider name |
| POST | `/api/chat` | Yes | Yes | Send a message and receive the reply (and confirmation payload if any) |
| POST | `/api/confirm` | Yes | Yes | Approve or deny a pending action token (`approve` true/false) |
| GET | `/api/tools` | Yes | No | List tools with levels and schemas |
| GET | `/api/notifications` | Yes | No | Due reminders |
| GET | `/api/memories` | Yes | No | List stored memories |
| DELETE | `/api/memories/{memory_id}` | Yes | Yes | Forget a memory by ID |
| GET | `/api/audit?limit=50` | Yes | No | Recent audit entries (1–200) |
| GET | `/api/voice/status` | Yes | No | Voice state, mute, clap count, gender, event sequence |
| GET | `/api/voice/events?after=0&wait=15` | Yes | No | Long-poll ordered events (wait 0–25 s) |
| POST | `/api/voice/wake` | Yes | Yes | Wake by page button |
| POST | `/api/voice/sleep` | Yes | Yes | Put voice to sleep |
| POST | `/api/voice/say` | Yes | Yes | Speak text (queued to the speech host) |
| POST | `/api/voice/stop` | Yes | Yes | Stop current speech |
| POST | `/api/voice/listening` | Yes | Yes | Turn microphone listening on or off |
| POST | `/api/voice/muted` | Yes | Yes | Mute or unmute spoken replies (`{"muted": true\|false}`); 409 if voice disabled |
| GET | `/api/battery` | Yes | No | Latest battery status (availability, percent, charging, low, threshold, notified, message, checked_at) |
| GET | `/api/docs` | Yes | No | List downloadable documents (SRS, change log) with available formats, sizes and URLs |
| GET | `/api/docs/{filename}` | Yes | No | Download an allowlisted document (`ZIMBA_SRS` or `CHANGES` as `.pdf`, `.docx` or `.md`) as an attachment; 404 otherwise |

## Appendix V — Verification and Open Items

**Verification performed in the development workspace (23 December 2026):**

| Check | Command (working directory) | Result |
|---|---|---|
| Backend automated suite | `..\.venv\Scripts\python.exe -m pytest` (`backend/`) | 303 collected, **299 passed, 4 skipped** (skips are platform/privilege-dependent and pre-existing) |
| New/updated suites | `test_web.py`, `test_shell.py`, `test_windows_tools.py`, `test_files_tools.py`, `test_processes.py`, `test_calendar.py`, `test_battery.py`; extended `test_ai.py`, `test_api.py`, `test_voice.py`, `test_tools.py`, `test_claps.py` (including `/api/docs` listing, attachment headers, auth and traversal rejection) | Included in the result above |
| Frontend syntax | `node --check frontend/app.js` (project root) | Passed |
| PowerShell launcher scripts | `[System.Management.Automation.Language.Parser]::ParseFile(...)` for `scripts\start.ps1`, `run.ps1`, `setup.ps1`, `speech_host.ps1` | All parsed without errors |
| Configuration example | `backend\.env.example` documents all settings and ranges | Reviewed against `config.py` |
| Document export | `python scripts\export_docs.py` | `docs/ZIMBA_SRS.pdf` (45 pages), `docs/ZIMBA_SRS.docx`, `docs/CHANGES.pdf` (10 pages), `docs/CHANGES.docx` written; DOCX ZIP/XML integrity checked; PDF pages rendered and inspected (no text outside margins) |

**Items not verified in the workspace (require the target Windows PC and hardware):**

1. Real microphone clap detection at three claps and real SAPI wake-word recognition.
2. Real SAPI `SpeechHypothesized` "hearing" streaming and selection of a male SAPI voice in `speech_host.ps1` (the script was syntax-checked and the protocol is unit-tested with a fake host).
3. Real battery sensor readings and the low-battery reminder on a laptop.
4. Real application scanning on a full desktop and launching `.lnk` shortcuts.
5. Real PowerShell / Command Prompt execution approved through the page Confirm button (handler logic is tested with a fake `Popen`).
6. The updated page in a real browser: streaming transcript display, focus/"Check the words" state, card settlement, battery banner, Voice button, Documents download buttons and responsive layout (no browser visual preview was run here).
7. Local calendar/reminder persistence across a real service restart (store logic is unit-tested with a temporary database).
8. Opening the generated `.docx` files in Microsoft Word and the `.pdf` files in a desktop PDF viewer (a rendered-page inspection and XML/ZIP integrity check were run here).

All operating-system and network calls in the automated tests are mocked or isolated; the
traceability matrix (Appendix I) lists the corresponding test files. Hardware and browser checks
should be recorded against this appendix during acceptance testing.

## Document Control

| VERSION | NAME | DOCUMENT NO. | COMMENT | DATE |
|---|---|---|---|---|
| 1.0 | ZIMBA Project Team | ZIMBA/SRS/001 | Initial issue. Defines ZIMBA requirements for the 23 December 2026 reinvention release in the e-GA SRS format: wake greeting "Welcome Sir" on the wake word or three claps, installed-application scanning and opening, web search and safe page reading, local PC interaction (Windows settings, files/folders, running applications, websites, calendar, email drafts and information organization), level 2 permission questions confirmed by "so", level 3 PowerShell/Command Prompt with page-click-only confirmation, male voice preference, live recognized-word streaming with no auto-send, the "mute" keyword, low-battery charger reminder below 10%, one-step start via `start.bat`, and downloadable PDF/Word/Markdown copies of this SRS and the change log from the page. Includes UI/interface requirements, general and non-functional requirements, deferred requirements, traceability, tool catalogue, configuration reference and API summary. | 23 December 2026 |

*— End of Document —*

