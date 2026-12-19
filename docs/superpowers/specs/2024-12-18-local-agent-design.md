# Design Doc: Phase 3 - Local Agent Layer (Python Tauri Sidecar)

## Intent
Build a Python-based local agent that runs as a Tauri sidecar on Windows, performing system diagnostics using the knowledge base and executing user-approved repair actions. The agent communicates with the Cloud API using device-scoped tokens and never exposes raw system control to the cloud.

## The Why
FixMyTech AI's security model requires that the Cloud AI never directly controls the user's OS. The Local Agent is the only component with system access - it receives structured RepairActions from the Cloud API, validates them against a signed allowlist, presents them for user approval via the Tauri UI, and executes only approved actions.

## Goals
- **On-Demand Diagnostics**: Collect CPU, RAM, disk, network, process, and Windows Event log data when user submits a problem
- **Knowledge-Based Analysis**: Match diagnostics against local JSON knowledge base to produce findings
- **Secure Repair Execution**: Execute only user-approved, allowlisted repair actions with full audit trail
- **Device-Bound Communication**: Authenticate to Cloud API using device token (Ed25519 signed)
- **Tauri Sidecar Integration**: Bundled with desktop app, lifecycle managed by Tauri

## Non-Goals
- Background/periodic monitoring (Phase 5+)
- Windows Service deployment (Phase 5+)
- Autonomous repair without user approval (anti-goal)
- Cloud-initiated actions without user consent (anti-goal)

## Anti-Goals
- Storing Cloud API credentials in plaintext
- Executing unsigned/unverified repair actions
- Bypassing Tauri's security model

## Constraints
- **Python 3.11+** (bundled with Tauri sidecar)
- **Tauri 2** sidecar protocol (stdio JSON-RPC)
- **Windows 10/11** target platform
- **psutil**, **wmi**, **pywin32** for system access
- **httpx** for Cloud API communication
- Shared types from `@fixmytech/shared-types`

## Approaches
- **Approach A: Tauri Sidecar (Selected)** - Single installer, managed lifecycle, stdio JSON-RPC
- **Approach B: Windows Service** - Rejected for MVP (separate install, admin rights)
- **Approach C: Hybrid** - Start with sidecar, design protocol for HTTP migration later

## The "How" (Decided)

### 1. Sidecar Protocol (JSON-RPC over stdio)
```typescript
// Tauri -> Sidecar requests
interface DiagnoseRequest {
  jsonrpc: "2.0";
  method: "diagnose";
  params: { problem_description: string; device_token: string };
  id: number;
}

interface ExecuteRepairRequest {
  jsonrpc: "2.0";
  method: "execute_repair";
  params: { action_id: string; approval_token: string };
  id: number;
}

// Sidecar -> Tauri responses/notifications
interface DiagnoseResponse {
  jsonrpc: "2.0";
  result: { findings: AiFinding[]; diagnostic_report_id: string };
  id: number;
}

interface RepairProgressNotification {
  jsonrpc: "2.0";
  method: "repair_progress";
  params: { action_id: string; status: "running" | "completed" | "failed"; output: string };
}
```

### 2. Diagnostic Collection Modules
- `diagnostics/cpu.py` - CPU usage, frequency, temperature (via psutil/wmi)
- `diagnostics/memory.py` - RAM usage, swap, page file
- `diagnostics/disk.py` - Disk usage, IO, SMART (via wmi)
- `diagnostics/network.py` - Interfaces, latency, DNS, firewall
- `diagnostics/processes.py` - Top processes, handles, threads
- `diagnostics/events.py` - Windows Event Log (System, Application) - last 24h errors

### 3. Knowledge Base Matching
- Load JSON patterns from `knowledge-base/windows/*.json`
- Match findings against `common_causes`, `diagnostic_checks`, `suggested_actions`
- Produce `AiFinding` objects with confidence scores

### 4. Repair Action Execution
- Receive `RepairAction` from Cloud API (via Tauri)
- Verify action is in signed allowlist (fetched from Cloud API on startup)
- Execute via `repair_actions/{action_type}.py` modules
- Stream progress via JSON-RPC notifications
- Return `RepairActionResult` with stdout/stderr/exit_code

### 5. Device Token Management
- Tauri passes device token (JWT) to sidecar on startup
- Sidecar includes `Authorization: Bearer <device_token>` on all Cloud API calls
- Token refresh handled by Tauri (user token), device token is long-lived

## What's Left to the Builder
- Exact JSON-RPC method names and parameter shapes
- Error codes and retry logic for Cloud API communication
- Allowlist signature verification format
- Packaging Python runtime with Tauri (pyinstaller vs. uv/pipx)
- Windows Event Log query optimization (filter by level/time)