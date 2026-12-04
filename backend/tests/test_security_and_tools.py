import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from app.security.risk import ConfirmationManager, RiskClassifier, RiskLevel
from app.tools.file_tools import CreateDirectory, DeleteFile
from app.tools.registry import ToolRegistry


def test_risk_classifier_flags_destructive_commands():
    rc = RiskClassifier()
    assessment = rc.classify_tool_call("run_terminal_command", {"command": "rm -rf /"})
    assert assessment.level == RiskLevel.CRITICAL
    assert assessment.requires_confirmation


def test_risk_classifier_low_risk_readonly_command():
    rc = RiskClassifier()
    assessment = rc.classify_tool_call("run_terminal_command", {"command": "git status"})
    assert assessment.level == RiskLevel.LOW


def test_bulk_delete_escalates_to_critical():
    rc = RiskClassifier()
    assessment = rc.classify_tool_call("delete_file", {"path": "x", "count": 500})
    assert assessment.level == RiskLevel.CRITICAL


@pytest.mark.asyncio
async def test_registry_denies_without_confirmation(tmp_path):
    async def always_deny(name, args, assessment):
        return False

    registry = ToolRegistry(
        RiskClassifier(confirmation_threshold=RiskLevel.LOW),
        ConfirmationManager(always_deny),
    )
    target = tmp_path / "f.txt"
    target.write_text("hello")
    registry.register(DeleteFile())

    result = await registry.execute("delete_file", {"path": str(target)})
    assert result.success is False
    assert result.error_type == "confirmation_denied"
    assert target.exists()  # nothing was actually deleted


@pytest.mark.asyncio
async def test_registry_executes_after_approval(tmp_path):
    async def always_approve(name, args, assessment):
        return True

    registry = ToolRegistry(
        RiskClassifier(confirmation_threshold=RiskLevel.HIGH),
        ConfirmationManager(always_approve),
    )
    registry.register(CreateDirectory())

    new_dir = tmp_path / "AI Projects"
    result = await registry.execute("create_directory", {"path": str(new_dir)})
    assert result.success is True
    assert new_dir.exists()


@pytest.mark.asyncio
async def test_registry_rejects_missing_required_argument():
    registry = ToolRegistry(
        RiskClassifier(),
        ConfirmationManager(lambda *a: asyncio.sleep(0, result=True)),
    )
    registry.register(CreateDirectory())
    result = await registry.execute("create_directory", {})
    assert result.success is False
    assert result.error_type == "invalid_arguments"


@pytest.mark.asyncio
async def test_registry_unknown_tool():
    registry = ToolRegistry(RiskClassifier(), ConfirmationManager(lambda *a: asyncio.sleep(0, result=True)))
    result = await registry.execute("delete_the_internet", {})
    assert result.success is False
    assert result.error_type == "unknown_tool"
