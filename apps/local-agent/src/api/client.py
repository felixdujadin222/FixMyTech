"""Cloud API HTTP client."""

import httpx
from typing import List, Optional
from src.api.models import SubmitDiagnosticsRequest, SubmitDiagnosticsResponse, RepairActionResult
from src.knowledge_base.models import AiFinding
from src.protocol import RepairAction


class CloudApiClient:
    """Async HTTP client for communicating with the Cloud API."""

    def __init__(self, base_url: str, device_token: str, timeout: float = 30.0, transport: Optional[httpx.AsyncBaseTransport] = None):
        self.base_url = base_url.rstrip("/")
        self.device_token = device_token
        self.client = httpx.AsyncClient(timeout=timeout, transport=transport)

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.device_token}"} if self.device_token else {}

    async def submit_diagnostics(self, request: SubmitDiagnosticsRequest) -> SubmitDiagnosticsResponse:
        """Submit diagnostic data and findings to Cloud API."""
        # Cloud API expects { description, system_info }
        payload = {
            "description": request.problem_description,
            "system_info": request.diagnostics,
        }
        resp = await self.client.post(
            f"{self.base_url}/api/v1/diagnostics",
            json=payload,
            headers=self._headers(),
        )
        resp.raise_for_status()
        data = resp.json().get("data", resp.json())
        return SubmitDiagnosticsResponse(
            diagnostic_report_id=data.get("diagnostic_report_id") or data.get("diagnostic_id", ""),
            repair_plan_id=data.get("repair_plan_id"),
        )

    async def fetch_allowlist(self) -> List[RepairAction]:
        """Fetch the repair action allowlist from Cloud API."""
        resp = await self.client.get(
            f"{self.base_url}/api/v1/repair-actions/allowlist",
            headers=self._headers(),
        )
        if resp.status_code == 404:
            return []
        resp.raise_for_status()
        return [RepairAction(**a) for a in resp.json()]

    async def report_repair_result(self, action_id: str, result: RepairActionResult) -> None:
        """Report repair action result to Cloud API."""
        resp = await self.client.post(
            f"{self.base_url}/api/v1/repair-actions/{action_id}/result",
            json=result.model_dump(),
            headers=self._headers(),
        )
        resp.raise_for_status()

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()