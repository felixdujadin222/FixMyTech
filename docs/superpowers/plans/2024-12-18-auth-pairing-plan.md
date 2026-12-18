# Phase 2: Authentication and Device Pairing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement secure user authentication (bcrypt + JWT with refresh tokens) and asymmetric device pairing (Ed25519 public key registration and HWID binding).

**Architecture:** The Cloud API manages user accounts, password hashes, JWT validation, and registered device public keys. The Desktop App integrates crypto storage for local keys and UI flows for login/register and pairing.

**Tech Stack:** Fastify, TypeScript, PostgreSQL, Bcrypt, JSON Web Tokens (JWT), Tauri 2, React.

**Spec:** `docs/superpowers/specs/2024-12-18-auth-pairing-design.md`

## Global Constraints
- Passwords must be hashed using bcrypt with appropriate work factor.
- Device identity must use asymmetric keys (Ed25519) with public keys stored in PostgreSQL.
- API endpoints must enforce least-privilege token verification.
- All code must strictly adhere to shared TypeScript type definitions.

## Review Focus
1. **Invalid JWT/Expired Token:** API must reject expired or malformed tokens with 401 Unauthorized.
2. **Device Impersonation:** Device pairing requests must validate HWID consistency.
3. **Password Complexity:** Registration should reject empty or overly weak passwords.
4. **Revoked Device Check:** Revoked devices must be blocked from submitting diagnostics.
5. **Token Reuse/Rotation:** Refresh token reuse must invalidate the token chain.

---

### Task 1: Update Shared Types for Auth and Pairing

**Files:**
- Modify: `packages/shared-types/index.ts`

**Interfaces:**
- Consumes: None
- Produces: `AuthResponse`, `RefreshTokenRequest`, `DevicePairingPayload`

- [ ] **Step 1: Add authentication and session types to `packages/shared-types/index.ts`**

```typescript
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
```

- [ ] **Step 2: Commit changes**

```bash
git add packages/shared-types/index.ts
git commit -m "feat(shared-types): add auth and device pairing contracts"
```

---

### Task 2: Enhance Database Migration for Refresh Tokens & HWID

**Files:**
- Create: `database/migrations/20240101000002_auth_refresh_tokens.sql`

**Interfaces:**
- Consumes: `users`, `devices` tables from initial schema
- Produces: `refresh_tokens` table, `hwid` column on `devices`

- [ ] **Step 1: Create migration script**

```sql
-- Migration: 20240101000002_auth_refresh_tokens.sql

ALTER TABLE devices ADD COLUMN IF NOT EXISTS hwid VARCHAR(255) UNIQUE;

CREATE TABLE IF NOT EXISTS refresh_tokens (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  token_hash VARCHAR(255) NOT NULL,
  expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
  revoked BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user_id ON refresh_tokens(user_id);
```

- [ ] **Step 2: Commit changes**

```bash
git add database/migrations/20240101000002_auth_refresh_tokens.sql
git commit -m "feat(database): add refresh tokens table and hwid device column"
```

---

### Task 3: Secure Cloud API Authentication Endpoints

**Files:**
- Modify: `apps/cloud-api/package.json`
- Modify: `apps/cloud-api/src/index.ts`

**Interfaces:**
- Consumes: `packages/shared-types`
- Produces: Secure `/api/v1/auth/register`, `/api/v1/auth/login`, and JWT middleware

- [ ] **Step 1: Install bcrypt and jsonwebtoken in `apps/cloud-api`**

```bash
npm install bcrypt jsonwebtoken
npm install --save-dev @types/bcrypt @types/jsonwebtoken
```

- [ ] **Step 2: Implement password hashing and JWT issuance in `apps/cloud-api/src/index.ts`**

Update the Fastify routes to use real bcrypt hashing and JWT generation.

- [ ] **Step 3: Commit changes**

```bash
git add apps/cloud-api/package.json apps/cloud-api/package-lock.json apps/cloud-api/src/index.ts
git commit -m "feat(cloud-api): implement bcrypt hashing and JWT authentication"
```

---

### Task 4: Secure Device Pairing with HWID and Public Key

**Files:**
- Modify: `apps/cloud-api/src/index.ts`

**Interfaces:**
- Consumes: `DevicePairingPayload` from shared-types
- Produces: Validated device registration storing public key and HWID

- [ ] **Step 1: Update `/api/v1/devices/pair` in `apps/cloud-api/src/index.ts` to store `public_key` and `hwid`**

- [ ] **Step 2: Commit changes**

```bash
git add apps/cloud-api/src/index.ts
git commit -m "feat(cloud-api): add public key and HWID validation to device pairing"
```

---

### Task 5: Desktop App Authentication and Pairing UI

**Files:**
- Modify: `apps/desktop/src/components/App.tsx`

**Interfaces:**
- Consumes: Cloud API auth and pairing endpoints
- Produces: Fully interactive login/register form and secure pairing state in Tauri UI

- [ ] **Step 1: Add Login/Register view and state to `apps/desktop/src/components/App.tsx`**

- [ ] **Step 2: Commit changes**

```bash
git add apps/desktop/src/components/App.tsx
git commit -m "feat(desktop): add authentication and device pairing UI screens"
```

---

### Task 6: Verification and Integration Test

**Files:**
- Create: `tests/integration/auth_pairing_test.ts`

**Interfaces:**
- Consumes: Complete API and shared types
- Produces: Automated integration test verifying auth flow and device pairing

- [ ] **Step 1: Write integration test for register -> login -> pair flow**

- [ ] **Step 2: Run verification**

- [ ] **Step 3: Commit changes**

```bash
git add tests/integration/auth_pairing_test.ts
git commit -m "test(integration): verify auth and device pairing workflow"
```
