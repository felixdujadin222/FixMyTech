-- Initial database schema for FixMyTech AI
-- Migration: 20240101000001

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table
CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  email VARCHAR(255) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Devices table
CREATE TABLE IF NOT EXISTS devices (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  device_name VARCHAR(255) NOT NULL,
  operating_system VARCHAR(100) NOT NULL,
  os_version VARCHAR(50),
  status VARCHAR(50) DEFAULT 'offline' CHECK (status IN ('online', 'offline', 'paired', 'revoked')),
  last_seen_at TIMESTAMP WITH TIME ZONE,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Device credentials table
CREATE TABLE IF NOT EXISTS device_credentials (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  device_id UUID REFERENCES devices(id) ON DELETE CASCADE,
  public_key TEXT NOT NULL,
  credential_status VARCHAR(50) DEFAULT 'active' CHECK (credential_status IN ('active', 'revoked')),
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  revoked_at TIMESTAMP WITH TIME ZONE
);

-- Diagnostic reports table
CREATE TABLE IF NOT EXISTS diagnostic_reports (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  device_id UUID REFERENCES devices(id) ON DELETE CASCADE,
  report_data JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Diagnostic findings table
CREATE TABLE IF NOT EXISTS diagnostic_findings (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  report_id UUID REFERENCES diagnostic_reports(id) ON DELETE CASCADE,
  issue VARCHAR(500) NOT NULL,
  severity VARCHAR(50) NOT NULL CHECK (severity IN ('low', 'medium', 'high')),
  confidence FLOAT NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
  evidence TEXT,
  category VARCHAR(100) DEFAULT 'unknown',
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Repair jobs table
CREATE TABLE IF NOT EXISTS repair_jobs (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  device_id UUID REFERENCES devices(id) ON DELETE CASCADE,
  diagnostic_report_id UUID REFERENCES diagnostic_reports(id),
  status VARCHAR(50) DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'executing', 'completed', 'failed', 'cancelled')),
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  completed_at TIMESTAMP WITH TIME ZONE
);

-- Repair actions table
CREATE TABLE IF NOT EXISTS repair_actions (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  repair_job_id UUID REFERENCES repair_jobs(id) ON DELETE CASCADE,
  action_type VARCHAR(100) NOT NULL,
  action_parameters JSONB DEFAULT '{}',
  risk_level VARCHAR(50) NOT NULL CHECK (risk_level IN ('low', 'medium', 'high')),
  status VARCHAR(50) DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'executing', 'completed', 'failed')),
  approved_at TIMESTAMP WITH TIME ZONE,
  executed_at TIMESTAMP WITH TIME ZONE,
  execution_results JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Repair approvals table
CREATE TABLE IF NOT EXISTS repair_approvals (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  repair_action_id UUID REFERENCES repair_actions(id) ON DELETE CASCADE,
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  decision VARCHAR(20) NOT NULL CHECK (decision IN ('approved', 'rejected')),
  approved_at TIMESTAMP WITH TIME ZONE,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Repair results table
CREATE TABLE IF NOT EXISTS repair_results (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  repair_action_id UUID REFERENCES repair_actions(id) ON DELETE CASCADE,
  execution_status VARCHAR(50) NOT NULL CHECK (execution_status IN ('success', 'failed', 'partial')),
  verification_status VARCHAR(50) CHECK (verification_status IN ('resolved', 'partially_resolved', 'not_resolved', 'verification_failed', 'execution_failed')),
  execution_details JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Repair reports table
CREATE TABLE IF NOT EXISTS repair_reports (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  repair_job_id UUID REFERENCES repair_jobs(id) ON DELETE CASCADE,
  report_data JSONB,
  pdf_reference VARCHAR(500),
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Audit logs table
CREATE TABLE IF NOT EXISTS audit_logs (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  device_id UUID REFERENCES devices(id) ON DELETE SET NULL,
  event_type VARCHAR(100) NOT NULL,
  event_data JSONB,
  timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_devices_user_id ON devices(user_id);
CREATE INDEX IF NOT EXISTS idx_devices_status ON devices(status);
CREATE INDEX IF NOT EXISTS idx_device_credentials_device_id ON device_credentials(device_id);
CREATE INDEX IF NOT EXISTS idx_diagnostic_reports_device_id ON diagnostic_reports(device_id);
CREATE INDEX IF NOT EXISTS idx_diagnostic_findings_report_id ON diagnostic_findings(report_id);
CREATE INDEX IF NOT EXISTS idx_repair_jobs_device_id ON repair_jobs(device_id);
CREATE INDEX IF NOT EXISTS idx_repair_jobs_status ON repair_jobs(status);
CREATE INDEX IF NOT EXISTS idx_repair_actions_job_id ON repair_actions(repair_job_id);
CREATE INDEX IF NOT EXISTS idx_repair_approvals_action_id ON repair_approvals(repair_action_id);
CREATE INDEX IF NOT EXISTS idx_repair_results_action_id ON repair_results(repair_action_id);
CREATE INDEX IF NOT EXISTS idx_repair_reports_job_id ON repair_reports(repair_job_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_device_id ON audit_logs(device_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);

COMMENT ON TABLE users IS 'User accounts for FixMyTech AI';
COMMENT ON TABLE devices IS 'Registered devices associated with user accounts';
COMMENT ON TABLE device_credentials IS 'Device identity credentials for secure communication';
COMMENT ON TABLE diagnostic_reports IS 'System diagnostic collection reports';
COMMENT ON TABLE diagnostic_findings IS 'Identified issues from diagnostics';
COMMENT ON TABLE repair_jobs IS 'Individual repair sessions';
COMMENT ON TABLE repair_actions IS 'Repair actions within a job';
COMMENT ON TABLE repair_approvals IS 'User approval/rejection of repair actions';
COMMENT ON TABLE repair_results IS 'Execution and verification results';
COMMENT ON TABLE repair_reports IS 'Final repair reports with PDF references';
COMMENT ON TABLE audit_logs IS 'Security and operational audit trail';