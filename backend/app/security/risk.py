"""
RiskClassifier + ConfirmationManager (spec sections 36-40).

Every tool call passes through here before it is allowed to execute.
No tool call reaches the OS without going through classify() first.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Any, Awaitable, Callable


class RiskLevel(enum.IntEnum):
    SAFE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

    @classmethod
    def from_name(cls, name: str) -> "RiskLevel":
        return cls[name.upper()]


@dataclass
class RiskAssessment:
    level: RiskLevel
    reason: str
    requires_confirmation: bool


# Per-tool static base risk. Individual tools can escalate this at call time
# based on arguments (e.g. deleting 1 file vs. deleting a whole tree).
TOOL_BASE_RISK: dict[str, RiskLevel] = {
    # Terminal
    "run_terminal_command": RiskLevel.LOW,  # escalated dynamically, see terminal_tools
    "open_terminal": RiskLevel.SAFE,
    # Filesystem
    "list_directory": RiskLevel.SAFE,
    "search_files": RiskLevel.SAFE,
    "read_file": RiskLevel.SAFE,
    "create_directory": RiskLevel.LOW,
    "create_file": RiskLevel.LOW,
    "write_file": RiskLevel.LOW,
    "move_file": RiskLevel.LOW,
    "copy_file": RiskLevel.LOW,
    "delete_file": RiskLevel.HIGH,
    "delete_directory": RiskLevel.HIGH,
    # Windows / apps
    "open_application": RiskLevel.SAFE,
    "close_application": RiskLevel.LOW,
    "terminate_process": RiskLevel.MEDIUM,
    "shutdown_system": RiskLevel.CRITICAL,
    "restart_system": RiskLevel.CRITICAL,
    "lock_computer": RiskLevel.LOW,
    # Browser
    "browser_open": RiskLevel.SAFE,
    "browser_navigate": RiskLevel.SAFE,
    "browser_click": RiskLevel.LOW,
    "browser_type": RiskLevel.LOW,
    "browser_submit_form": RiskLevel.MEDIUM,
    # Input
    "mouse_click": RiskLevel.LOW,
    "keyboard_type": RiskLevel.LOW,
    "keyboard_hotkey": RiskLevel.LOW,
    # Screen
    "take_screenshot": RiskLevel.SAFE,
}

# High-risk shell command fragments (spec section 10). Substring match is
# intentionally conservative -- false positives are safe (extra confirmation),
# false negatives are not.
DESTRUCTIVE_COMMAND_MARKERS = [
    "rm -rf", "rd /s", "del /f", "del /s", "format ", "diskpart",
    "shutdown", "reg delete", "net user", "mkfs", "> /dev/",
    "Remove-Item -Recurse -Force",
]


class RiskClassifier:
    def __init__(self, confirmation_threshold: RiskLevel = RiskLevel.MEDIUM):
        self._threshold = confirmation_threshold

    def classify_tool_call(self, tool_name: str, arguments: dict[str, Any]) -> RiskAssessment:
        base = TOOL_BASE_RISK.get(tool_name, RiskLevel.MEDIUM)
        level = base
        reason = f"default risk for tool '{tool_name}'"

        if tool_name == "run_terminal_command":
            cmd = str(arguments.get("command", ""))
            if any(marker.lower() in cmd.lower() for marker in DESTRUCTIVE_COMMAND_MARKERS):
                level = RiskLevel.CRITICAL
                reason = "command matches a known destructive pattern"
            elif any(kw in cmd.lower() for kw in ("install", "uninstall", "git pull", "git push")):
                level = RiskLevel.MEDIUM
                reason = "command modifies installed packages or remote state"
            else:
                level = RiskLevel.LOW
                reason = "read-only or informational command"

        if tool_name in ("delete_file", "delete_directory"):
            count = int(arguments.get("count", 1) or 1)
            if count > 50:
                level = RiskLevel.CRITICAL
                reason = f"bulk delete of {count} items"

        return RiskAssessment(
            level=level,
            reason=reason,
            requires_confirmation=level >= self._threshold,
        )


ConfirmationHandler = Callable[[str, dict[str, Any], RiskAssessment], Awaitable[bool]]


class ConfirmationManager:
    """
    Bridges risky tool calls to a UI or voice confirmation prompt.
    The actual prompt implementation (Electron modal / voice) is injected
    as a handler; this class just enforces that risky calls cannot proceed
    without going through it.
    """

    def __init__(self, handler: ConfirmationHandler):
        self._handler = handler

    async def confirm(
        self, tool_name: str, arguments: dict[str, Any], assessment: RiskAssessment
    ) -> bool:
        if not assessment.requires_confirmation:
            return True
        # Never infer consent from ambiguous input -- the handler must return
        # an explicit True/False from a real user decision.
        return await self._handler(tool_name, arguments, assessment)
