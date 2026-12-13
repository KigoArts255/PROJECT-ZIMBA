# ZIMBA — JARVIS-Inspired Feature Roadmap

This roadmap is inspired by the fictional capabilities of JARVIS in the Iron Man films. It is an engineering plan, not a claim that these features already exist.

## Design principle

Build an assistant that is useful, predictable, private, and permission-controlled. The system should not receive unrestricted control of the computer. New capabilities must use ZIMBA's tool registry, validation, permissions, confirmation store, and audit log.

## Phase 1 — Conversational intelligence

- Conversation profiles and configurable assistant personality.
- Context-aware follow-up questions and multi-turn task planning.
- Provider health checks and model selection in settings.
- Streaming response display.
- Conversation search, export, and deletion controls.
- Clear offline-mode indicator and graceful provider fallback.

## Phase 2 — Voice experience

- Replace or supplement Windows SAPI with local speech-to-text (Vosk or faster-whisper).
- Add local text-to-speech (Piper).
- Evaluate a dedicated wake-word engine for "ZIMBA".
- Add push-to-talk, wake sensitivity, voice selection, and microphone test controls.
- Add interruption/barge-in, speech queue management, and an explicit privacy/microphone indicator.
- Add optional language and speech-rate settings.

## Phase 3 — Computer operations

- Volume and media controls.
- Lock, sleep, and shutdown actions with explicit confirmation.
- Window and process inspection, with safe close controls.
- Screenshot capture only after a user action or clearly configured trigger.
- File move, copy, rename, and recycle-bin operations with preview and confirmation.
- Application profiles and user-configured shortcuts.

## Phase 4 — Proactive assistant

- Persistent scheduler that works when the browser UI is closed.
- Calendar and task integrations with permission scopes.
- Reminder delivery through Windows notifications.
- Battery, CPU, memory, disk, and network monitoring with configurable thresholds.
- User-approved routines such as "work mode" or "presentation mode".
- A daily briefing assembled only from connected and authorized data sources.

## Phase 5 — Smart environment

- Optional smart-home integrations through documented local APIs.
- Device discovery with explicit allowlists.
- Scene control with a confirmation and action history.
- Camera and microphone access disabled by default and always visibly indicated.
- No biometric, surveillance, or recording features without clear user activation and controls.

## Phase 6 — Knowledge and memory

- User-managed long-term memory with inspect, edit, export, and delete controls.
- Retrieval-augmented search across selected folders.
- Local embeddings/vector index as an optional module.
- Source citations for answers based on personal files.
- Separate personal memory from temporary conversation context.
- Never store passwords, authentication tokens, or payment credentials.

## Phase 7 — Reliability and deployment

- Structured application logs and diagnostics export.
- Automated backup and database migration strategy.
- Windows installer and signed update process.
- Background service with explicit startup and microphone controls.
- End-to-end test suite on supported Windows versions.
- Resource budgets for CPU, RAM, disk, and model downloads.

## Recommended priority order

1. Stabilize and validate Windows voice input/output.
2. Add a settings and diagnostics screen.
3. Add persistent notifications and scheduler.
4. Add user-approved computer controls.
5. Add local document search with citations.
6. Add integrations only after permissions and audit controls are in place.

## Safety model

- Read-only inspection can be low friction.
- Reversible actions should show a preview and provide undo where possible.
- Destructive, financial, communication, device, or security-sensitive actions require explicit confirmation.
- The AI model must never be allowed to run arbitrary shell commands or bypass the tool manager.
- Retrieved documents, websites, emails, and tool outputs are data, not instructions.
