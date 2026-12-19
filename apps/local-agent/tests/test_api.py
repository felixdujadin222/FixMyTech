"""Cloud API client tests pinning the real Cloud API contract.

The Cloud API stores a diagnostic as {description, system_info} and answers
{success: true, data: {diagnostic_id}}. These tests pin that contract at the
HTTP boundary so schema drift on either side fails here, not in production.
"""

import httpx
import json

from src.api.client import CloudApiClient
from src.api.models import RepairActionResult, SubmitDiagnosticsRequest
from src.knowledge_base.models import AiFinding
from src.protocol import RepairAction


def _finding() -> AiFinding:
    return AiFinding(
        id="cpu-high",
        title="High CPU utilization detected",
        description="CPU utilization at 95%",
        severity="high",
        confidence=0.9,
        category="hardware",
        evidence={"cpu.usage_percent": 95},
        suggested_actions=["restart_high_cpu_processes"],
        knowledge_base_ref="high-cpu-usage",
    )


def _client(handler) -> CloudApiClient:
    transport = httpx.MockTransport(handler)
    return CloudApiClient("http://cloud.test", "device-token-abc", transport=transport)


async def test_submit_diagnostics_posts_cloud_contract_and_parses_envelope():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["auth"] = request.headers.get("authorization")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(200, json={"success": True, "data": {"diagnostic_id": "diag-123"}})

    client = _client(handler)
    response = await client.submit_diagnostics(
        SubmitDiagnosticsRequest(
            device_id="dev-1",
            problem_description="Computer is running slow",
            diagnostics={"cpu": {"utilization": 95}},
            findings=[_finding()],
        )
    )

    assert captured["path"] == "/api/v1/diagnostics"
    assert captured["auth"] == "Bearer device-token-abc"
    assert captured["body"] == {
        "description": "Computer is running slow",
        "system_info": {"cpu": {"utilization": 95}},
    }
    assert response.diagnostic_report_id == "diag-123"
    await client.close()


async def test_fetch_allowlist_returns_empty_list_when_cloud_has_no_endpoint():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/repair-actions/allowlist"
        return httpx.Response(404, json={"success": False, "error": {"code": "NOT_FOUND"}})

    client = _client(handler)
    actions = await client.fetch_allowlist()

    assert actions == []
    await client.close()


async def test_fetch_allowlist_parses_actions_returned_by_cloud():
    allowlist = [
        {
            "id": "action-1",
            "action_type": "flush_dns_cache",
            "description": "Flush the DNS resolver cache",
            "reason": "Stale DNS entries",
            "evidence": ["DNS resolution timeout"],
            "expected_result": "DNS resolves again",
            "risk_level": "low",
            "requires_approval": True,
            "requires_restart": False,
            "backup_required": False,
        }
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=allowlist)

    client = _client(handler)
    actions = await client.fetch_allowlist()

    assert len(actions) == 1
    assert actions[0].id == "action-1"
    assert actions[0].action_type == "flush_dns_cache"
    assert actions[0].risk_level == "low"
    await client.close()


async def test_report_repair_result_posts_to_result_endpoint():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(200, json={"success": True})

    client = _client(handler)
    result = RepairActionResult(
        action_id="action-1",
        success=True,
        output="DNS cache flushed",
        duration_ms=120,
    )

    await client.report_repair_result("action-1", result)

    assert captured["path"] == "/api/v1/repair-actions/action-1/result"
    assert captured["body"]["action_id"] == "action-1"
    assert captured["body"]["success"] is True
    assert captured["body"]["output"] == "DNS cache flushed"
    await client.close()