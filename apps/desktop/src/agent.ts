import { Command } from '@tauri-apps/plugin-shell';

export interface AgentFinding {
  id: string;
  title: string;
  description: string;
  severity: "critical" | "high" | "medium" | "low";
  category: string;
  evidence: Record<string, any>;
  suggested_actions: string[];
  confidence: number;
}

export interface AiDiagnosis {
  summary: string;
  findings: AgentFinding[];
  overall_severity: "critical" | "high" | "medium" | "low";
}

export interface RepairAction {
  id: string;
  action_type: string;
  description: string;
  reason: string;
  evidence: string[];
  expected_result: string;
  risk_level: "low" | "medium" | "high";
  requires_approval: boolean;
  requires_restart: boolean;
  backup_required: boolean;
  approval_token: string;
}

export interface DiagnoseResult {
  diagnostic_id: string;
  device_id: string;
  findings: AgentFinding[];
  diagnosis: AiDiagnosis;
}

export interface ExecuteRepairResult {
  action_id: string;
  success: boolean;
  output: string;
  error?: string;
  duration_ms: number;
}

class AgentClient {
  private child: any = null;
  private requestId = 0;
  private pendingRequests = new Map<number, { resolve: (val: any) => void; reject: (err: any) => void }>();
  private progressCallbacks = new Map<string, (params: any) => void>();
  private buffer = "";

  private async ensureSpawned() {
    if (this.child) return;
    try {
      const command = Command.sidecar("fixmytech-local-agent");

      command.stdout.on('data', (line: string) => {
        this.buffer += line;
        let newlineIndex;
        while ((newlineIndex = this.buffer.indexOf('\n')) !== -1) {
          const jsonLine = this.buffer.slice(0, newlineIndex).trim();
          this.buffer = this.buffer.slice(newlineIndex + 1);
          if (!jsonLine) continue;

          try {
            const msg = JSON.parse(jsonLine);
            // Check if response (has id)
            if (msg.id !== undefined && this.pendingRequests.has(msg.id)) {
              const { resolve, reject } = this.pendingRequests.get(msg.id)!;
              this.pendingRequests.delete(msg.id);
              if (msg.error) {
                reject(new Error(msg.error.message || JSON.stringify(msg.error)));
              } else {
                resolve(msg.result);
              }
            } else if (msg.method === "repair_progress") {
              const cb = this.progressCallbacks.get(msg.params.action_id);
              if (cb) cb(msg.params);
            }
          } catch (e) {
            console.error("Failed to parse sidecar output line:", jsonLine, e);
          }
        }
      });

      command.stderr.on('data', (data: string) => {
        console.error("Local Agent stderr:", data);
      });

      this.child = await command.spawn();
    } catch (error) {
      console.error("Failed to spawn local agent sidecar:", error);
      throw error;
    }
  }

  private async request<T>(method: string, params: Record<string, any>): Promise<T> {
    await this.ensureSpawned();
    const id = ++this.requestId;
    const req = {
      jsonrpc: "2.0",
      method,
      params,
      id
    };

    return new Promise(async (resolve, reject) => {
      this.pendingRequests.set(id, { resolve, reject });
      try {
        await this.child.write(JSON.stringify(req) + "\n");
      } catch (err) {
        this.pendingRequests.delete(id);
        reject(err);
      }
    });
  }

  async diagnose(problemDescription: string, deviceToken: string): Promise<DiagnoseResult> {
    const result = await this.request<any>("diagnose", {
      problem_description: problemDescription,
      device_token: deviceToken,
    });
    return result;
  }

  async executeRepair(
    actionId: string,
    approvalToken: string,
    onProgress: (params: any) => void
  ): Promise<ExecuteRepairResult> {
    this.progressCallbacks.set(actionId, onProgress);
    try {
      const result = await this.request<ExecuteRepairResult>("execute_repair", {
        action_id: actionId,
        approval_token: approvalToken,
      });
      this.progressCallbacks.delete(actionId);
      return result;
    } catch (err) {
      this.progressCallbacks.delete(actionId);
      throw err;
    }
  }

  async checkHealth(): Promise<{ healthy: boolean; message: string }> {
    try {
      await this.ensureSpawned();
      return { healthy: true, message: "Local agent sidecar running" };
    } catch (err: any) {
      return { healthy: false, message: err.message };
    }
  }
}

export const agentClient = new AgentClient();
