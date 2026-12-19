"""Main entry point for the FixMyTech Local Agent.

JSON-RPC 2.0 server over stdio for Tauri sidecar communication.
"""

import asyncio
import json
import sys
import traceback
from dataclasses import dataclass
from typing import Any, Callable, Awaitable

from src.config import settings
from src.protocol import (
    JsonRpcRequest,
    JsonRpcResponse,
    JsonRpcError,
    JsonRpcNotification,
    DiagnoseParams,
    ExecuteRepairParams,
)
from src.diagnostics.collector import collect_all, DiagnosticData
from src.knowledge_base.loader import load_knowledge_base
from src.knowledge_base.matcher import match_findings
from src.api.client import CloudApiClient
from src.api.models import SubmitDiagnosticsRequest
from src.repair.executor import RepairExecutor
from src.repair.actions.registry import RepairRegistry
from src.repair.actions.system_actions import register_system_actions


@dataclass
class AppContext:
    """Application context shared across request handlers."""
    settings: Any
    kb: dict
    device_id: str
    api: CloudApiClient
    registry: RepairRegistry
    executor: RepairExecutor
    notify: Callable[[str, dict], Awaitable[None]]


async def send_notification(method: str, params: dict, write_func: Callable) -> None:
    """Send a JSON-RPC notification."""
    notification = JsonRpcNotification(method=method, params=params)
    await write_func(notification.model_dump_json() + "\n")


async def handle_request(
    request: JsonRpcRequest,
    ctx: AppContext,
    write_func: Callable[[str], Awaitable[None]]
) -> JsonRpcResponse | JsonRpcError:
    """Handle a single JSON-RPC request."""
    try:
        if request.method == "diagnose":
            params = DiagnoseParams(**request.params)
            # Update API client with device token
            ctx.api = CloudApiClient(ctx.settings.cloud_api_base_url, params.device_token)

            # Refresh allowlist when device token is updated
            try:
                allowlist = await ctx.api.fetch_allowlist()
                ctx.registry.allowlist = {a.id: a for a in allowlist}
            except Exception:
                pass

            # Collect diagnostics
            diagnostics = await collect_all(ctx.settings)

            # Match against knowledge base
            findings = match_findings(diagnostics, ctx.kb, params.problem_description)

            # Submit to Cloud API
            api_request = SubmitDiagnosticsRequest(
                device_id=ctx.device_id,
                problem_description=params.problem_description,
                diagnostics=diagnostics.__dict__,
                findings=findings,
            )
            resp = await ctx.api.submit_diagnostics(api_request)

            return JsonRpcResponse(
                result={
                    "findings": [f.model_dump() for f in findings],
                    "diagnostic_report_id": resp.diagnostic_report_id,
                },
                id=request.id,
            )

        elif request.method == "execute_repair":
            params = ExecuteRepairParams(**request.params)
            result = await ctx.executor.execute(params.action_id, params.approval_token)
            await ctx.api.report_repair_result(params.action_id, result)
            return JsonRpcResponse(result=result.model_dump(), id=request.id)

        else:
            return JsonRpcError(
                error={"code": -32601, "message": f"Method not found: {request.method}"},
                id=request.id,
            )

    except Exception as e:
        traceback.print_exc(file=sys.stderr)
        return JsonRpcError(
            error={"code": -32603, "message": f"Internal error: {str(e)}"},
            id=request.id,
        )


async def read_loop(reader: asyncio.StreamReader, write_func: Callable[[str], Awaitable[None]]) -> None:
    """Read JSON-RPC requests from stdin and process them."""
    # Initialize context
    kb = load_knowledge_base(settings.knowledge_base_path)
    device_id = "unknown"  # Will be set from first diagnose request

    # Initialize API client (will be updated with device token per request)
    api = CloudApiClient(settings.cloud_api_base_url, "")

    # Initialize repair registry and executor
    # We start with empty allowlist and populate on first diagnose
    registry = RepairRegistry([])
    register_system_actions(registry)

    async def notify(method: str, params: dict) -> None:
        await send_notification(method, params, write_func)

    executor = RepairExecutor(registry, notify)

    ctx = AppContext(
        settings=settings,
        kb=kb,
        device_id=device_id,
        api=api,
        registry=registry,
        executor=executor,
        notify=notify,
    )

    loop = asyncio.get_event_loop()
    while True:
        line = await loop.run_in_executor(None, sys.stdin.readline)
        if not line:
            break
        line = line.strip()
        if not line:
            continue

        try:
            request_data = json.loads(line)
            request = JsonRpcRequest(**request_data)
        except Exception as e:
            error = JsonRpcError(
                error={"code": -32700, "message": f"Parse error: {str(e)}"},
                id=None,
            )
            await write_func(error.model_dump_json() + "\n")
            continue

        response = await handle_request(request, ctx, write_func)
        await write_func(response.model_dump_json() + "\n")


async def main() -> int:
    """Main entry point."""
    async def write_func(data: str) -> None:
        sys.stdout.write(data)
        sys.stdout.flush()

    try:
        await read_loop(None, write_func)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        traceback.print_exc(file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))