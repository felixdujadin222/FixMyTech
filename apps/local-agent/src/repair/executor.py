"""Repair action executor with progress notifications."""

from typing import Callable, Awaitable
from src.repair.actions.registry import RepairRegistry
from src.protocol import RepairActionResult, RepairProgressParams


class RepairExecutor:
    """Executes repair actions and sends progress notifications."""

    def __init__(
        self,
        registry: RepairRegistry,
        notify: Callable[[str, dict], Awaitable[None]]
    ):
        self.registry = registry
        self.notify = notify

    async def execute(self, action_id: str, approval_token: str) -> RepairActionResult:
        """Execute a repair action with progress notifications."""
        # Send starting notification
        await self.notify("repair_progress", {
            "action_id": action_id,
            "status": "running",
            "output": "Starting repair action...",
        })

        try:
            result = await self.registry.execute(action_id, approval_token)

            # Send completion notification
            await self.notify("repair_progress", {
                "action_id": action_id,
                "status": "completed" if result.success else "failed",
                "output": result.output if result.success else (result.error or "Unknown error"),
            })

            return result

        except Exception as e:
            # Send failure notification
            await self.notify("repair_progress", {
                "action_id": action_id,
                "status": "failed",
                "output": str(e),
            })
            raise