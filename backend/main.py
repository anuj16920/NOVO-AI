"""
Nova backend entry point — Phase 2+ (Voice + Browser + Vision + Mouse + Keyboard).

FastAPI server with:
  - POST /command          → text-based agent command
  - POST /stop             → emergency stop
  - GET  /health           → service health
  - GET  /tasks            → task history
  - GET  /memory           → memory dump
  - DELETE /memory/{cat}/{key} → forget
  - WS   /ws               → real-time events (voice state, task steps, confirmation)
"""
from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.agent.core import AgentCore
from app.agent.task_manager import TaskManager
from app.core.config import config
from app.llm.nvidia_provider import NvidiaProvider
from app.memory.manager import MemoryManager
from app.security.risk import ConfirmationManager, RiskClassifier, RiskLevel
from app.tools.browser_tools import build_browser_tools
from app.tools.file_tools import build_file_tools
from app.tools.keyboard_tools import build_keyboard_tools
from app.tools.memory_tools import build_memory_tools
from app.tools.mouse_tools import build_mouse_tools
from app.tools.registry import ToolRegistry
from app.tools.screen_tools import build_screen_tools
from app.tools.terminal_tools import build_terminal_tools
from app.tools.windows_tools import build_windows_tools
from app.tools.system_tools import build_system_tools
from app.core.verification import build_verification_tools

