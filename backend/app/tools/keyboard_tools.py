"""
Keyboard automation (spec section 15).

Uses pyautogui for typing and pywin32 / keyboard for hotkeys on Windows.
Provides: keyboard_type, keyboard_press, keyboard_hotkey, key_down, key_up.
"""
from __future__ import annotations

import asyncio
import logging

from app.tools.registry import Tool, ToolResult

logger = logging.getLogger("nova.tools.keyboard")

# Keys that pyautogui understands
VALID_KEYS = {
    "enter", "escape", "esc", "tab", "space", "backspace", "delete", "del",
    "up", "down", "left", "right",
    "home", "end", "pageup", "pagedown",
    "f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10", "f11", "f12",
    "ctrl", "alt", "shift", "win", "command", "option",
    "printscreen", "insert", "capslock", "numlock", "scrolllock",
}


def _get_pag():
    try:
        import pyautogui  # type: ignore[import]
        return pyautogui
    except ImportError:
        raise RuntimeError("pyautogui is not installed. Run: pip install pyautogui")


class KeyboardType(Tool):
    name = "keyboard_type"
    description = "Type a string of text as if typing on a keyboard."
    parameters = {
        "type": "object",
        "properties": {
            "text": {"type": "string"},
            "interval": {"type": "number", "description": "Seconds between keystrokes (default 0.02)."},
        },
        "required": ["text"],
    }
    timeout_s = 60.0

    async def run(self, text: str, interval: float = 0.02) -> ToolResult:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: _get_pag().typewrite(text, interval=interval))
        return ToolResult(True, self.name, message=f"Typed {len(text)} chars.")


class KeyboardPress(Tool):
    name = "keyboard_press"
    description = "Press a single key (e.g. 'enter', 'escape', 'tab', 'f5')."
    parameters = {
        "type": "object",
        "properties": {"key": {"type": "string"}},
        "required": ["key"],
    }
    timeout_s = 5.0

    async def run(self, key: str) -> ToolResult:
        loop = asyncio.get_event_loop()
        pag = _get_pag()
        await loop.run_in_executor(None, lambda: pag.press(key))
        return ToolResult(True, self.name, message=f"Pressed key: {key}.")


class KeyboardHotkey(Tool):
    name = "keyboard_hotkey"
    description = (
        "Press a keyboard shortcut (hotkey combination). "
        "Example: keys=['ctrl', 'c'] for copy, keys=['ctrl', 'shift', 'esc'] for Task Manager."
    )
    parameters = {
        "type": "object",
        "properties": {
            "keys": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of keys to press simultaneously, e.g. ['ctrl', 'alt', 'delete'].",
            },
        },
        "required": ["keys"],
    }
    timeout_s = 5.0

    async def run(self, keys: list[str]) -> ToolResult:
        loop = asyncio.get_event_loop()
        pag = _get_pag()
        await loop.run_in_executor(None, lambda: pag.hotkey(*keys))
        return ToolResult(True, self.name, message=f"Hotkey: {' + '.join(keys)}.")


class KeyboardKeyDown(Tool):
    name = "keyboard_key_down"
    description = "Hold a key down (useful for modifier keys before other actions)."
    parameters = {
        "type": "object",
        "properties": {"key": {"type": "string"}},
        "required": ["key"],
    }
    timeout_s = 5.0

    async def run(self, key: str) -> ToolResult:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: _get_pag().keyDown(key))
        return ToolResult(True, self.name, message=f"Key down: {key}.")


class KeyboardKeyUp(Tool):
    name = "keyboard_key_up"
    description = "Release a held key."
    parameters = {
        "type": "object",
        "properties": {"key": {"type": "string"}},
        "required": ["key"],
    }
    timeout_s = 5.0

    async def run(self, key: str) -> ToolResult:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: _get_pag().keyUp(key))
        return ToolResult(True, self.name, message=f"Key up: {key}.")


class ClipboardRead(Tool):
    name = "clipboard_read"
    description = "Read the current contents of the Windows clipboard."
    parameters = {"type": "object", "properties": {}, "required": []}
    timeout_s = 5.0

    async def run(self) -> ToolResult:
        try:
            import pyperclip  # type: ignore[import]
            text = pyperclip.paste()
            return ToolResult(True, self.name, message=f"Clipboard: {text[:200]}", data={"text": text})
        except ImportError:
            return ToolResult(False, self.name, error_type="dependency_missing",
                              message="pyperclip not installed. Run: pip install pyperclip")


class ClipboardWrite(Tool):
    name = "clipboard_write"
    description = "Write text to the Windows clipboard."
    parameters = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    }
    timeout_s = 5.0

    async def run(self, text: str) -> ToolResult:
        try:
            import pyperclip  # type: ignore[import]
            pyperclip.copy(text)
            return ToolResult(True, self.name, message=f"Copied {len(text)} chars to clipboard.")
        except ImportError:
            return ToolResult(False, self.name, error_type="dependency_missing",
                              message="pyperclip not installed. Run: pip install pyperclip")


def build_keyboard_tools() -> list[Tool]:
    return [
        KeyboardType(),
        KeyboardPress(),
        KeyboardHotkey(),
        KeyboardKeyDown(),
        KeyboardKeyUp(),
        ClipboardRead(),
        ClipboardWrite(),
    ]
