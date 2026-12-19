"""Repair action registry with allowlist verification."""

from typing import Callable, Awaitable, Dict, List
from src.protocol import RepairAction, RepairActionResult


class RepairRegistry:
    """Registry of allowed repair actions with handlers."""

    def __init__(self, allowlist: List[RepairAction]):
        self.allowlist: Dict[str, RepairAction] = {a.id: a for a in allowlist}
        self.handlers: Dict[str, Callable[[RepairAction], Awaitable[RepairActionResult]]] = {}

    def register(self, action_type: str, handler: Callable[[RepairAction], Awaitable[RepairActionResult]]) -> None:
        """Register a handler for an action type."""
        self.handlers[action_type] = handler

    async def execute(self, action_id: str, approval_token: str) -> RepairActionResult:
        """Execute a repair action after verifying it's in the allowlist and has valid approval."""
        action = self.allowlist.get(action_id)
        if not action:
            raise ValueError(f"Action {action_id} not in allowlist")

        if action.approval_token != approval_token:
            raise ValueError("Invalid approval token")

        handler = self.handlers.get(action.action_type)
        if not handler:
            raise ValueError(f"No handler registered for action type: {action.action_type}")

        return await handler(action)

    def is_allowed(self, action_id: str) -> bool:
        """Check if an action is in the allowlist."""
        return action_id in self.allowlist

    def get_action(self, action_id: str) -> RepairAction | None:
        """Get action from allowlist by ID."""
        return self.allowlist.get(action_id)