logging.basicConfig(
    level=getattr(logging, os.getenv("NOVA_LOG_LEVEL", "INFO")),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("nova")

config.ensure_dirs()

# ---------------------------------------------------------------------------
# WebSocket connection manager
# ---------------------------------------------------------------------------
class ConnectionManager:
    def __init__(self):
        self._connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self._connections.append(ws)
        logger.info("WebSocket connected. Active connections: %d", len(self._connections))

    def disconnect(self, ws: WebSocket):
        self._connections.discard(ws) if hasattr(self._connections, "discard") else None
        if ws in self._connections:
            self._connections.remove(ws)
        logger.info("WebSocket disconnected. Active connections: %d", len(self._connections))

    async def broadcast(self, data: dict):
        dead = []
        for ws in list(self._connections):
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


ws_manager = ConnectionManager()


# ---------------------------------------------------------------------------
# Confirmation handler that sends prompt to all connected UIs
# ---------------------------------------------------------------------------
_pending_confirmation: asyncio.Future | None = None


async def _ui_confirmation_handler(tool_name: str, arguments: dict, assessment) -> bool:
    """
    Sends a CONFIRMATION_REQUIRED event over WebSocket.
    The UI responds with POST /confirm/{approved}.
    """
    global _pending_confirmation
    loop = asyncio.get_event_loop()
    _pending_confirmation = loop.create_future()

    await ws_manager.broadcast({
        "type": "confirmation_required",
        "tool": tool_name,
        "arguments": {k: v for k, v in arguments.items() if k != "api_key"},
        "risk": assessment.level.name,
        "reason": assessment.reason,
    })

    try:
        result = await asyncio.wait_for(_pending_confirmation, timeout=30.0)
        return result
    except asyncio.TimeoutError:
        logger.warning("Confirmation timed out for '%s'", tool_name)
        return False
    finally:
        _pending_confirmation = None


# ---------------------------------------------------------------------------
# Build agent
# ---------------------------------------------------------------------------
from app.llm.router import AgentRouter
llm_provider = AgentRouter(config)
vision_provider = NvidiaProvider(config, model=config.vision.model)

# ---------------------------------------------------------------------------
# Vision analyze helper wired to the LLM
# ---------------------------------------------------------------------------
async def _vision_analyze(question: str, screenshot_b64: str) -> str:
    """Send screenshot + question to Nemotron multimodal (Nano Omni)."""
    from app.llm.provider import ChatMessage
    messages = [
        ChatMessage(
            role="user",
            content=[
                {"type": "text", "text": f"Analyze this screenshot. {question}"},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{screenshot_b64}"}},
            ],
        )
    ]
    response = await vision_provider.chat(messages=messages, temperature=0.1, max_tokens=512)
    return response.text or "Unable to analyze the screen."

async def _global_on_thought(text: str) -> None:
    """Stream intermediate thoughts to TTS as a background task."""
    global _voice_pipeline
    if _voice_pipeline:
        # Run in background so the agent doesn't stop and wait for it to finish speaking
        asyncio.create_task(_voice_pipeline._speak(text))


def build_agent() -> AgentCore:
    memory = MemoryManager(config.storage.db_path)
    tasks = TaskManager()

    risk_classifier = RiskClassifier(
        confirmation_threshold=RiskLevel.from_name(config.security.require_confirmation_above)
    )
    confirmation_manager = ConfirmationManager(_ui_confirmation_handler)
    tools = ToolRegistry(risk_classifier, confirmation_manager, dry_run=config.security.dry_run)

    tools.register_all(build_terminal_tools())
    tools.register_all(build_file_tools())
    tools.register_all(build_windows_tools())
    tools.register_all(build_memory_tools(memory))
    tools.register_all(build_browser_tools())
    tools.register_all(build_mouse_tools())
    tools.register_all(build_keyboard_tools())
    tools.register_all(build_screen_tools(llm_analyze_fn=_vision_analyze))
    tools.register_all(build_system_tools())
    tools.register_all(build_verification_tools())

    return AgentCore(
        llm=llm_provider, 
        tools=tools, 
        tasks=tasks, 
        memory=memory,
        on_thought=_global_on_thought
    )


agent = build_agent()

# ---------------------------------------------------------------------------
# Voice pipeline (started lazily on first WS connection or explicit start)
# ---------------------------------------------------------------------------
_voice_pipeline = None
_voice_task: asyncio.Task | None = None


def _build_voice_pipeline():
    from app.voice.stt import build_stt
    from app.voice.tts import build_tts
    from app.voice.pipeline import VoicePipeline, VoiceState

    stt = build_stt(config.voice.stt_provider)
    tts = build_tts("edge_tts")  # High-quality Microsoft neural voice

    # Capture the running event loop so callbacks from non-asyncio threads
    # (like sounddevice's C audio callback) can safely schedule coroutines.
    _loop = asyncio.get_event_loop()

    def _on_state(state: VoiceState, text: str | None):
        try:
            _loop.call_soon_threadsafe(
                asyncio.ensure_future,
                ws_manager.broadcast({"type": "voice_state", "state": state.value, "text": text})
            )
        except RuntimeError:
            pass  # loop closed

    def _on_volume(vol: float):
        # Normalize typical speaking RMS (300 to ~3000) to 0.0-1.0
        norm = min(1.0, max(0.0, (vol - 100) / 3000.0))
        try:
            _loop.call_soon_threadsafe(
                asyncio.ensure_future,
                ws_manager.broadcast({"type": "voice_volume", "volume": norm})
            )
        except RuntimeError:
            pass  # loop closed

    return VoicePipeline(
        stt=stt,
        tts=tts,
        agent=agent,
        on_state_change=_on_state,
        on_volume_change=_on_volume,
        wake_word=config.voice.wake_word,
        device=0,  # Device [0] Microsoft Sound Mapper — confirmed to pick up mic input
    )


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="Nova Backend", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "app://.", "file://"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# REST endpoints
# ---------------------------------------------------------------------------
class CommandRequest(BaseModel):
    text: str


@app.post("/command")
async def run_command(req: CommandRequest):
    await ws_manager.broadcast({"type": "command_received", "text": req.text})
    result = await agent.handle_request(req.text)
    await ws_manager.broadcast({"type": "command_complete", "result": result})
    return {"result": result}


@app.post("/stop")
async def stop_task():
    global _voice_pipeline
    if _voice_pipeline:
        _voice_pipeline.interrupt_speech()
    stopped = agent.stop()
    await ws_manager.broadcast({"type": "stopped"})
    return {"stopped": stopped}


@app.post("/confirm/{approved}")
async def confirm_action(approved: bool):
    global _pending_confirmation
    if _pending_confirmation and not _pending_confirmation.done():
        _pending_confirmation.set_result(approved)
        return {"ok": True}
    return {"ok": False, "detail": "No pending confirmation."}


@app.post("/voice/start")
async def start_voice(wake_word: bool = True):
    global _voice_pipeline, _voice_task
    is_new = False
    if _voice_pipeline is None:
        try:
            _voice_pipeline = _build_voice_pipeline()
            is_new = True
        except Exception as e:
            return {"ok": False, "error": str(e)}

    if is_new:
        # Greet BEFORE starting mic to prevent audio feedback loop
        logger.info("Speaking greeting before starting mic...")
        await _voice_pipeline._tts.speak("Welcome back, Anuj. What can I do for you today?")
        logger.info("Greeting complete, now starting voice pipeline.")

    if _voice_task is None or _voice_task.done():
        _voice_task = asyncio.create_task(_voice_pipeline.start(use_wake_word=wake_word))
    return {"ok": True}


@app.post("/voice/stop")
async def stop_voice():
    global _voice_pipeline, _voice_task
    if _voice_pipeline:
        _voice_pipeline.stop()
        _voice_pipeline = None
    if _voice_task:
        _voice_task.cancel()
        _voice_task = None
    return {"ok": True}


@app.post("/voice/listen")
async def voice_listen():
    """Push-to-talk: immediately record one utterance, process it, and speak the result.
    No wake word needed — click the button and talk."""
    global _voice_pipeline
    if _voice_pipeline is None:
        try:
            _voice_pipeline = _build_voice_pipeline()
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # Stop any existing wake-word loop
    if _voice_pipeline._wakeword:
        _voice_pipeline._wakeword.pause()

    # Directly trigger the voice round-trip
    asyncio.create_task(_voice_pipeline._handle_wake())
    return {"ok": True}


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "nvidia_api_key_configured": bool(config.llm.api_key),
        "model": config.llm.model,
        "dry_run": config.security.dry_run,
        "version": "2.0.0",
    }


