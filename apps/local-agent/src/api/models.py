"""Cloud API data models."""

from pydantic import BaseModel
from typing import Optional, List, Any
from src.knowledge_base.models import AiFinding


class SubmitDiagnosticsRequest(BaseModel):
    device_id: str
    problem_description: str
    diagnostics: dict[str, Any]
    findings: List[AiFinding]


class SubmitDiagnosticsResponse(BaseModel):
    diagnostic_report_id: str
    repair_plan_id: Optional[str] = None


class RepairActionResult(BaseModel):
    action_id: str
    success: bool
    output: str
    error: Optional[str] = None
    duration_ms: int