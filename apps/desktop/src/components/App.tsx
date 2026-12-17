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
  const [devices, setDevices] = useState<Device[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [userDescription, setUserDescription] = useState("");
  const [diagnosticResults, setDiagnosticResults] = useState<any | null>(null);
  const [aiDiagnosis, setAiDiagnosis] = useState<any | null>(null);
  const [repairPlan, setRepairPlan] = useState<any | null>(null);
  const [approvalPending, setApprovalPending] = useState(false);

  // Load devices on mount
  useEffect(() => {
    // TODO: Load devices from cloud API
    // const loadDevices = async () => { ... };
    // loadDevices();
  }, []);

  const handleConnect = async () => {
    try {
      setIsConnected(true);
      // TODO: Pair device with cloud API
      // const pairResponse = await fetch("/api/v1/devices/pair", {
      //   method: "POST",
      //   headers: { "Content-Type": "application/json" },
      //   body: JSON.stringify({ device_name: "Workstation", public_key: "..." })
      // });
      setDevices([{ id: uuidv4(), device_name: "Workstation", operating_system: "Windows", os_version: "11", status: "paired" }]);
    } catch (error) {
      console.error("Connection failed:", error);
      setIsConnected(false);
    }
  };

  const handleDescribeProblem = async () => {
    if (!userDescription.trim()) return;

    setDiagnosticResults(null);
    setAiDiagnosis(null);
    setRepairPlan(null);
    setApprovalPending(false);

    try {
      // Step 1: Submit diagnostics
      const diagnosticResponse = await fetch("/api/v1/diagnostics", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ description: userDescription })
      });

      const diagnostics = await diagnosticResponse.json();

      // Step 2: Get AI analysis
      const aiResponse = await fetch("/api/v1/ai/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          description: userDescription,
          system_info: diagnostics
        })
      });

      const analysis = await aiResponse.json();
      setAiDiagnosis(analysis);

      // Step 3: Generate repair plan
      if (analysis.repair_plan && analysis.repair_plan.length > 0) {
        setRepairPlan(analysis.repair_plan);
        setApprovalPending(true);
      }
    } catch (error) {
      console.error("Analysis failed:", error);
    }
  };

  const handleApproveAction = async (actionIndex: number) => {
    if (!repairPlan?.actions?.[actionIndex]) return;

    try {
      const response = await fetch(`/api/v1/repairs/${repairPlan.id}/approve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action_index: actionIndex })
      });

      const result = await response.json();
      // Execute the approved repair locally
      await executeRepairLocally(repairPlan.actions[actionIndex]);
    } catch (error) {
      console.error("Approval failed:", error);
    }
  };

  const handleRejectAction = async () => {
    setApprovalPending(false);
  };

  const executeRepairLocally = async (action: any) => {
    // TODO: Execute repair via local agent
    // const localAgent = new FixMyTechAgent();
    // await localAgent.execute(action);
    console.log("Executing repair locally:", action);
    setApprovalPending(false);
  };

  return (
    <div style={{ maxWidth: "800px", margin: "0 auto", padding: "20px", fontFamily: "system-ui, sans-serif" }}>
      <h1>FixMyTech AI</h1>

      {/* Connection Status */}
      <div style={{ background: "#f0f9ff", border: "1px solid #3b82f6", borderRadius: "8px", padding: "12px", marginBottom: "20px" }}>
        <h3>Connection Status</h3>
        <p>{isConnected ? "Connected to cloud platform" : "Not connected"}</p>
        <button onClick={handleConnect} disabled={isConnected}>
          {isConnected ? "Connected" : "Connect Device"}
        </button>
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
        <button onClick={handleDescribeProblem} disabled={!userDescription.trim() || !isConnected}>
          {isConnected ? "Analyze Problem" : "Connect Device First"}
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
      }}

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
                  <button onClick={() => handleApproveAction(i)} style={{ marginRight: "8px", padding: "4px 8px", background: "#10b981", color: "white", border: "none", borderRadius: "4px", fontSize: "0.8em" }}>
                    Approve
                  </button>
                  <button onClick={handleRejectAction} style={{ padding: "4px 8px", background: "#ef4444", color: "white", border: "none", borderRadius: "4px", fontSize: "0.8em" }}>
                    Reject
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Repair History Preview */}
      <div style={{ background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: "8px", padding: "16px", marginTop: "20px" }}>
        <h3>Repair History</h3>
        <p style={{ color: "#64748b", fontSize: "0.9em" }}>
          Previous repair sessions will appear here.
        </p>
      </div>
    </div>
  );
};

export default App;