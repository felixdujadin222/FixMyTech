# Phase 3: Local Agent Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python Tauri sidecar that performs Windows diagnostics using the knowledge base and executes user-approved repair actions via JSON-RPC over stdio.

**Architecture:** Python 3.11+ sidecar bundled with Tauri 2 desktop app. Communicates via JSON-RPC over stdio. Uses psutil/wmi/pywin32 for system access, httpx for Cloud API calls. Loads knowledge base from bundled JSON files.

**Tech Stack:** Python 3.11+, psutil, wmi, pywin32, httpx, pydantic, Tauri 2 sidecar protocol

**Spec:** `docs/superpowers/specs/2024-12-18-local-agent-design.md`

## Global Constraints
- Python code must be type-annotated and pass mypy/pyright
- All system access via psutil/wmi/pywin32 - no raw shell commands
- Repair actions must be allowlisted and user-approved
- Device token passed from Tauri at startup, used for all Cloud API calls
- JSON-RPC 2.0 over stdio for Tauri-sidecar communication
- Knowledge base JSON files bundled with sidecar

## Review Focus
1. **Unauthorized Repair Execution**: Sidecar must reject any action not in signed allowlist or without valid approval token
2. **Diagnostic Data Leakage**: Only troubleshooting-relevant data sent to Cloud API; no PII, file contents, or credentials
3. **Sidecar Crash Handling**: Tauri must detect sidecar death and restart gracefully; in-flight requests handled
4. **Token Expiry Mid-Operation**: Device token expiry during long repair must be handled (refresh via Tauri)
5. **Windows Permission Errors**: Diagnostics requiring admin must fail gracefully with actionable error messages

---

### Task 1: Create Local Agent Project Structure

**Files:**
- Create: `apps/local-agent/pyproject.toml`
- Create: `apps/local-agent/src/__init__.py`
- Create: `apps/local-agent/src/main.py`
- Create: `apps/local-agent/src/protocol.py`
- Create: `apps/local-agent/src/config.py`

**Interfaces:**
- Consumes: None
- Produces: Entry point, JSON-RPC protocol definitions, configuration

- [ ] **Step 1: Write pyproject.toml with dependencies**

```toml
[project]
name = "fixmytech-local-agent"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "psutil>=5.9.0",
  "wmi>=1.5.1",
  "pywin32>=306",
  "httpx>=0.25.0",
  "pydantic>=2.5.0",
  "pydantic-settings>=2.1.0",
]

[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.build_meta"

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

- [ ] **Step 2: Create protocol.py with JSON-RPC types**

```python
from pydantic import BaseModel
from typing import Any, Optional, Literal
from enum import Enum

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
```

- [ ] **Step 3: Create config.py with settings**

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    cloud_api_base_url: str = "http://localhost:3000"
    knowledge_base_path: str = "./knowledge-base"
    allowlist_cache_ttl: int = 3600
    request_timeout: int = 30

    class Config:
        env_prefix = "FIXMYTECH_"
        env_file = ".env"
```

- [ ] **Step 4: Create main.py entry point with stdio JSON-RPC loop**

- [ ] **Step 5: Run syntax check**

```bash
cd apps/local-agent && python -m py_compile src/main.py src/protocol.py src/config.py
```

- [ ] **Step 6: Commit**

```bash
git add apps/local-agent/
git commit -m "feat(local-agent): create project structure with JSON-RPC protocol"
```

---

### Task 2: Implement Diagnostic Collection Modules

**Files:**
- Create: `apps/local-agent/src/diagnostics/__init__.py`
- Create: `apps/local-agent/src/diagnostics/cpu.py`
- Create: `apps/local-agent/src/diagnostics/memory.py`
- Create: `apps/local-agent/src/diagnostics/disk.py`
- Create: `apps/local-agent/src/diagnostics/network.py`
- Create: `apps/local-agent/src/diagnostics/processes.py`
- Create: `apps/local-agent/src/diagnostics/events.py`
- Create: `apps/local-agent/src/diagnostics/collector.py`

**Interfaces:**
- Consumes: `protocol.DiagnoseParams`, `config.Settings`
- Produces: `DiagnosticData` dict matching shared-types `SystemDiagnostics`