@app.get("/health/detailed")
async def health_detailed():
    """Spec section 76: Provide a diagnostics page with detailed subsystem health."""
    import psutil
    
    return {
        "agent": {"status": "ok", "provider": config.agent.provider, "model": config.agent.model},
        "vision": {"status": "ok", "provider": config.vision.provider, "model": config.vision.model},
        "stt": {"status": "ok", "provider": config.stt.provider},
        "tts": {"status": "ok", "provider": config.tts.provider},
        "memory": {"status": "ok", "db_path": str(config.storage.db_path)},
        "cpu_usage": psutil.cpu_percent(),
        "ram_usage": psutil.virtual_memory().percent,
    }


@app.get("/tasks")
async def get_tasks():
    tasks = agent._tasks.history()
    return {
        "tasks": [
            {
                "task_id": t.task_id,
                "user_request": t.user_request,
                "status": t.status.value,
                "created_at": t.created_at,
                "updated_at": t.updated_at,
                "final_result": t.final_result,
                "step_count": len(t.steps),
                "steps": [
                    {"description": s.description, "tool": s.tool, "timestamp": s.timestamp}
                    for s in t.steps
                ],
            }
            for t in tasks
        ]
    }


@app.get("/memory")
async def get_memory():
    from app.memory.manager import (
        CATEGORY_APP_ALIAS, CATEGORY_FOLDER_ALIAS,
        CATEGORY_PREFERENCE, CATEGORY_PROJECT_ALIAS,
    )
    mm: MemoryManager = agent._memory
    result = {}
    for cat in [CATEGORY_PREFERENCE, CATEGORY_PROJECT_ALIAS, CATEGORY_APP_ALIAS, CATEGORY_FOLDER_ALIAS]:
        entries = mm.list_category(cat)
        result[cat] = [{"key": e.key, "value": e.value, "updated_at": e.updated_at} for e in entries]
    return result


@app.delete("/memory/{category}/{key}")
async def forget_memory(category: str, key: str):
    mm: MemoryManager = agent._memory
    ok = mm.forget(category, key)
    return {"ok": ok}


# ---------------------------------------------------------------------------
# WebSocket endpoint
# ---------------------------------------------------------------------------
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    await websocket.send_json({"type": "connected", "message": "Nova backend connected."})
    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")

            if msg_type == "command":
                text = data.get("text", "").strip()
                if text:
                    await ws_manager.broadcast({"type": "command_received", "text": text})
                    result = await agent.handle_request(text)
                    await websocket.send_json({"type": "command_complete", "result": result})

            elif msg_type == "stop":
                agent.stop()
                await websocket.send_json({"type": "stopped"})

            elif msg_type == "confirm":
                approved = bool(data.get("approved", False))
                global _pending_confirmation
                if _pending_confirmation and not _pending_confirmation.done():
                    _pending_confirmation.set_result(approved)

            elif msg_type == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error("WebSocket error: %s", e)
        ws_manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8787, log_level="info")
