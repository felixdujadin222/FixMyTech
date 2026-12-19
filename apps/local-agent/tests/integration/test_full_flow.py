"""End-to-end integration test simulating Tauri -> sidecar -> Cloud API flow.

Spawns the local agent sidecar (src/main.py) as a subprocess and communicates
with it over stdio using JSON-RPC 2.0, while the Cloud API is mocked with a
real local HTTP server that the sidecar subprocess can reach over TCP.
Covers:

1. diagnose: submit problem description + device token, collect diagnostics,
   match knowledge base, submit to Cloud API, return findings + report id.
2. execute_repair: execute an allowlisted repair action with approval token,
   send progress notifications, report result to Cloud API, return result.
"""

import asyncio
import json
import os
import subprocess
import sys

import aiohttp.web
import pytest

from src.protocol import RepairAction


SIDECAR_ENTRY = os.path.join(os.path.dirname(__file__), "..")

ALLOWLIST = [
    {
        "id": "action-flush-dns",
        "action_type": "flush_dns_cache",
        "description": "Flush the DNS resolver cache",
        "reason": "Stale DNS entries causing resolution failures",
        "evidence": ["dns_servers empty"],
        "expected_result": "DNS resolves again",
        "risk_level": "low",
        "requires_approval": True,
        "requires_restart": False,
        "backup_required": False,
        "approval_token": "dns-token-123",
    },
    {
        "id": "action-clear-temp",
        "action_type": "clear_temp_files",
        "description": "Clear temporary files to free disk space",
        "reason": "Disk usage at 96%",
        "evidence": ["disk.usage_percent > 90"],
        "expected_result": "Temp files cleared",
        "risk_level": "low",
        "requires_approval": False,
        "requires_restart": False,
        "backup_required": False,
        "approval_token": "",
    },
]


class MockCloudServer:
    """Real local HTTP server simulating the Cloud API, reachable by the sidecar subprocess."""

    def __init__(self):
        self.captured = {"allowlist": None, "diagnostics": None, "repair_results": []}
        self.runner = None
        self.base_url = None

    async def start(self):
        app = aiohttp.web.Application()
        app.router.add_get("/api/v1/repair-actions/allowlist", self._handle_allowlist)
        app.router.add_post("/api/v1/diagnostics", self._handle_diagnostics)
        app.router.add_post(r"/api/v1/repair-actions/{action_id}/result", self._handle_result)
        self.runner = aiohttp.web.AppRunner(app)
        await self.runner.setup()
        site = aiohttp.web.TCPSite(self.runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        self.base_url = f"http://127.0.0.1:{port}"
        return self

    async def stop(self):
        if self.runner:
            await self.runner.cleanup()

    async def _handle_allowlist(self, request):
        self.captured["allowlist"] = "requested"
        return aiohttp.web.json_response(ALLOWLIST)

    async def _handle_diagnostics(self, request):
        self.captured["diagnostics"] = await request.json()
        return aiohttp.web.json_response(
            {"success": True, "data": {"diagnostic_id": "diag-integration-1"}}
        )

    async def _handle_result(self, request):
        self.captured["repair_results"].append(await request.json())
        return aiohttp.web.json_response({"success": True})


class SidecarProcess:
    """Wrapper around the sidecar subprocess speaking JSON-RPC over stdio."""

    def __init__(self, server: MockCloudServer):
        self.server = server
        self.proc: subprocess.Popen | None = None
        self._reader_task: asyncio.Task | None = None
        self._responses: asyncio.Queue = asyncio.Queue()
        self._notifications: asyncio.Queue = asyncio.Queue()
        self._buffer = ""

    async def start(self) -> None:
        env = dict(os.environ)
        env["FIXMYTECH_CLOUD_API_BASE_URL"] = self.server.base_url
        self.proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "src.main",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )
        self._reader_task = asyncio.create_task(self._pump_stdout())
        asyncio.create_task(self._pump_stderr())

    async def _pump_stdout(self) -> None:
        assert self.proc and self.proc.stdout
        while True:
            line = await self.proc.stdout.readline()
            if not line:
                break

            line_str = line.decode("utf-8", errors="replace").strip()
            if not line_str:
                continue

            self._buffer += line_str + "\n"
            try:
                msg = json.loads(line_str)
            except json.JSONDecodeError:
                continue
            if "method" in msg and "id" not in msg:
                # Notification
                await self._notifications.put(msg)
            else:
                await self._responses.put(msg)

    async def _pump_stderr(self) -> None:
        assert self.proc and self.proc.stderr
        while True:
            line = await self.proc.stderr.readline()
            if not line:
                break

    async def _send(self, payload: dict) -> None:
        assert self.proc and self.proc.stdin
        data = (json.dumps(payload) + "\n").encode("utf-8")
        self.proc.stdin.write(data)
        await self.proc.stdin.drain()

    async def request(self, method: str, params: dict, request_id: int = 1) -> dict:
        await self._send(
            {"jsonrpc": "2.0", "method": method, "params": params, "id": request_id}
        )
        # Wait for a matching response
        deadline = asyncio.get_running_loop().time() + 30
        while True:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise TimeoutError(f"Timed out waiting for response to {method}")
            try:
                msg = await asyncio.wait_for(
                    self._responses.get(), timeout=min(5, remaining)
                )
            except asyncio.TimeoutError:
                continue
            if msg.get("id") == request_id:
                return msg
            # Not our response; keep waiting.

    async def notifications(self) -> list:
        """Drain all pending notifications."""
        out = []
        while True:
            try:
                out.append(self._notifications.get_nowait())
            except asyncio.QueueEmpty:
                break
        return out

    async def stop(self) -> None:
        if self._reader_task:
            self._reader_task.cancel()
        if self.proc:
            try:
                self.proc.stdin.close()
            except Exception:
                pass
            self.proc.terminate()
            try:
                await asyncio.wait_for(self.proc.wait(), timeout=5)
            except asyncio.TimeoutError:
                self.proc.kill()


