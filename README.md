# Nova — Personal Autonomous Computer Agent

## What this is

This is a **working foundation**, not the full 100-section spec built in one
pass. Building a complete Windows voice-driven computer-control agent
(speech pipeline, full Windows/browser/mouse/keyboard automation, Electron
UI, wake-word, memory, security, testing, docs) correctly is a multi-week
engineering project. What's here is architected the way the full system
should be, and every piece that's included is real, tested code — not
scaffolding that pretends to work.

## What's implemented (Phase 1 — backend core)

- `LLMProvider` abstraction + `NvidiaProvider` (NVIDIA NIM, OpenAI-compatible
  API, tool-calling, retries, timeout handling)
- `ToolRegistry` — validates schema/arguments, runs risk classification,
  requires confirmation for risky calls, enforces timeouts, never lets a
  tool exception crash the agent
- `RiskClassifier` + `ConfirmationManager` — SAFE/LOW/MEDIUM/HIGH/CRITICAL,
  with pattern-based escalation (e.g. `rm -rf`, bulk deletes)
- `AgentCore` — the understand → plan → tool call → observe → verify loop,
  with a hard iteration cap so it can never loop forever, and no fabricated
  "Done" unless a tool actually returned success
- `TaskManager` — task lifecycle, per-step trace, cancellation
- `MemoryManager` — SQLite-backed aliases ("my hospital project" → path)
- Real tools: terminal execution (PowerShell/cmd/bash), filesystem
  (list/search/create/move/delete), Windows app open + process
  list/terminate, memory remember/recall/forget
- A FastAPI server (`main.py`) exposing `/command`, `/stop`, `/health`
- Tests for the security-critical path (risk classification + confirmation
  gating) — verified to actually block a denied delete and actually execute
  an approved one

## What's NOT built yet (by design, not by accident)

- Voice: STT (Whisper), wake-word detection, TTS — needs a mic on real
  hardware to build/tune properly
- Browser automation (Playwright tools) — straightforward to add on top of
  the existing `Tool` base class, same pattern as `file_tools.py`
- Mouse/keyboard/screen-capture/visual grounding — needs Windows + `pywin32`
  / `pyautogui`, can't be developed or tested in this sandboxed environment
- The Electron + React desktop UI (orb, live agent panel, confirmation
  modal, history, settings)
- The real `ConfirmationManager` handler — right now it logs and **denies**
  any risky action by default (safe default) until it's wired to a UI/voice
  prompt over IPC or a websocket

## Why it's structured this way

Every module boundary in the spec (`AgentCore` never touches the OS
directly; `ToolRegistry` is the only thing that executes anything; the LLM
provider is swappable) is real in this code, not aspirational — so the
next phases (voice, browser, Electron) plug into existing seams instead of
requiring a rewrite.

## Setup

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example ..\.env
# edit .env and set NVIDIA_API_KEY
python main.py
```

Then, from another terminal:

```powershell
curl -X POST http://127.0.0.1:8787/command -H "Content-Type: application/json" -d "{\"text\": \"list the files in the current directory\"}"
```

Because no confirmation UI is wired up yet, anything above LOW risk (e.g.
deleting a file) will currently be safely denied with a log message
explaining why — that's intentional until Phase 3 (UI) connects a real
confirmation handler.

## Suggested build order

1. **This backend** — done, add more tools (browser via Playwright next)
2. **A minimal confirmation channel** — even a plain terminal `y/n` prompt
   swapped in for `_default_confirmation_handler` unblocks testing MEDIUM+
   risk actions end-to-end
3. **Electron + React shell** — orb, activity panel, confirmation modal,
   talking to this FastAPI server over HTTP/websocket
4. **Voice loop** — wake word → STT → `/command` → TTS response
5. **Visual computer control** — screenshot + mouse/keyboard, gated behind
   the deterministic-tools-first hierarchy already encoded in the agent
   prompt

## Project structure

```
nova/
├── backend/
│   ├── app/
│   │   ├── core/        # config
│   │   ├── agent/       # AgentCore, TaskManager
│   │   ├── llm/         # LLMProvider, NvidiaProvider
│   │   ├── tools/        # ToolRegistry + concrete tools
│   │   ├── security/     # RiskClassifier, ConfirmationManager
│   │   └── memory/        # SQLite MemoryManager
│   ├── tests/
│   ├── requirements.txt
│   └── main.py
├── desktop/               # Electron/React UI (not yet built)
├── .env.example
└── README.md
```
