//
// Shared TypeScript types used across FixMyTech AI components.
//
// This package maintains consistency between the desktop application,
// cloud API, and local agent. Import from `@fixmytech/shared-types`.
//

// ============================================================
// Authentication
// ============================================================

export interface UserCredentials {
  email: string;
  password: string;
}

export interface User {
  id: string;
  email: string;
  created_at: string;
  updated_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token?: string;
  expires_at: string;
}

export interface AuthResponse {
  user: User;
  access_token: string;
  refresh_token: string;
}

export interface RefreshTokenRequest {
  refresh_token: string;
}

export interface DevicePairingPayload {
  user_id: string;
  device_name: string;
  public_key: string;
  hwid: string;
}

// ============================================================
// Devices
// ============================================================

export interface DeviceIdentity {
  id: string;
  user_id: string;
  device_name: string;
  operating_system: string;
  os_version: string;
  status: "online" | "offline" | "paired" | "revoked";
  last_seen_at: string;
  created_at: string;
}

export interface DevicePairingRequest {
  user_id: string;
  public_key: string;
  device_name: string;
}

export interface DevicePairingResponse {
  device_id: string;
  credential_id: string;
}

// ============================================================
// Diagnostics
// ============================================================

export interface DiagnosticCategory {
  id: string;
  name: "system" | "cpu" | "ram" | "disk" | "network" | "processes" | "windows_events";
  status: "pending" | "in_progress" | "completed" | "failed";
  data?: unknown;
  collected_at?: string;
}

export interface SystemDiagnostics {
  cpu: CpuInfo;
  ram: RamInfo;
  disk: DiskInfo;
  network: NetworkInfo;
  processes: ProcessInfo[];
  windows_events: WindowsEvent[];
  collected_at: string;
}

export interface CpuInfo {
  model: string;
  cores: number;
  utilization: number;
  speed_mhz: number;
}

export interface RamInfo {
  total_gb: number;
  available_gb: number;
  utilization_percent: number;
}

export interface DiskInfo {
  total_gb: number;
  available_gb: number;
  utilization_percent: number;
  file_system: string;
}

export interface NetworkInfo {
  ip_address: string;
  subnet_mask: string;
  gateway: string;
  dns_servers: string[];
  connectivity: "connected" | "disconnected" | "limited";
}

export interface ProcessInfo {
  pid: number;
  name: string;
  cpu_utilization: number;
  memory_mb: number;
  status: string;
}

export interface WindowsEvent {
  event_id: string;
  source: string;
  level: "error" | "warning" | "information" | "critical";
  message: string;
  time_generated: string;
}

// ============================================================
// AI Diagnosis
// ============================================================

export interface AiDiagnosis {
  id: string;
  device_id: string;
  user_description: string;
  findings: AiFinding[];
  summary: string;
  severity: "low" | "medium" | "high";
  confidence: number;
  created_at: string;
}

export interface AiFinding {
  issue: string;
  evidence: string;
  severity: "low" | "medium" | "high";
  confidence: number;
  category: "hardware" | "software" | "network" | "system" | "unknown";
}

export interface RepairAction {
  action_type: string;
  description: string;
  reason: string;
  evidence: string[];
  expected_result: string;
  risk_level: "low" | "medium" | "high";
  requires_approval: boolean;
  requires_restart: boolean;
  backup_required: boolean;
}

export interface RepairPlan {
  id: string;
  diagnosis_id: string;
  actions: RepairAction[];
  created_at: string;
}

// ============================================================
// Repair Jobs
// ============================================================

export interface RepairJob {
  id: string;
  device_id: string;
  diagnostic_report_id: string;
  status: "pending" | "approved" | "executing" | "completed" | "failed" | "cancelled";
  created_at: string;
  completed_at?: string;
}

export interface RepairActionRecord {
  id: string;
  repair_job_id: string;
  action_type: string;
  action_parameters: Record<string, unknown>;
  risk_level: "low" | "medium" | "high";
  status: "pending" | "approved" | "executing" | "completed" | "failed";
  approved_at?: string;
  executed_at?: string;
  execution_results?: unknown;
  verification_status?: "resolved" | "partially_resolved" | "not_resolved" | "verification_failed" | "execution_failed";
}

// ============================================================
// Reports
// ============================================================

export interface RepairReport {
  id: string;
  repair_job_id: string;
  device_id: string;
  report_data: Record<string, unknown>;
  pdf_reference?: string;
  created_at: string;
}

// ============================================================
// API Request/Response Types
// ============================================================

export interface ApiRequest<T = unknown> {
  body?: T;
  params?: Record<string, string>;
  query?: Record<string, string>;
  headers?: Record<string, string>;
}

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: {
    code: string;
    message: string;
    details?: unknown;
  };
  metadata?: {
    request_id: string;
    timestamp: string;
  };
}

// ============================================================
// API Endpoints (for reference)
// ============================================================

export enum ApiEndpoint {
  AuthRegister = "/api/v1/auth/register",
  AuthLogin = "/api/v1/auth/login",
  AuthLogout = "/api/v1/auth/logout",
  DevicesPair = "/api/v1/devices/pair",
  DevicesList = "/api/v1/devices",
  DevicesRevoke = "/api/v1/devices/:id/revoke",
  DiagnosticsSubmit = "/api/v1/diagnostics",
  AiAnalyze = "/api/v1/ai/analyze",
  RepairsCreate = "/api/v1/repairs",
  RepairsGet = "/api/v1/repairs/:id",
  RepairsApprove = "/api/v1/repairs/:id/approve",
  RepairsReject = "/api/v1/repairs/:id/reject",
  RepairsCancel = "/api/v1/repairs/:id/cancel",
  ReportsGet = "/api/v1/reports/:id",
  ReportsHistory = "/api/v1/repairs/history"
}