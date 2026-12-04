"""Audit script: check which backend imports work and which fail."""
import importlib
import sys

modules = [
    # Core
    "fastapi", "uvicorn", "openai", "pydantic", "psutil", "websockets",
    "dotenv",
    # Voice
    "faster_whisper", "edge_tts", "sounddevice", "numpy", "pyperclip",
    # Browser
    "playwright",
    # Screen + input
    "pyautogui", "mss", "PIL",
    # App modules
    "app.main", "app.agent.core", "app.agent.task_manager",
    "app.core.config", "app.llm.provider", "app.llm.nvidia_provider",
    "app.llm.router", "app.llm.embedding",
    "app.memory.manager", "app.security.risk",
    "app.tools.registry", "app.tools.terminal_tools", "app.tools.file_tools",
    "app.tools.windows_tools", "app.tools.system_tools", "app.tools.browser_tools",
    "app.tools.mouse_tools", "app.tools.keyboard_tools", "app.tools.screen_tools",
    "app.tools.memory_tools", "app.tools.process_tools", "app.core.verification",
    "app.voice.pipeline", "app.voice.stt", "app.voice.tts", "app.voice.wakeword",
    "app.voice.audio",
]

ok, fail = [], []
for m in modules:
    try:
        importlib.import_module(m)
        ok.append(m)
    except Exception as e:
        fail.append((m, f"{type(e).__name__}: {e}"))

print("=== OK ===")
for m in ok:
    print(f"  [OK] {m}")
print("\n=== FAILED ===")
for m, e in fail:
    print(f"  [FAIL] {m}: {e}")
print(f"\nSummary: {len(ok)} ok, {len(fail)} failed")