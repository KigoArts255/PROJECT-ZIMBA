# ZIMBA Re-engineering Report

**Revision:** 1.1 — Frontend modernization and compatibility pass  
**Date:** 27 November 2026  
**Scope:** Existing ZIMBA Offline source archive

## 1. Objective

Modernize the user interface into a JARVIS-inspired command environment while preserving the existing backend, voice, AI, memory, security, and tool contracts. This revision deliberately avoids replacing working modules merely for stylistic reasons.

## 2. Source audit

The archive was extracted and reviewed across:

- `frontend/index.html`, `frontend/styles.css`, `frontend/app.js`
- FastAPI application and configuration
- AI provider adapters and orchestration
- Tool manager and built-in tools
- SQLite memory and reminder store
- Voice service, audio host, event hub, and wake detection
- Permission policy, confirmation store, audit logger
- Existing backend test suite and startup scripts

### Baseline result

The supplied backend test suite passed before the frontend changes: **140 tests passed** in the available execution environment.

This result verifies the tested backend behavior only. It does not prove that Windows SAPI, physical microphone input, real wake-word recognition, external AI keys, or every Windows application integration work on the user's computer.

## 3. Changes made

### 3.1 `frontend/index.html`

- Rebuilt the page structure into a command workspace with a top status bar, conversation area, system overview, activity ledger, and message composer.
- Preserved the existing JavaScript integration IDs:
  - `status-mark`, `status-text`, `banner`, `banner-text`, `banner-close`
  - `transcript`, `empty`, `ledger`, `ledger-empty`, `composer`, `input`, `send`, `mic`
  - `speak-toggle`, `listen-toggle`, `stop-speaking`
- Preserved the `.conversation` hook used by the existing scroll behavior.
- Kept scripts and styles in external files to remain compatible with the backend Content Security Policy.
- Added a local clock display and accessible labels.

### 3.2 `frontend/styles.css`

- Replaced the previous visual styling with a responsive dark command-console interface.
- Used graphite, deep navy, cyan, and restrained amber accents; no purple palette.
- Added a CSS-rendered assistant core/orbit motif and restrained state animations.
- Added responsive layouts for desktop, tablet, and mobile.
- Added visible keyboard focus, reduced-motion support, loading skeletons, confirmation styling, and error-state styling.
- Removed external font imports so the interface does not need a third-party font request and remains visually usable offline.

### 3.3 `frontend/app.js`

- Preserved existing chat, tool ledger, confirmation, voice, reminder, and API behavior.
- Added a live local clock.
- Added an activity-ledger counter.
- Updated microphone and voice-reply toggles to update their state labels without replacing their nested markup.
- Kept model and tool output rendered through `textContent`, not HTML parsing.
- Preserved the backend's token header and endpoint contracts.

### 3.4 Backend

No backend module was replaced in this revision. The current architecture already separates AI reasoning, tool validation, permission enforcement, confirmation, execution, memory, and audit logging. Keeping these boundaries avoids a risky rewrite and preserves the existing tests.

## 4. Verification performed

| Check | Result |
|---|---|
| Backend pytest suite before changes | Passed — 140 tests |
| Backend pytest suite after changes | Passed — 140 tests |
| JavaScript syntax (`node --check`) | Passed |
| JavaScript DOM ID references vs. HTML | Passed — no missing IDs |
| Duplicate HTML IDs | None found |
| External URL references in frontend CSS | None found |
| Existing API route names | Preserved |
| Existing backend permission architecture | Preserved |

## 5. Important runtime limitations

- The offline voice host uses Windows speech components. It must be tested on the target Windows machine with a working microphone and audio output.
- Browser speech recognition is only a fallback and may use a remote browser service; it is not guaranteed to be offline.
- The existing README and handoff describe limitations around wake-word accuracy, real Windows SAPI behavior, and unimplemented advanced automation.
- The system overview labels describe the existing architecture; they are not live hardware telemetry.
- A passing automated test suite is not a substitute for a manual end-to-end Windows test.

