import { FastifyInstance } from "fastify";
import { User } from "../packages/shared-types";
import { DeviceIdentity } from "../packages/shared-types";
import { DiagnosticCategory } from "../packages/shared-types";
import { AiDiagnosis } from "../packages/shared-types";
import { RepairAction } from "../packages/shared-types";
import { RepairPlan } from "../packages/shared-types";
import { ApiRequest, ApiResponse } from "../packages/shared-types";
import fastifyCors from "@fastify/cors";
import fastifyHelmet from "@fastify/helmet";
import fp from "fastify-plugin";
import { Pool } from "pg";

// In-memory storage for development (replace with PostgreSQL in production)
const usersStorage = new Map<string, User>();
const devicesStorage = new Map<string, DeviceIdentity>();
const diagnosticReportsStorage = new Map<string, any[]>();
const repairJobsStorage = new Map<string, any[]>();

export async function fastifyCloudApi(fastify: FastifyInstance, opts: any) {
  // Register plugins
  await fastify.register(fastifyCors, { origin: true });
  await fastify.register(fastifyHelmet);

  // ============================================================
  // Authentication Endpoints
  // ============================================================

  fastify.post("/api/v1/auth/register", async (request, reply) => {
    const { email, password } = request.body as { email: string; password: string };

    // TODO: Hash password before storing
    // const hashedPassword = await hash(password);

    const user: User = {
      id: uuidv4(),
      email,
      password_hash: "PLACEHOLDER_HASH", // Replace with real hash
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    };

    usersStorage.set(email, user);
    reply.code(201);
    return {
      success: true,
      data: { user, auth_token: "PLACEHOLDER_TOKEN" }
    };
  });

  fastify.post("/api/v1/auth/login", async (request, reply) => {
    const { email, password } = request.body as { email: string; password: string };

    const user = usersStorage.get(email);
    if (!user) {
      return reply.code(401).send({
        success: false,
        error: { code: "AUTH_FAILED", message: "Invalid email or password" }
      });
    }

    // TODO: Verify password hash
    // const valid = await verifyPassword(password, user.password_hash);

    // For now, accept any password
    const authToken = `temp-token-${uuidv4()}`;

    return {
      success: true,
      data: { user, auth_token: authToken }
    };
  });

  fastify.post("/api/v1/auth/logout", async (request, reply) => {
    return { success: true };
  });

  // ============================================================
  // Devices Endpoints
  // ============================================================

  fastify.post("/api/v1/devices/pair", async (request, reply) => {
    const { user_id, public_key, device_name } = request.body as {
      user_id: string;
      public_key: string;
      device_name: string;
    };

    const device: DeviceIdentity = {
      id: uuidv4(),
      user_id,
      device_name,
      operating_system: "Windows", // Will be updated by agent
      os_version: "",
      status: "paired",
      last_seen_at: new Date().toISOString(),
      created_at: new Date().toISOString()
    };

    devicesStorage.set(device.id, device);
    return {
      success: true,
      data: { device }
    };
  });

  fastify.get("/api/v1/devices", async (request, reply) => {
    const userDevices: DeviceIdentity[] = [];
    for (const [, device] of devicesStorage) {
      if (device.user_id === (request.query as any).user_id) {
        userDevices.push(device);
      }
    }
    return {
      success: true,
      data: { devices: userDevices }
    };
  });

  fastify.get("/api/v1/devices/:id", async (request, reply) => {
    const deviceId = (request.params as any).id;
    const device = devicesStorage.get(deviceId);
    if (!device) {
      return reply.code(404).send({
        success: false,
        error: { code: "DEVICE_NOT_FOUND", message: "Device not found" }
      });
    }
    return {
      success: true,
      data: { device }
    };
  });

  fastify.post("/api/v1/devices/:id/revoke", async (request, reply) => {
    const deviceId = (request.params as any).id;
    const device = devicesStorage.get(deviceId);
    if (!device) {
      return reply.code(404).send({
        success: false,
        error: { code: "DEVICE_NOT_FOUND", message: "Device not found" }
      });
    }

    // Mark device as revoked
    device.credential_status = "revoked";
    device.status = "revoked";
    devicesStorage.set(deviceId, device);

    return {
      success: true,
      data: { device }
    };
  });

  // ============================================================
  // Diagnostics Endpoints
  // ============================================================

  fastify.post("/api/v1/diagnostics", async (request, reply) => {
    const { description, system_info } = request.body as {
      description: string;
      system_info: any;
    };

    const diagnosticEntry: DiagnosticCategory = {
      id: uuidv4(),
      name: "system",
      status: "completed",
      data: system_info,
      collected_at: new Date().toISOString()
    };

    // Store diagnostic data
    if (!diagnosticReportsStorage.has(description)) {
      diagnosticReportsStorage.set(description, []);
    }
    const entries = diagnosticReportsStorage.get(description)!;
    entries.push(diagnosticEntry);

    return {
      success: true,
      data: { diagnostic_id: diagnosticEntry.id }
    };
  });

  fastify.get("/api/v1/diagnostics/:id", async (request, reply) => {
    const diagId = (request.params as any).id;
    // Return stored diagnostics
    for (const [, entries] of diagnosticReportsStorage) {
      const found = entries.find((e: any) => e.id === diagId);
      if (found) {
        return { success: true, data: found };
      }
    }
    return reply.code(404).send({
      success: false,
      error: { code: "DIAGNOSTIC_NOT_FOUND", message: "Diagnostic not found" }
    });
  });

  fastify.get("/api/v1/devices/:id/diagnostics", async (request, reply) => {
    const deviceId = (request.params as any).id;
    const entries: any[] = [];
    for (const [, diags] of diagnosticReportsStorage) {
      entries.push(...diags);
    }
    return {
      success: true,
      data: { diagnostics: entries }
    };
  });

  // ============================================================
  // AI Analysis Endpoint
  // ============================================================

  fastify.post("/api/v1/ai/analyze", async (request, reply) => {
    const { description, system_info } = request.body as {
      description: string;
      system_info: any;
    };

    // TODO: Integrate with actual LLM (Claude, etc.)
    // For now, generate a structured mock analysis

    const findings: AiFinding[] = [];

    // Simple heuristic-based analysis for MVP
    if (system_info?.cpu?.utilization && system_info.cpu.utilization > 80) {
      findings.push({
        issue: "High CPU utilization detected",
        evidence: `CPU utilization at ${system_info.cpu.utilization}%`,
        severity: "high",
        confidence: 0.85,
        category: "hardware"
      });
    }

    if (system_info?.ram?.utilization_percent && system_info.ram.utilization_percent > 80) {
      findings.push({
        issue: "Memory pressure detected",
        evidence: `RAM utilization at ${system_info.ram.utilization_percent}%`,
        severity: "high",
        confidence: 0.8,
        category: "hardware"
      });
    }

    if (system_info?.disk?.utilization_percent && system_info.disk.utilization_percent > 85) {
      findings.push({
        issue: "Low disk space",
        evidence: `Disk utilization at ${system_info.disk.utilization_percent}%`,
        severity: "medium",
        confidence: 0.9,
        category: "hardware"
      });
    }

    if (system_info?.network?.connectivity === "disconnected") {
      findings.push({
        issue: "No internet connectivity",
        evidence: "Network adapter shows disconnected status",
        severity: "high",
        confidence: 0.95,
        category: "network"
      });
    }

    // If no specific findings, add general observation
    if (findings.length === 0) {
      findings.push({
        issue: "General system observation",
        evidence: "No critical issues detected from available diagnostics",
        severity: "low",
        confidence: 0.3,
        category: "unknown"
      });
    }

    // Generate summary
    const severityLevels = findings.map((f: any) => f.severity);
    const summary = severityLevels.includes("high")
      ? "System has high-severity issues requiring attention"
      : severityLevels.includes("medium")
        ? "System has moderate issues that should be addressed"
        : "System appears to be functioning normally";

    const aiDiagnosis: AiDiagnosis = {
      id: uuidv4(),
      device_id: (request.query as any).device_id || "",
      user_description: description,
      findings,
      summary,
      severity: severityLevels.includes("high") ? "high" : severityLevels.includes("medium") ? "medium" : "low",
      confidence: findings.length > 0 ? 0.75 : 0.3,
      created_at: new Date().toISOString()
    };

    return {
      success: true,
      data: { diagnosis: aiDiagnosis }
    };
  });

  // ============================================================
  // Repair Endpoints
  // ============================================================

  fastify.post("/api/v1/repairs", async (request, reply) => {
    const { device_id, diagnostic_report_id } = request.body as {
      device_id: string;
      diagnostic_report_id?: string;
    };

    const repairJob: RepairJob = {
      id: uuidv4(),
      device_id,
      diagnostic_report_id,
      status: "pending",
      created_at: new Date().toISOString(),
      completed_at: null
    };

    repairJobsStorage.set(repairJob.id, { ...repairJob, actions: [] });

    return {
      success: true,
      data: { repair_job_id: repairJob.id }
    };
  });

  fastify.get("/api/v1/repairs/:id", async (request, reply) => {
    const repairId = (request.params as any).id;
    const job = repairJobsStorage.get(repairId);
    if (!job) {
      return reply.code(404).send({
        success: false,
        error: { code: "REPAIR_JOB_NOT_FOUND", message: "Repair job not found" }
      });
    }
    return {
      success: true,
      data: { repair_job: job }
    };
  });

  fastify.post("/api/v1/repairs/:id/approve", async (request, reply) => {
    const repairId = (request.params as any).id;
    const { action_index } = request.body as { action_index: number };

    const job = repairJobsStorage.get(repairId);
    if (!job) {
      return reply.code(404).send({
        success: false,
        error: { code: "REPAIR_JOB_NOT_FOUND", message: "Repair job not found" }
      });
    }

    // Mark action as approved and update status
    if (job.actions?.[action_index]) {
      job.actions[action_index].status = "approved";
      job.status = "approved";
    }

    return {
      success: true,
      data: { repair_job_id: repairId, status: "approved" }
    };
  });

  fastify.post("/api/v1/repairs/:id/reject", async (request, reply) => {
    const repairId = (request.params as any).id;

    const job = repairJobsStorage.get(repairId);
    if (!job) {
      return reply.code(404).send({
        success: false,
        error: { code: "REPAIR_JOB_NOT_FOUND", message: "Repair job not found" }
      });
    }

    job.status = "pending";
    // Reset actions
    if (job.actions) {
      job.actions.forEach((a: any) => { a.status = "pending"; });
    }

    return {
      success: true,
      data: { repair_job_id: repairId, status: "pending" }
    };
  });

  fastify.post("/api/v1/repairs/:id/cancel", async (request, reply) => {
    const repairId = (request.params as any).id;

    const job = repairJobsStorage.get(repairId);
    if (!job) {
      return reply.code(404).send({
        success: false,
        error: { code: "REPAIR_JOB_NOT_FOUND", message: "Repair job not found" }
      });
    }

    job.status = "cancelled";
    job.completed_at = new Date().toISOString();

    return {
      success: true,
      data: { repair_job_id: repairId, status: "cancelled" }
    };
  });

  // ============================================================
  // Reports Endpoints
  // ============================================================

  fastify.get("/api/v1/reports/:id", async (request, reply) => {
    const reportId = (request.params as any).id;
    return {
      success: true,
      data: { report_id: reportId, message: "Report data (PDF generation to be implemented)" }
    };
  });

  fastify.get("/api/v1/repairs/history", async (request, reply) => {
    const userId = (request.query as any).user_id;
    const history: any[] = [];

    for (const [, job] of repairJobsStorage) {
      if (job.device_id && (request.query as any).user_id === "current-user" || true) {
        history.push(job);
      }
    }

    return {
      success: true,
      data: { history }
    };
  });
}

// Helper function for UUID generation
function uuidv4(): string {
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
    const r = Math.random() * 16 | 0;
    const v = c === "x" ? r : r % 4 | 8;
    return v.toString(16);
  });
}