@pytest.mark.asyncio
async def test_full_diagnose_and_repair_flow():
    """Simulate Tauri -> sidecar -> Cloud API full flow."""
    server = await MockCloudServer().start()
    sidecar = SidecarProcess(server)
    try:
        await sidecar.start()
        await asyncio.sleep(0.5)  # let the sidecar initialize

        # --- Step 1: diagnose ---
        resp = await sidecar.request(
            "diagnose",
            {
                "problem_description": "My computer is slow and DNS resolution fails",
                "device_token": "device-token-abc",
            },
            request_id=1,
        )

        assert "error" not in resp, f"diagnose returned error: {resp.get('error')}"
        result = resp["result"]
        assert "findings" in result
        assert result["diagnostic_report_id"] == "diag-integration-1"
        assert len(result["findings"]) > 0, "Expected at least one KB finding"

        # Cloud API was called with the right shape
        assert server.captured["diagnostics"] is not None
        assert server.captured["diagnostics"]["description"] == (
            "My computer is slow and DNS resolution fails"
        )
        assert "system_info" in server.captured["diagnostics"]

        # --- Step 2: execute_repair (allowlisted action with valid token) ---
        resp = await sidecar.request(
            "execute_repair",
            {
                "action_id": "action-clear-temp",
                "approval_token": "",
            },
            request_id=2,
        )

        assert "error" not in resp, f"execute_repair returned error: {resp.get('error')}"
        result = resp["result"]
        assert result["action_id"] == "action-clear-temp"
        assert result["success"] is True
        assert result["output"]

        # Progress notifications were sent (running + completed)
        notifs = await sidecar.notifications()
        progress = [n for n in notifs if n.get("method") == "repair_progress"]
        statuses = [n["params"]["status"] for n in progress]
        assert "running" in statuses
        assert "completed" in statuses

        # Result reported to Cloud API
        assert len(server.captured["repair_results"]) == 1
        assert server.captured["repair_results"][0]["action_id"] == "action-clear-temp"
        assert server.captured["repair_results"][0]["success"] is True

    finally:
        await sidecar.stop()
        await server.stop()


@pytest.mark.asyncio
async def test_execute_repair_rejects_invalid_token():
    """execute_repair with a wrong approval token is rejected."""
    server = await MockCloudServer().start()
    sidecar = SidecarProcess(server)
    try:
        await sidecar.start()
        await asyncio.sleep(0.5)

        resp = await sidecar.request(
            "execute_repair",
            {"action_id": "action-flush-dns", "approval_token": "wrong-token"},
            request_id=3,
        )

        assert "error" in resp
        assert resp["error"]["code"] == -32603  # internal error from exception

    finally:
        await sidecar.stop()
        await server.stop()


@pytest.mark.asyncio
async def test_unknown_method_returns_method_not_found():
    """Calling an unknown JSON-RPC method returns -32601."""
    server = await MockCloudServer().start()
    sidecar = SidecarProcess(server)
    try:
        await sidecar.start()
        await asyncio.sleep(0.5)

        resp = await sidecar.request("nonexistent_method", {}, request_id=4)

        assert "error" in resp
        assert resp["error"]["code"] == -32601
        assert "Method not found" in resp["error"]["message"]

    finally:
        await sidecar.stop()
        await server.stop()
