"""Tests for repair action registry and executor."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.repair.actions.registry import RepairRegistry
from src.repair.executor import RepairExecutor
from src.protocol import RepairAction, RepairActionResult


@pytest.fixture
def sample_allowlist():
    """Create a sample allowlist for testing."""
    return [
        RepairAction(
            id="action-1",
            action_type="flush_dns_cache",
            description="Flush DNS cache",
            reason="DNS resolution issues",
            evidence=["dns_servers empty"],
            expected_result="DNS cache cleared",
            risk_level="low",
            requires_approval=True,
            requires_restart=False,
            backup_required=False,
            approval_token="valid-token-123",
        ),
        RepairAction(
            id="action-2",
            action_type="clear_temp_files",
            description="Clear temporary files",
            reason="Low disk space",
            evidence=["disk usage 96%"],
            expected_result="Temp files cleared",
            risk_level="low",
            requires_approval=True,
            requires_restart=False,
            backup_required=False,
            approval_token="valid-token-456",
        ),
    ]


@pytest.fixture
def registry(sample_allowlist):
    """Create a registry with sample allowlist."""
    reg = RepairRegistry(sample_allowlist)

    # Register mock handlers
    async def mock_handler(action: RepairAction) -> RepairActionResult:
        return RepairActionResult(
            action_id=action.id,
            success=True,
            output="Mock success",
            duration_ms=100,
        )

    async def failing_handler(action: RepairAction) -> RepairActionResult:
        return RepairActionResult(
            action_id=action.id,
            success=False,
            output="",
            error="Mock failure",
            duration_ms=50,
        )

    reg.register("flush_dns_cache", mock_handler)
    reg.register("clear_temp_files", mock_handler)
    reg.register("failing_action", failing_handler)

    return reg


@pytest.mark.asyncio
async def test_registry_allows_valid_action(registry):
    """Test registry allows valid action with correct approval token."""
    result = await registry.execute("action-1", "valid-token-123")

    assert result.success is True
    assert result.action_id == "action-1"
    assert result.output == "Mock success"


@pytest.mark.asyncio
async def test_registry_rejects_invalid_approval_token(registry):
    """Test registry rejects action with invalid approval token."""
    with pytest.raises(ValueError, match="Invalid approval token"):
        await registry.execute("action-1", "wrong-token")


@pytest.mark.asyncio
async def test_registry_rejects_unknown_action(registry):
    """Test registry rejects action not in allowlist."""
    with pytest.raises(ValueError, match="not in allowlist"):
        await registry.execute("unknown-action", "any-token")


@pytest.mark.asyncio
async def test_registry_rejects_unregistered_handler(registry):
    """Test registry rejects action with no handler."""
    # Add action to allowlist but don't register handler
    from src.protocol import RepairAction
    action = RepairAction(
        id="action-3",
        action_type="unregistered_type",
        description="Test",
        reason="Test",
        evidence=[],
        expected_result="Test",
        risk_level="low",
        requires_approval=True,
        requires_restart=False,
        backup_required=False,
        approval_token="token",
    )
    registry.allowlist["action-3"] = action

    with pytest.raises(ValueError, match="No handler registered"):
        await registry.execute("action-3", "token")


@pytest.mark.asyncio
async def test_executor_sends_progress_notifications(registry):
    """Test executor sends progress notifications."""
    notifications = []

    async def capture_notify(method: str, params: dict):
        notifications.append((method, params))

    executor = RepairExecutor(registry, capture_notify)
    result = await executor.execute("action-1", "valid-token-123")

    assert result.success is True
    assert len(notifications) == 2

    # Check first notification (running)
    assert notifications[0][0] == "repair_progress"
    assert notifications[0][1]["action_id"] == "action-1"
    assert notifications[0][1]["status"] == "running"

    # Check second notification (completed)
    assert notifications[1][0] == "repair_progress"
    assert notifications[1][1]["action_id"] == "action-1"
    assert notifications[1][1]["status"] == "completed"
    assert notifications[1][1]["output"] == "Mock success"


@pytest.mark.asyncio
async def test_executor_sends_failure_notification(registry):
    """Test executor sends failure notification when handler returns failure."""
    notifications = []

    async def capture_notify(method: str, params: dict):
        notifications.append((method, params))

    executor = RepairExecutor(registry, capture_notify)

    # Execute action with failing handler (returns success=False)
    registry.allowlist["action-fail"] = RepairAction(
        id="action-fail",
        action_type="failing_action",
        description="Test",
        reason="Test",
        evidence=[],
        expected_result="Test",
        risk_level="low",
        requires_approval=True,
        requires_restart=False,
        backup_required=False,
        approval_token="token",
    )

    result = await executor.execute("action-fail", "token")

    # Should return failure result but not raise
    assert result.success is False
    assert result.error == "Mock failure"

    # Should have running and failed notifications
    assert len(notifications) == 2
    assert notifications[0][1]["status"] == "running"
    assert notifications[1][1]["status"] == "failed"
    assert "Mock failure" in notifications[1][1]["output"]


@pytest.mark.asyncio
async def test_registry_is_allowed(registry):
    """Test is_allowed method."""
    assert registry.is_allowed("action-1") is True
    assert registry.is_allowed("unknown") is False


@pytest.mark.asyncio
async def test_registry_get_action(registry):
    """Test get_action method."""
    action = registry.get_action("action-1")
    assert action is not None
    assert action.id == "action-1"

    assert registry.get_action("unknown") is None