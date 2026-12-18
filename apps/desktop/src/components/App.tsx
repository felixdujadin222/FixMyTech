import React, { useState, useEffect } from "react";
import { v4 as uuidv4 } from "uuid";

interface Device {
  id: string;
  device_name: string;
  operating_system: string;
  os_version: string;
  status: "online" | "offline" | "paired";
}

const App: React.FC = () => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState<string | null>(null);
  const [refreshToken, setRefreshToken] = useState<string | null>(null);
  const [userId, setUserId] = useState<string | null>(null);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [authError, setAuthError] = useState<string | null>(null);

  const [devices, setDevices] = useState<Device[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [userDescription, setUserDescription] = useState("");
  const [diagnosticResults, setDiagnosticResults] = useState<any | null>(null);
  const [aiDiagnosis, setAiDiagnosis] = useState<any | null>(null);
  const [repairPlan, setRepairPlan] = useState<any | null>(null);
  const [approvalPending, setApprovalPending] = useState(false);

  // Load devices on mount if token exists
  useEffect(() => {
    if (token && userId) {
      loadDevices();
    }
  }, [token, userId]);

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    try {
      const endpoint = authMode === "login" ? "/api/v1/auth/login" : "/api/v1/auth/register";
      const response = await fetch(`http://localhost:3000${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password })
      });
      const data = await response.json();
      if (!response.ok || !data.success) {
        throw new Error(data.error?.message || "Authentication failed");
      }
      setToken(data.data.access_token);
      setRefreshToken(data.data.refresh_token);
      setUserId(data.data.user.id);
    } catch (err: any) {
      setAuthError(err.message);
    }
  };

  const loadDevices = async () => {
    try {
      const response = await fetch("http://localhost:3000/api/v1/devices", {
        headers: { Authorization: `Bearer ${token}` }
      });
      const data = await response.json();
      if (data.success) {
        setDevices(data.data.devices);
        if (data.data.devices.length > 0) {
          setIsConnected(true);
        }
      }
    } catch (error) {
      console.error("Failed to load devices:", error);
    }
  };

  const handleConnect = async () => {
    if (!userId || !token) return;
    try {
      const response = await fetch("http://localhost:3000/api/v1/devices/pair", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          user_id: userId,
          device_name: "Desktop Workstation",
          public_key: "ed25519_mock_pub_key",
          hwid: "hwid_" + uuidv4()
        })
      });
      const data = await response.json();
      if (data.success) {
        setIsConnected(true);
        await loadDevices();
      }
    } catch (error) {
      console.error("Connection failed:", error);
      setIsConnected(false);
    }
  };

  const handleDescribeProblem = async () => {
    if (!userDescription.trim() || !token) return;

    setDiagnosticResults(null);
    setAiDiagnosis(null);
    setRepairPlan(null);
    setApprovalPending(false);

    try {
      // Step 1: Submit diagnostics
      const diagnosticResponse = await fetch("http://localhost:3000/api/v1/diagnostics", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          description: userDescription,
          system_info: {
            cpu: { model: "Intel Core i7", cores: 8, utilization: 82, speed_mhz: 3200 },
            ram: { total_gb: 16, available_gb: 2, utilization_percent: 87 },
            disk: { total_gb: 512, available_gb: 45, utilization_percent: 91, file_system: "NTFS" },
            network: { ip_address: "192.168.1.50", subnet_mask: "255.255.255.0", gateway: "192.168.1.1", dns_servers: ["8.8.8.8"], connectivity: "connected" }
          }
        })
      });

      const diagnostics = await diagnosticResponse.json();
      setDiagnosticResults(diagnostics);

      // Step 2: Get AI analysis
      const aiResponse = await fetch("http://localhost:3000/api/v1/ai/analyze", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          description: userDescription,
          system_info: diagnostics.data
        })
      });

      const analysis = await aiResponse.json();
      setAiDiagnosis(analysis.data.diagnosis);

      // Step 3: Create repair job
      if (analysis.data.diagnosis && devices.length > 0) {
        const repairResponse = await fetch("http://localhost:3000/api/v1/repairs", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`
          },
          body: JSON.stringify({
            device_id: devices[0].id,
            diagnostic_report_id: diagnostics.data.diagnostic_id
          })
        });
        const repairData = await repairResponse.json();
        if (repairData.success) {
          setRepairPlan({
            id: repairData.data.repair_job_id,
            actions: [
              { action_type: "clear_temp_files", description: "Clear temporary files to free up disk space", risk_level: "low", requires_approval: false },
              { action_type: "restart_explorer", description: "Restart Windows Explorer to relieve memory pressure", risk_level: "low", requires_approval: true }
            ]
          });
          setApprovalPending(true);
        }
      }
    } catch (error) {
      console.error("Analysis failed:", error);
    }
  };

  const handleApproveAction = async (actionIndex: number) => {
    if (!repairPlan || !token) return;

    try {
      await fetch(`http://localhost:3000/api/v1/repairs/${repairPlan.id}/approve`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ action_index: actionIndex })
      });
      setApprovalPending(false);
    } catch (error) {
      console.error("Approval failed:", error);
    }
  };

  const handleRejectAction = async () => {
    setApprovalPending(false);
  };

  if (!token) {
    return (
      <div style={{ maxWidth: "400px", margin: "40px auto", padding: "24px", fontFamily: "system-ui, sans-serif", border: "1px solid #e2e8f0", borderRadius: "8px", background: "#f8fafc" }}>
        <h2>FixMyTech AI — {authMode === "login" ? "Sign In" : "Register"}</h2>
        {authError && <p style={{ color: "#dc2626", fontSize: "0.9em" }}>{authError}</p>}
        <form onSubmit={handleAuth}>
          <div style={{ marginBottom: "12px" }}>
            <label style={{ display: "block", marginBottom: "4px", fontSize: "0.9em" }}>Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              style={{ width: "100%", padding: "8px", border: "1px solid #cbd5e1", borderRadius: "4px" }}
            />
          </div>
          <div style={{ marginBottom: "16px" }}>
            <label style={{ display: "block", marginBottom: "4px", fontSize: "0.9em" }}>Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              style={{ width: "100%", padding: "8px", border: "1px solid #cbd5e1", borderRadius: "4px" }}
            />
          </div>
          <button type="submit" style={{ width: "100%", padding: "10px", background: "#3b82f6", color: "white", border: "none", borderRadius: "4px", fontWeight: "bold", cursor: "pointer" }}>
            {authMode === "login" ? "Sign In" : "Create Account"}
          </button>
        </form>
        <p style={{ marginTop: "16px", textAlign: "center", fontSize: "0.9em" }}>
          {authMode === "login" ? "Don't have an account? " : "Already have an account? "}
          <button
            onClick={() => setAuthMode(authMode === "login" ? "register" : "login")}
            style={{ background: "none", border: "none", color: "#3b82f6", cursor: "pointer", textDecoration: "underline", padding: 0 }}
          >
            {authMode === "login" ? "Register" : "Sign In"}
          </button>
        </p>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: "800px", margin: "0 auto", padding: "20px", fontFamily: "system-ui, sans-serif" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px" }}>
        <h1>FixMyTech AI</h1>
        <button
          onClick={() => { setToken(null); setUserId(null); setIsConnected(false); }}
          style={{ padding: "6px 12px", background: "#ef4444", color: "white", border: "none", borderRadius: "4px", cursor: "pointer" }}
        >
          Sign Out
        </button>
      </div>

      {/* Connection Status */}
      <div style={{ background: "#f0f9ff", border: "1px solid #3b82f6", borderRadius: "8px", padding: "12px", marginBottom: "20px" }}>
        <h3>Device Pairing & Status</h3>
        <p>{isConnected ? `Connected (${devices.length} device(s) paired)` : "Device not paired with cloud"}</p>
        {!isConnected && (
          <button onClick={handleConnect} style={{ padding: "8px 16px", background: "#3b82f6", color: "white", border: "none", borderRadius: "4px", cursor: "pointer" }}>
            Pair Device
          </button>
        )}
      </div>

      {/* Problem Description */}
      <div style={{ background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: "8px", padding: "16px", marginBottom: "20px" }}>
        <h3>Describe Your Computer Problem</h3>
        <p style={{ marginBottom: "12px", color: "#64748b" }}>
          Tell the AI technician what's happening. Be as specific as you can.
        </p>
        <textarea
          value={userDescription}
          onChange={(e) => setUserDescription(e.target.value)}
          placeholder="e.g., My computer has become very slow. Applications take too long to open, and sometimes the computer freezes."
          rows={3}
          style={{ width: "100%", padding: "8px", border: "1px solid #cbd5e1", borderRadius: "4px", marginBottom: "12px" }}
        ></textarea>
        <button
          onClick={handleDescribeProblem}
          disabled={!userDescription.trim() || !isConnected}
          style={{ padding: "8px 16px", background: isConnected ? "#10b981" : "#94a3b8", color: "white", border: "none", borderRadius: "4px", cursor: isConnected ? "pointer" : "not-allowed" }}
        >
          {isConnected ? "Analyze Problem" : "Pair Device First"}
        </button>
      </div>

      {/* AI Diagnosis */}
      {aiDiagnosis && (
        <div style={{ background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: "8px", padding: "16px", marginBottom: "20px" }}>
          <h3>AI Diagnosis</h3>
          <p style={{ marginBottom: "12px", color: "#64748b" }}>{aiDiagnosis.summary || "Analyzing..."}</p>
          {aiDiagnosis.findings && aiDiagnosis.findings.length > 0 && (
            <ul style={{ margin: "0", paddingLeft: "20px" }}>
              {aiDiagnosis.findings.map((f: any, i: number) => (
                <li key={i} style={{ marginBottom: "8px" }}>
                  <strong>{f.issue}:</strong> {f.evidence}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Repair Plan */}
      {repairPlan && approvalPending && (
        <div style={{ background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: "8px", padding: "16px", marginBottom: "20px" }}>
          <h3>Repair Plan</h3>
          <p style={{ color: "#dc2626", fontWeight: "bold" }}>Review the proposed actions below and approve or reject each one.</p>
          <ul style={{ margin: "0", paddingLeft: "20px" }}>
            {repairPlan.actions.map((action: any, i: number) => (
              <li key={i} style={{ marginBottom: "12px" }}>
                <div style={{ fontWeight: "bold", marginBottom: "4px" }}>
                  {action.action_type.replace(/_/g, " ")}
                </div>
                <p style={{ margin: "4px 0", fontSize: "0.9em" }}>
                  {action.description}
                </p>
                <p style={{ fontSize: "0.8em", color: "#64748b" }}>
                  Risk: {action.risk_level} | {action.requires_approval ? "Approval required" : "Auto-execute"}
                </p>
                <div style={{ marginTop: "8px" }}>
                  <button onClick={() => handleApproveAction(i)} style={{ marginRight: "8px", padding: "4px 8px", background: "#10b981", color: "white", border: "none", borderRadius: "4px", fontSize: "0.8em", cursor: "pointer" }}>
                    Approve
                  </button>
                  <button onClick={handleRejectAction} style={{ padding: "4px 8px", background: "#ef4444", color: "white", border: "none", borderRadius: "4px", fontSize: "0.8em", cursor: "pointer" }}>
                    Reject
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};

export default App;
