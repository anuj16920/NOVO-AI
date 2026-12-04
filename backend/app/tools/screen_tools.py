"""
Screen capture (spec sections 12-13).

Provides take_screenshot() which captures the full desktop using mss
(fast, multi-monitor). Also includes a vision analyzer that sends the
screenshot to the Nemotron multimodal model for visual grounding.
"""
from __future__ import annotations

import asyncio
import base64
import logging
import tempfile
from pathlib import Path
from typing import Any

from app.tools.registry import Tool, ToolResult

logger = logging.getLogger("nova.tools.screen")


def _capture_screen_bytes() -> bytes:
    """Capture the primary screen as PNG bytes using mss."""
    try:
        import mss  # type: ignore[import]
        import mss.tools
    except ImportError:
        raise RuntimeError("mss is not installed. Run: pip install mss")

    with mss.mss() as sct:
        monitor = sct.monitors[1]  # primary monitor
        sct_img = sct.grab(monitor)
        return mss.tools.to_png(sct_img.rgb, sct_img.size)


class TakeScreenshot(Tool):
    name = "take_screenshot"
    description = (
        "Capture the current desktop screen. Returns a base64-encoded PNG. "
        "Use when you need to visually inspect the screen."
    )
    parameters = {"type": "object", "properties": {}, "required": []}
    timeout_s = 5.0

    async def run(self) -> ToolResult:
        loop = asyncio.get_event_loop()
        try:
            png_bytes = await loop.run_in_executor(None, _capture_screen_bytes)
            b64 = base64.b64encode(png_bytes).decode()
            return ToolResult(
                True, self.name,
                message="Screenshot captured.",
                data={"screenshot_b64": b64, "format": "png"},
            )
        except Exception as e:
            return ToolResult(False, self.name, error_type="capture_failed", message=str(e))


class AnalyzeScreen(Tool):
    """
    Takes a screenshot and asks the LLM to describe / analyze it.
    This is wired to the global agent LLM instance via a callable injected at startup.
    """
    name = "analyze_screen"
    description = (
        "Take a screenshot and analyze it using AI vision. Provide a question or task. "
        "Returns a description of what is visible on screen."
    )
    parameters = {
        "type": "object",
        "properties": {
            "question": {"type": "string", "description": "What to look for or analyze on screen."},
        },
        "required": ["question"],
    }
    timeout_s = 30.0

    def __init__(self, llm_analyze_fn):
        self._analyze = llm_analyze_fn

    async def run(self, question: str) -> ToolResult:
        loop = asyncio.get_event_loop()
        try:
            png_bytes = await loop.run_in_executor(None, _capture_screen_bytes)
            b64 = base64.b64encode(png_bytes).decode()
        except Exception as e:
            return ToolResult(False, self.name, error_type="capture_failed", message=str(e))

        try:
            analysis = await self._analyze(question, b64)
            return ToolResult(
                True, self.name,
                message=analysis,
                data={"question": question},
            )
        except Exception as e:
            return ToolResult(False, self.name, error_type="vision_failed", message=str(e))


def build_screen_tools(llm_analyze_fn=None) -> list[Tool]:
    tools: list[Tool] = [TakeScreenshot()]
    if llm_analyze_fn:
        tools.append(AnalyzeScreen(llm_analyze_fn))
    return tools