- [ ] **Step 1: Create collector.py orchestrating all diagnostics**

```python
from dataclasses import dataclass, asdict
from typing import Optional
import psutil
import platform

@dataclass
class DiagnosticData:
    cpu: dict
    memory: dict
    disk: dict
    network: dict
    processes: list
    windows_events: list
    timestamp: str
    hostname: str
    os_version: str

async def collect_all(settings: Settings) -> DiagnosticData:
    return DiagnosticData(
        cpu=await collect_cpu(),
        memory=await collect_memory(),
        disk=await collect_disk(),
        network=await collect_network(),
        processes=await collect_processes(),
        windows_events=await collect_windows_events(),
        timestamp=datetime.utcnow().isoformat(),
        hostname=platform.node(),
        os_version=platform.version(),
    )
```

- [ ] **Step 2: Implement each diagnostic module (cpu.py, memory.py, etc.) using psutil/wmi**

- [ ] **Step 3: Write unit tests for each collector**

```python
# tests/test_diagnostics.py
import pytest
from src.diagnostics.collector import collect_all

@pytest.mark.asyncio
async def test_collect_all_returns_structured_data():
    data = await collect_all(Settings())
    assert data.cpu
    assert data.memory
    assert data.disk
    assert data.network
    assert isinstance(data.processes, list)
    assert isinstance(data.windows_events, list)
```

- [ ] **Step 4: Run tests**

```bash
cd apps/local-agent && pytest tests/test_diagnostics.py -v
```

- [ ] **Step 5: Commit**

```bash
git add apps/local-agent/src/diagnostics/ apps/local-agent/tests/test_diagnostics.py
git commit -m "feat(local-agent): implement diagnostic collection modules"
```

---

### Task 3: Implement Knowledge Base Matching Engine

**Files:**
- Create: `apps/local-agent/src/knowledge_base/__init__.py`
- Create: `apps/local-agent/src/knowledge_base/loader.py`
- Create: `apps/local-agent/src/knowledge_base/matcher.py`
- Create: `apps/local-agent/src/knowledge_base/models.py`

**Interfaces:**
- Consumes: `DiagnosticData`, knowledge base JSON files
- Produces: List of `AiFinding` matching shared-types

- [ ] **Step 1: Create models.py with finding types**

```python
from pydantic import BaseModel
from typing import Optional
from enum import Enum

class FindingSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AiFinding(BaseModel):
    id: str
    title: str
    description: str
    severity: FindingSeverity
    category: str
    evidence: dict
    suggested_actions: list[str]
    confidence: float
    knowledge_base_ref: str
```

- [ ] **Step 2: Create loader.py to load JSON patterns**

```python
import json
from pathlib import Path
from typing import Any

def load_knowledge_base(kb_path: str) -> dict[str, Any]:
    kb = {}
    for file in Path(kb_path).rglob("*.json"):
        with open(file) as f:
            kb[file.stem] = json.load(f)
    return kb
```

- [ ] **Step 3: Create matcher.py with pattern matching logic**

```python
def match_findings(diagnostics: DiagnosticData, kb: dict, problem_description: str) -> list[AiFinding]:
    findings = []
    # Match CPU patterns
    if diagnostics.cpu.get("usage_percent", 0) > 80:
        for pattern in kb.get("cpu-diagnostics", {}).get("patterns", []):
            if _matches_pattern(diagnostics, pattern):
                findings.append(_create_finding(pattern, diagnostics))
    # Similar for memory, disk, network, events
    return findings
```

- [ ] **Step 4: Write tests with sample diagnostics**

```python
# tests/test_knowledge_base.py
def test_matcher_finds_high_cpu():
    diagnostics = DiagnosticData(cpu={"usage_percent": 95}, ...)
    kb = load_knowledge_base("./knowledge-base")
    findings = match_findings(diagnostics, kb, "computer slow")
    assert any(f.category == "cpu" for f in findings)
```

- [ ] **Step 5: Run tests and commit**

```bash
cd apps/local-agent && pytest tests/test_knowledge_base.py -v
git add apps/local-agent/src/knowledge_base/ apps/local-agent/tests/test_knowledge_base.py
git commit -m "feat(local-agent): add knowledge base matching engine"
```

