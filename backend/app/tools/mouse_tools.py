"""
Mouse automation (spec sections 14-15).

Uses pyautogui for reliable cross-platform mouse control. All coordinates
are validated before execution. Duration adds human-like smoothness.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.tools.registry import Tool, ToolResult

logger = logging.getLogger("nova.tools.mouse")

# Hard bounds to prevent the agent from moving the mouse off-screen
_SCREEN_W = 3840
_SCREEN_H = 2160


def _clamp(val: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, val))


def _get_pyautogui():
    try:
        import pyautogui  # type: ignore[import]
        pyautogui.FAILSAFE = True  # Move to top-left corner to abort
        pyautogui.PAUSE = 0.05    # Small natural delay between actions
        return pyautogui
    except ImportError:
        raise RuntimeError("pyautogui is not installed. Run: pip install pyautogui")


class MouseMove(Tool):
    name = "mouse_move"
    description = "Move the mouse to absolute screen coordinates."
    parameters = {
        "type": "object",
        "properties": {
            "x": {"type": "integer"},
            "y": {"type": "integer"},
            "duration": {"type": "number", "description": "Move duration in seconds (default 0.3)."},
        },
        "required": ["x", "y"],
    }
    timeout_s = 10.0

    async def run(self, x: int, y: int, duration: float = 0.3) -> ToolResult:
        loop = asyncio.get_event_loop()
        x, y = _clamp(x, 0, _SCREEN_W), _clamp(y, 0, _SCREEN_H)
        await loop.run_in_executor(None, lambda: _get_pyautogui().moveTo(x, y, duration=duration))
        return ToolResult(True, self.name, message=f"Mouse moved to ({x}, {y}).")


class MouseClick(Tool):
    name = "mouse_click"
    description = "Click the mouse at given coordinates (or current position if none given)."
    parameters = {
        "type": "object",
        "properties": {
            "x": {"type": "integer"},
            "y": {"type": "integer"},
            "button": {"type": "string", "enum": ["left", "right", "middle"], "description": "Default: left."},
            "clicks": {"type": "integer", "description": "Number of clicks (default 1)."},
        },
        "required": [],
    }
    timeout_s = 10.0

    async def run(self, x: int | None = None, y: int | None = None,
                  button: str = "left", clicks: int = 1) -> ToolResult:
        loop = asyncio.get_event_loop()
        pag = _get_pyautogui()
        if x is not None and y is not None:
            x, y = _clamp(x, 0, _SCREEN_W), _clamp(y, 0, _SCREEN_H)
            await loop.run_in_executor(None, lambda: pag.click(x, y, button=button, clicks=clicks))
            return ToolResult(True, self.name, message=f"Clicked {button} at ({x}, {y}) × {clicks}.")
        else:
            await loop.run_in_executor(None, lambda: pag.click(button=button, clicks=clicks))
            pos = pag.position()
            return ToolResult(True, self.name, message=f"Clicked {button} at current position {pos}.")


class MouseDoubleClick(Tool):
    name = "mouse_double_click"
    description = "Double-click at given coordinates."
    parameters = {
        "type": "object",
        "properties": {
            "x": {"type": "integer"},
            "y": {"type": "integer"},
        },
        "required": ["x", "y"],
    }
    timeout_s = 10.0

    async def run(self, x: int, y: int) -> ToolResult:
        loop = asyncio.get_event_loop()
        x, y = _clamp(x, 0, _SCREEN_W), _clamp(y, 0, _SCREEN_H)
        await loop.run_in_executor(None, lambda: _get_pyautogui().doubleClick(x, y))
        return ToolResult(True, self.name, message=f"Double-clicked at ({x}, {y}).")


class MouseRightClick(Tool):
    name = "mouse_right_click"
    description = "Right-click at given coordinates."
    parameters = {
        "type": "object",
        "properties": {
            "x": {"type": "integer"},
            "y": {"type": "integer"},
        },
        "required": ["x", "y"],
    }
    timeout_s = 10.0

    async def run(self, x: int, y: int) -> ToolResult:
        loop = asyncio.get_event_loop()
        x, y = _clamp(x, 0, _SCREEN_W), _clamp(y, 0, _SCREEN_H)
        await loop.run_in_executor(None, lambda: _get_pyautogui().rightClick(x, y))
        return ToolResult(True, self.name, message=f"Right-clicked at ({x}, {y}).")


class MouseDrag(Tool):
    name = "mouse_drag"
    description = "Drag from one coordinate to another."
    parameters = {
        "type": "object",
        "properties": {
            "from_x": {"type": "integer"},
            "from_y": {"type": "integer"},
            "to_x": {"type": "integer"},
            "to_y": {"type": "integer"},
            "duration": {"type": "number"},
        },
        "required": ["from_x", "from_y", "to_x", "to_y"],
    }
    timeout_s = 15.0

    async def run(self, from_x: int, from_y: int, to_x: int, to_y: int, duration: float = 0.5) -> ToolResult:
        loop = asyncio.get_event_loop()
        pag = _get_pyautogui()
        from_x, from_y = _clamp(from_x, 0, _SCREEN_W), _clamp(from_y, 0, _SCREEN_H)
        to_x, to_y = _clamp(to_x, 0, _SCREEN_W), _clamp(to_y, 0, _SCREEN_H)
        await loop.run_in_executor(None, lambda: pag.drag(from_x, from_y, to_x, to_y, duration=duration))
        return ToolResult(True, self.name, message=f"Dragged ({from_x},{from_y}) → ({to_x},{to_y}).")


class MouseScroll(Tool):
    name = "mouse_scroll"
    description = "Scroll the mouse wheel at the current position."
    parameters = {
        "type": "object",
        "properties": {
            "clicks": {"type": "integer", "description": "Positive=up, negative=down."},
        },
        "required": ["clicks"],
    }
    timeout_s = 5.0

    async def run(self, clicks: int) -> ToolResult:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: _get_pyautogui().scroll(clicks))
        return ToolResult(True, self.name, message=f"Scrolled {clicks} clicks.")


class MousePosition(Tool):
    name = "mouse_position"
    description = "Get current mouse cursor position."
    parameters = {"type": "object", "properties": {}, "required": []}
    timeout_s = 5.0

    async def run(self) -> ToolResult:
        pos = _get_pyautogui().position()
        return ToolResult(True, self.name, message=f"Mouse at ({pos.x}, {pos.y}).",
                          data={"x": pos.x, "y": pos.y})


def build_mouse_tools() -> list[Tool]:
    return [
        MouseMove(),
        MouseClick(),
        MouseDoubleClick(),
        MouseRightClick(),
        MouseDrag(),
        MouseScroll(),
        MousePosition(),
    ]