## 6. Rollback

The previous frontend source files are retained in the `_original_backup` directory in this development package. To roll back the frontend, copy the original `index.html`, `styles.css`, and `app.js` back into `frontend/`.

## 7. Next engineering phase

Implement one feature at a time through the existing tool architecture. Every computer-control feature must have:

1. A Pydantic argument model with strict validation.
2. A permission level.
3. A confirmation step for high-impact actions.
4. A constrained handler that does not execute arbitrary model-generated shell text.
5. Audit logging.
6. Unit and security tests.
7. User-facing documentation and an explicit settings control where appropriate.


---

# Revision 1.2: Home Screen fusion (10 December 2026)

**Scope:** `frontend/` only. No backend file was changed.

## What was fused

The new "ZIMBA Home Screen" design (orb HUD: asleep, listening, thinking, speaking) is now the real frontend and is
wired to the existing API. The previous v1.1 console is kept in `_original_backup/frontend_v1.1/` for rollback.

| Design element | Now driven by |
|---|---|
| Orb state `asleep` | voice enabled, mic on, not awake (backend `/api/voice/status` + events) |
| Orb state `listening` | `wake` event, or the browser recognizer when there is no offline speech engine |
| Orb state `thinking` | a `/api/chat` request in flight |
| Orb state `speaking` | `speech_start` / `speech_done` events (or browser speech synthesis) |
| New state `idle` | no voice system, mic off, backend offline, or a reply being read |
| Caption (word-by-word) | the real reply from `/api/chat`, `/api/confirm` and reminders |
| Command bar + suggestion chips | `/api/chat` (chips use phrases the offline rules understand) |
| Mic button | `/api/voice/wake` and `/api/voice/sleep` (browser recognizer as fallback) |
| "Offline ready" pill | `/api/health` (shows the provider name when an AI provider is set) |
| "Mic on/off" pill | `/api/voice/listening` |

## What the design did not have, and was added so no function was lost

- **Confirmation card** for Level 3 actions (delete). Confirm/Cancel buttons call `/api/confirm`. It expires on
  the backend's timer and says so. Voice never confirms.
- **Activity drawer** (header button): the action ledger (tool, status, level, time) and the conversation history.
- **Voice replies** toggle, **Stop speaking** button, error banner, reminder delivery (`/api/notifications`), offline
  and reconnect handling, long-reply scrolling.

## What was removed from the design

- The "Preview" state buttons and the demo conversation (they would fight the real state).
- Google Fonts links. The Content-Security-Policy (`style-src 'self'`) blocks them and ZIMBA is offline-first.
  Font stacks fall back to Segoe UI / system fonts; Chakra Petch, Manrope and IBM Plex Mono are used if installed.
- Inline `<style>` and `<script>`, and `innerHTML`. All CSS and JS are in `/static`, and model text is written
  with `textContent` only.

## Verification performed

| Check | Result |
|---|---|
| `node --check frontend/app.js` | Passed |
| DOM ids used by `app.js` vs `index.html`; duplicate ids | None missing, none duplicated |
| Inline style/script/handlers, external URLs, `innerHTML`/`eval` | None |
| Headless Chromium against a stand-in server with the same routes, token header and CSP as `main.py` | 48 of 48 checks passed (boot states, wake/sleep/heard events, typed commands, confirm and cancel, expiry, long replies, HTML-injection text, backend down and back, reminders, drawer keyboard handling, mobile width, zero CSP violations, zero console errors) |
| Backend pytest suite | **Not re-run in the sandbox** (its dependencies could not be installed there). No backend file changed. Run `scripts\test.ps1` on your PC to confirm 140 passing. |

## Still needs a real Windows test

Microphone and the Windows speech engine were not available to this check. The orb's speaking motion follows a
word-timed estimate (the backend sends no audio level); `window.zimbaOrb.setLevel(0..1)` is there for a real level later.
