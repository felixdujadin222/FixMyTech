import { FastifyInstance, FastifyRequest, FastifyReply } from "fastify";
import { User, AiFinding, RepairJob, DeviceIdentity, DiagnosticCategory, AiDiagnosis, RepairActionRecord } from "@fixmytech/shared-types";
import fastifyCors from "@fastify/cors";
import fastifyHelmet from "@fastify/helmet";
import { Pool } from "pg";
import bcrypt from "bcrypt";
import jwt from "jsonwebtoken";

const JWT_SECRET = process.env.JWT_SECRET || "super-secret-key";
const JWT_EXPIRES_IN = "1h";
const REFRESH_TOKEN_EXPIRES_IN = "7d";

// Extended types for in-memory storage
interface StoredUser extends User {
  password_hash: string;
  refresh_token?: string;
}

interface StoredDevice extends DeviceIdentity {
  public_key: string;
  hwid: string;
  credential_status?: string;
}

interface StoredRepairJob extends RepairJob {
  actions: RepairActionRecord[];
}

// In-memory storage for development (replace with PostgreSQL in production)
const usersStorage = new Map<string, StoredUser>();
const devicesStorage = new Map<string, StoredDevice>();
const diagnosticReportsStorage = new Map<string, DiagnosticCategory[]>();
const repairJobsStorage = new Map<string, StoredRepairJob>();
const refreshTokensStorage = new Map<string, { token_hash: string; expires_at: string; revoked: boolean; user_id: string }>();

// Extend FastifyRequest to include user
declare module "fastify" {
  interface FastifyRequest {
    user?: { userId: string };
  }
}

