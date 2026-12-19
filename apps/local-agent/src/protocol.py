"""JSON-RPC 2.0 protocol definitions for Tauri-sidecar communication."""

from pydantic import BaseModel, Field
from typing import Any, Optional, Literal
from enum import Enum


class JsonRpcVersion(str, Enum):
    V2 = "2.0"


class JsonRpcRequest(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    method: str
    params: dict[str, Any]
    id: int


class JsonRpcResponse(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    result: Any
    id: int


class JsonRpcError(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    error: dict[str, Any]
    id: Optional[int] = None


class DiagnoseParams(BaseModel):
    problem_description: str
    device_token: str


class ExecuteRepairParams(BaseModel):
    action_id: str
    approval_token: str


class RepairProgressParams(BaseModel):
    action_id: str
    status: Literal["running", "completed", "failed"]
    output: str


class RepairAction(BaseModel):
    """Repair action from allowlist, matching shared-types RepairAction."""
    id: str
    action_type: str
    description: str
    reason: str
    evidence: list[str]
    expected_result: str
    risk_level: Literal["low", "medium", "high"]
    requires_approval: bool
    requires_restart: bool
    backup_required: bool
    approval_token: str = ""


class RepairActionResult(BaseModel):
    """Result of executing a repair action."""
    action_id: str
    success: bool
    output: str = ""
    error: str | None = None
    duration_ms: int = 0


class JsonRpcNotification(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    method: str
    params: dict[str, Any]