---

### Task 4: Implement Cloud API Client

**Files:**
- Create: `apps/local-agent/src/api/__init__.py`
- Create: `apps/local-agent/src/api/client.py`
- Create: `apps/local-agent/src/api/models.py`

**Interfaces:**
- Consumes: `device_token`, `DiagnosticData`, `AiFinding[]`
- Produces: `diagnostic_report_id`, `RepairPlan`, allowlist

- [ ] **Step 1: Create models.py with API types**

```python
from pydantic import BaseModel
from typing import Optional
from shared_types import AiFinding, RepairAction, RepairPlan  # from shared-types package

class SubmitDiagnosticsRequest(BaseModel):
    device_id: str
    problem_description: str
    diagnostics: dict
    findings: list[AiFinding]

class SubmitDiagnosticsResponse(BaseModel):
    diagnostic_report_id: str
    repair_plan: Optional[RepairPlan] = None
```

- [ ] **Step 2: Create client.py with httpx async client**

```python
import httpx
from typing import Optional

class CloudApiClient:
    def __init__(self, base_url: str, device_token: str):
        self.base_url = base_url
        self.device_token = device_token
        self.client = httpx.AsyncClient(timeout=30.0)

    async def submit_diagnostics(self, request: SubmitDiagnosticsRequest) -> SubmitDiagnosticsResponse:
        resp = await self.client.post(
            f"{self.base_url}/api/v1/diagnostics",
            json=request.model_dump(),
            headers={"Authorization": f"Bearer {self.device_token}"}
        )
        resp.raise_for_status()
        return SubmitDiagnosticsResponse(**resp.json())

    async def fetch_allowlist(self) -> list[RepairAction]:
        resp = await self.client.get(
            f"{self.base_url}/api/v1/repair-actions/allowlist",
            headers={"Authorization": f"Bearer {self.device_token}"}
        )
        resp.raise_for_status()
        return [RepairAction(**a) for a in resp.json()]

    async def report_repair_result(self, action_id: str, result: RepairActionResult):
        await self.client.post(
            f"{self.base_url}/api/v1/repair-actions/{action_id}/result",
            json=result.model_dump(),
            headers={"Authorization": f"Bearer {self.device_token}"}
        )
```

- [ ] **Step 3: Write integration test (mock Cloud API)**

- [ ] **Step 4: Commit**

```bash
git add apps/local-agent/src/api/ apps/local-agent/tests/test_api.py
git commit -m "feat(local-agent): add Cloud API client"
```

---

### Task 5: Implement Repair Action Executor

**Files:**
- Create: `apps/local-agent/src/repair/__init__.py`
- Create: `apps/local-agent/src/repair/executor.py`
- Create: `apps/local-agent/src/repair/actions/__init__.py`
- Create: `apps/local-agent/src/repair/actions/registry.py`
- Create: `apps/local-agent/src/repair/actions/*.py` (one per action type)

**Interfaces:**
- Consumes: `RepairAction`, `approval_token`, allowlist
- Produces: `RepairActionResult`, progress notifications via JSON-RPC

- [ ] **Step 1: Create registry.py with allowlist verification**

```python
from typing import Callable, Awaitable
from shared_types import RepairAction, RepairActionResult, RepairActionType

class RepairRegistry:
    def __init__(self, allowlist: list[RepairAction]):
        self.allowlist = {a.id: a for a in allowlist}
        self.handlers: dict[RepairActionType, Callable[[RepairAction], Awaitable[RepairActionResult]]] = {}

    def register(self, action_type: RepairActionType, handler: Callable):
        self.handlers[action_type] = handler

    async def execute(self, action_id: str, approval_token: str) -> RepairActionResult:
        action = self.allowlist.get(action_id)
        if not action:
            raise ValueError(f"Action {action_id} not in allowlist")
        if action.approval_token != approval_token:
            raise ValueError("Invalid approval token")
        handler = self.handlers.get(action.action_type)
        if not handler:
            raise ValueError(f"No handler for {action.action_type}")
        return await handler(action)
```

