# Design Doc: Phase 2 - Authentication and Device Pairing (Security-Hardened)

## Intent
To establish a cryptographically secure identity layer for FixMyTech AI. This ensures that users can manage their accounts securely and that the platform only interacts with verified, hardware-bound devices via asymmetric key authentication.

## The Why
FixMyTech AI will eventually perform system-level diagnostics and repairs. A simple "username/password" scheme is insufficient. By using asymmetric keys (Ed25519) and Hardware ID (HWID) binding, we ensure that even if a user's password is compromised, an attacker cannot easily impersonate their specific hardware or execute repairs without access to the local device's private key.

## Goals
- **Secure User Identity:** Password hashing using Argon2 or Bcrypt.
- **Session Persistence:** JWT-based access tokens with secure Refresh Token rotation.
- **Hardware Binding:** Generate a unique Device Fingerprint (HWID) to prevent credential cloning.
- **Asymmetric Pairing:** Local device generates an Ed25519 keypair; public key is sent to Cloud API.
- **Protected API Layer:** Middleware to enforce Least Privilege for both User and Device tokens.

## Non-Goals
- Multi-Factor Authentication (MFA) - Deferred to Phase 8.
- Social Logins (Google/GitHub) - Out of scope for MVP.
- Web Dashboard - Focus remains on the Tauri Desktop app for now.

## Anti-Goals
- Storing private keys in the cloud (Private keys MUST remain local).
- Sending plaintext passwords over the wire (HTTPS only).

## Constraints
- Must use Tauri 2 compatible plugins for system access.
- Backend must remain Node.js (Fastify).
- Database is PostgreSQL.

## Approaches
- **Approach A: Simple MVP** (Rejected: Too weak for system repair context).
- **Approach B: Security-Hardened** (Selected: Uses Ed25519 keys, HWID binding, and refresh tokens).
- **Approach C: User-Friendly Codes** (Rejected: Better for web-to-app flows, adds unnecessary complexity for direct app login).

## The "How" (Decided)
1. **User Auth:** Use `fastify-jwt` for token management and `bcrypt` for hashing. Store refresh tokens in the database to allow remote "Log out from all devices."
2. **Device Handshake:** 
   - Tauri app uses a crypto library (e.g., `tweetnacl` or native plugin) to generate an Ed25519 keypair.
   - Private key is stored in the **Windows Credential Manager** (via `tauri-plugin-stronghold` or `tauri-plugin-keychain`).
   - Public key + HWID (Machine UUID) are sent to `/api/v1/devices/pair`.
3. **API Access:** 
   - `UserToken`: For account management and viewing all devices.
   - `DeviceToken`: For uploading diagnostics and receiving repair instructions. Bound to a specific `device_id`.

## What's Left to the Builder
- Selection of specific UI components for the Login/Register screens.
- Implementation of the `HWID` generator (choosing which system fields to hash for the fingerprint).
- Error handling strategies for "Device Revoked" scenarios.
- Database migration design for the `refresh_tokens` and `device_fingerprints` tables.