export async function fastifyCloudApi(fastify: FastifyInstance, opts: any) {
  // Register plugins
  await fastify.register(fastifyCors, { origin: true });
  await fastify.register(fastifyHelmet);

  // Authentication Middleware
  const authenticate = async (request: any, reply: any) => {
    try {
      const token = request.headers.authorization?.split(" ")[1];
      if (!token) throw new Error("No token");
      const decoded = jwt.verify(token, JWT_SECRET);
      request.user = decoded;
    } catch (err) {
      reply.code(401).send({ success: false, error: { code: "UNAUTHORIZED", message: "Invalid token" } });
    }
  };

  // ============================================================
  // Authentication Endpoints
  // ============================================================

  fastify.post("/api/v1/auth/register", async (request, reply) => {
    const { email, password } = request.body as { email: string; password: string };
    const saltRounds = 10;
    const password_hash = await bcrypt.hash(password, saltRounds);

    const user: User = {
      id: uuidv4(),
      email,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    };

    usersStorage.set(email, { ...user, password_hash });

    const token = jwt.sign({ userId: user.id }, JWT_SECRET, { expiresIn: "1h" });

    reply.code(201);
    return {
      success: true,
      data: { user, access_token: token, refresh_token: uuidv4() }
    };
  });

  fastify.post("/api/v1/auth/login", async (request, reply) => {
    const { email, password } = request.body as { email: string; password: string };

    const user = usersStorage.get(email);
    if (!user || !(await bcrypt.compare(password, user.password_hash))) {
      return reply.code(401).send({
        success: false,
        error: { code: "AUTH_FAILED", message: "Invalid email or password" }
      });
    }

    const accessToken = jwt.sign({ userId: user.id }, JWT_SECRET, { expiresIn: "1h" });
    const refreshToken = uuidv4();
    const refreshTokenHash = await bcrypt.hash(refreshToken, 10);
    const expiresAt = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString();

    // Store refresh token hash and metadata
    refreshTokensStorage.set(refreshToken, {
      token_hash: refreshTokenHash,
      expires_at: expiresAt,
      revoked: false,
      user_id: user.id
    });

    // Store refresh token in user storage
    const storedUser = usersStorage.get(email);
    if (storedUser) {
      storedUser.refresh_token = refreshToken;
      usersStorage.set(email, storedUser);
    }

    return {
      success: true,
      data: { user, access_token: accessToken, refresh_token: refreshToken }
    };
  });

  // ============================================================
  // Refresh Token Endpoint
  // ============================================================

  fastify.post("/api/v1/auth/refresh", async (request, reply) => {
    const { refresh_token } = request.body as { refresh_token: string };

    if (!refresh_token) {
      return reply.code(400).send({
        success: false,
        error: { code: "MISSING_REFRESH_TOKEN", message: "Refresh token is required" }
      });
    }

    // Look up stored refresh token
    const storedToken = refreshTokensStorage.get(refresh_token);
    if (!storedToken) {
      return reply.code(401).send({
        success: false,
        error: { code: "INVALID_REFRESH_TOKEN", message: "Invalid or expired refresh token" }
      });
    }

    // Check if revoked or expired
    if (storedToken.revoked) {
      return reply.code(401).send({
        success: false,
        error: { code: "REFRESH_TOKEN_REVOKED", message: "Refresh token has been revoked" }
      });
    }

    if (new Date() > new Date(storedToken.expires_at)) {
      return reply.code(401).send({
        success: false,
        error: { code: "REFRESH_TOKEN_EXPIRED", message: "Refresh token has expired" }
      });
    }

    // Verify the hash matches
    const passwordHashMatch = await bcrypt.compare(refresh_token, storedToken.token_hash);
    if (!passwordHashMatch) {
      return reply.code(401).send({
        success: false,
        error: { code: "INVALID_REFRESH_TOKEN", message: "Invalid refresh token" }
      });
    }

    // Mark token as revoked and generate new one
    storedToken.revoked = true;
    refreshTokensStorage.set(refresh_token, storedToken);

    const newAccessToken = jwt.sign({ userId: storedToken.user_id }, JWT_SECRET, { expiresIn: "1h" });
    const newRefreshToken = uuidv4();
    const newRefreshTokenHash = await bcrypt.hash(newRefreshToken, 10);
    const newExpiresAt = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString();

    // Store new refresh token
    refreshTokensStorage.set(newRefreshToken, {
      token_hash: newRefreshTokenHash,
      expires_at: newExpiresAt,
      revoked: false,
      user_id: storedToken.user_id
    });

    // Update user's refresh token
    const user = usersStorage.get(storedToken.user_id);
    if (user) {
      user.refresh_token = newRefreshToken;
      usersStorage.set(storedToken.user_id, user);
    }

    return {
      success: true,
      data: { access_token: newAccessToken, refresh_token: newRefreshToken }
    };
  });

  // ============================================================
  // Devices Endpoints
  // ============================================================

  fastify.post("/api/v1/devices/pair", { preHandler: [authenticate] }, async (request, reply) => {
    const { user_id, public_key, device_name, hwid } = request.body as {
      user_id: string;
      public_key: string;
      device_name: string;
      hwid: string;
    };

    const device = {
      id: uuidv4(),
      user_id,
      device_name,
      operating_system: "Windows",
      os_version: "",
      status: "paired" as const,
      last_seen_at: new Date().toISOString(),
      created_at: new Date().toISOString(),
      public_key,
      hwid
    };

    devicesStorage.set(device.id, device);
    return {
      success: true,
      data: { device }
    };
  });

  // ... (rest of endpoints would be updated similarly)


  fastify.get("/api/v1/devices", { preHandler: [authenticate] }, async (request, reply) => {
    const userDevices: DeviceIdentity[] = [];
    const userId = (request.user as any).userId;
    for (const [, device] of devicesStorage) {
      if (device.user_id === userId) {
        userDevices.push(device);
      }
    }
    return {
      success: true,
      data: { devices: userDevices }
    };
  });

  fastify.get("/api/v1/devices/:id", { preHandler: [authenticate] }, async (request, reply) => {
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

  fastify.post("/api/v1/devices/:id/revoke", { preHandler: [authenticate] }, async (request, reply) => {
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

  fastify.post("/api/v1/diagnostics", { preHandler: [authenticate] }, async (request, reply) => {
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

  fastify.get("/api/v1/diagnostics/:id", { preHandler: [authenticate] }, async (request, reply) => {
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

  fastify.get("/api/v1/devices/:id/diagnostics", { preHandler: [authenticate] }, async (request, reply) => {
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

  fastify.post("/api/v1/ai/analyze", { preHandler: [authenticate] }, async (request, reply) => {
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

  fastify.post("/api/v1/repairs", { preHandler: [authenticate] }, async (request, reply) => {
    const { device_id, diagnostic_report_id } = request.body as {
      device_id: string;
      diagnostic_report_id?: string;
    };

    const repairJob: RepairJob = {
      id: uuidv4(),
      device_id,
      diagnostic_report_id: diagnostic_report_id || "",
      status: "pending",
      created_at: new Date().toISOString(),
      completed_at: undefined
    };

    repairJobsStorage.set(repairJob.id, { ...repairJob, actions: [] });

    return {
      success: true,
      data: { repair_job_id: repairJob.id }
    };
  });

  fastify.get("/api/v1/repairs/:id", { preHandler: [authenticate] }, async (request, reply) => {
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

  fastify.post("/api/v1/repairs/:id/approve", { preHandler: [authenticate] }, async (request, reply) => {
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

  fastify.post("/api/v1/repairs/:id/reject", { preHandler: [authenticate] }, async (request, reply) => {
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

  fastify.post("/api/v1/repairs/:id/cancel", { preHandler: [authenticate] }, async (request, reply) => {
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

  fastify.get("/api/v1/reports/:id", { preHandler: [authenticate] }, async (request, reply) => {
    const reportId = (request.params as any).id;
    return {
      success: true,
      data: { report_id: reportId, message: "Report data (PDF generation to be implemented)" }
    };
  });

  fastify.get("/api/v1/repairs/history", { preHandler: [authenticate] }, async (request, reply) => {
    const userId = (request.user as any).userId;
    const history: any[] = [];

    for (const [, job] of repairJobsStorage) {
      // In production, query DB filtered by user devices
      history.push(job);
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