- [ ] **Step 2: Create executor.py with JSON-RPC progress notifications**

```python
class RepairExecutor:
    def __init__(self, registry: RepairRegistry, notify: Callable):
        self.registry = registry
        self.notify = notify  # sends JSON-RPC notification

    async def execute(self, action_id: str, approval_token: str) -> RepairActionResult:
        await self.notify("repair_progress", {"action_id": action_id, "status": "running", "output": "Starting..."})
        try:
            result = await self.registry.execute(action_id, approval_token)
            await self.notify("repair_progress", {"action_id": action_id, "status": "completed", "output": result.output})
            return result
        except Exception as e:
            await self.notify("repair_progress", {"action_id": action_id, "status": "failed", "output": str(e)})
            raise
```

- [ ] **Step 3: Implement sample repair actions (restart_service, clear_temp, flush_dns, etc.)**

- [ ] **Step 4: Write tests for executor and registry**

- [ ] **Step 5: Commit**

```bash
git add apps/local-agent/src/repair/ apps/local-agent/tests/test_repair.py
git commit -m "feat(local-agent): add repair action executor with allowlist verification"
```

---

### Task 6: Wire Up JSON-RPC Server in Main Entry Point

**Files:**
- Modify: `apps/local-agent/src/main.py`

**Interfaces:**
- Consumes: All previous tasks (diagnostics, knowledge base, API client, repair executor)
- Produces: Running sidecar responding to `diagnose` and `execute_repair` methods

- [ ] **Step 1: Implement JSON-RPC request handler in main.py**

```python
async def handle_request(request: JsonRpcRequest, ctx: AppContext) -> JsonRpcResponse | JsonRpcError:
    if request.method == "diagnose":
        params = DiagnoseParams(**request.params)
        diagnostics = await collect_all(ctx.settings)
        findings = match_findings(diagnostics, ctx.kb, params.problem_description)
        api = CloudApiClient(ctx.settings.cloud_api_base_url, params.device_token)
        resp = await api.submit_diagnostics(SubmitDiagnosticsRequest(
            device_id=ctx.device_id,
            problem_description=params.problem_description,
            diagnostics=asdict(diagnostics),
            findings=findings,
        ))
        return JsonRpcResponse(result={"findings": [f.model_dump() for f in findings], "diagnostic_report_id": resp.diagnostic_report_id}, id=request.id)

    elif request.method == "execute_repair":
        params = ExecuteRepairParams(**request.params)
        result = await ctx.executor.execute(params.action_id, params.approval_token)
        await ctx.api.report_repair_result(params.action_id, result)
        return JsonRpcResponse(result=result.model_dump(), id=request.id)

    else:
        return JsonRpcResponse(error={"code": -32601, "message": "Method not found"}, id=request.id)
```

- [ ] **Step 2: Implement stdio read/write loop with AppContext initialization**

- [ ] **Step 3: Test manually with Tauri or mock stdin**

- [ ] **Step 4: Commit**

```bash
git add apps/local-agent/src/main.py
git commit -m "feat(local-agent): wire JSON-RPC server with diagnose and execute_repair"
```

---

### Task 7: Tauri Sidecar Integration

**Files:**
- Modify: `apps/desktop/src-tauri/tauri.conf.json`
- Modify: `apps/desktop/src/components/App.tsx`
- Create: `apps/desktop/src/agent.ts` (TypeScript sidecar client)

**Interfaces:**
- Consumes: Running sidecar binary, device token from auth
- Produces: TypeScript client invoking sidecar methods, UI integration

- [ ] **Step 1: Add sidecar config to tauri.conf.json**

```json
{
  "bundle": {
    "externalBin": ["../local-agent/dist/fixmytech-agent"]
  },
  "plugins": {
    "shell": {
      "sidecar": true
    }
  }
}
```

- [ ] **Step 2: Create agent.ts with JSON-RPC client**

```typescript
import { Sidecar } from '@tauri-apps/api/shell';

export class LocalAgentClient {
  private sidecar: Sidecar;
  private requestId = 0;
  private pending = new Map<number, (resp: any) => void>();

  constructor() {
    this.sidecar = new Sidecar('fixmytech-agent');
    this.sidecar.on('message', (msg) => this.handleMessage(msg));
  }

  async diagnose(problemDescription: string, deviceToken: string) {
    return this.request('diagnose', { problem_description: problemDescription, device_token: deviceToken });
  }

  async executeRepair(actionId: string, approvalToken: string) {
    return this.request('execute_repair', { action_id: actionId, approval_token: approvalToken });
  }

  private request(method: string, params: any): Promise<any> {
    const id = ++this.requestId;
    return new Promise((resolve, reject) => {
      this.pending.set(id, resolve);
      this.sidecar.write(JSON.stringify({ jsonrpc: "2.0", method, params, id }) + "\n");
    });
  }
}
```

- [ ] **Step 3: Update App.tsx to use LocalAgentClient for diagnostics and repair**

- [ ] **Step 4: Build and test Tauri app with sidecar**

```bash
cd apps/desktop && npm run tauri:dev
```

- [ ] **Step 5: Commit**

```bash
git add apps/desktop/src-tauri/tauri.conf.json apps/desktop/src/agent.ts apps/desktop/src/components/App.tsx
git commit -m "feat(desktop): integrate local agent sidecar for diagnostics and repair"
```

---

### Task 8: End-to-End Integration Test

**Files:**
- Create: `tests/integration/local_agent_test.py`
- Create: `tests/integration/test_full_flow.py`

**Interfaces:**
- Consumes: Complete local agent, Cloud API (mocked), Tauri (mocked)
- Produces: Verified diagnose → repair flow

- [ ] **Step 1: Write test simulating Tauri -> sidecar -> Cloud API flow**

```python
# tests/integration/test_full_flow.py
import subprocess
import json
import asyncio

async def test_diagnose_and_repair():
    # Start sidecar process
    proc = await asyncio.create_subprocess_exec(
        "python", "-m", "src.main",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
    )

    # Send diagnose request
    request = {"jsonrpc": "2.0", "method": "diagnose", "params": {"problem_description": "slow", "device_token": "test"}, "id": 1}
    proc.stdin.write((json.dumps(request) + "\n").encode())
    await proc.stdin.drain()

    # Read response
    line = await proc.stdout.readline()
    response = json.loads(line)
    assert "result" in response
    assert "findings" in response["result"]

    proc.terminate()
```

- [ ] **Step 2: Run integration test**

```bash
cd apps/local-agent && pytest tests/integration/test_full_flow.py -v
```

- [ ] **Step 3: Commit**

```bash
git add tests/integration/local_agent_test.py tests/integration/test_full_flow.py
git commit -m "test(integration): verify local agent diagnose and repair flow"
```

---

### Task 9: Package Sidecar for Distribution

**Files:**
- Create: `apps/local-agent/build.py` (or use pyinstaller spec)
- Modify: `apps/desktop/src-tauri/tauri.conf.json` (bundle config)

**Interfaces:**
- Consumes: Python source, dependencies
- Produces: Single executable for Windows

- [ ] **Step 1: Create pyinstaller spec or build script**

```python
# build.py
import PyInstaller.__main__

PyInstaller.__main__.run([
    'src/main.py',
    '--name=fixmytech-agent',
    '--onefile',
    '--distpath=../desktop/src-tauri/binaries',
    '--add-data=knowledge-base;knowledge-base',
    '--hidden-import=wmi',
    '--hidden-import=win32com',
])
```

- [ ] **Step 2: Build and verify executable runs**

```bash
cd apps/local-agent && python build.py
../desktop/src-tauri/binaries/fixmytech-agent.exe --version
```

- [ ] **Step 3: Update Tauri config to include binary**

- [ ] **Step 4: Commit**

```bash
git add apps/local-agent/build.py apps/desktop/src-tauri/tauri.conf.json
git commit -m "build(local-agent): package sidecar executable for Tauri distribution"
```

---

**Execution Recommendation:** Native (inline) - tasks are tightly coupled through the JSON-RPC protocol and shared types. A single implementer can maintain context across all tasks efficiently. Subagent-driven would add overhead for this cohesive component.

**Plan saved to:** `docs/superpowers/plans/2024-12-18-local-agent-plan.md`