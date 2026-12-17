# FixMyTech AI

**Your Intelligent Computer Technician**

A secure AI-powered computer diagnostics and repair platform.

## Quick Start

This is a new project from scratch. See the [Product Requirements Document](PRD.md) for full specifications.

## Project Structure

```
FixMyTech-AI/
├── apps/
│   ├── desktop/          # Tauri 2 + React desktop application
│   ├── cloud-api/        # Node.js Fastify API
│   └── web-dashboard/    # Web dashboard (future)
│
├── agent/                # Local diagnostic and repair agent
│   └── windows/          # Windows-specific collectors and actions
│
├── packages/             # Shared TypeScript types and schemas
│   ├── shared-types/
│   ├── api-contracts/
│   └── diagnostic-schemas/
│
├── knowledge-base/       # Curated troubleshooting knowledge
│   ├── windows/
│   ├── networking/
│   ├── hardware/
│   └── troubleshooting/
│
├── database/             # PostgreSQL migrations and schema
│   ├── migrations/
│   └── schema/
│
├── tests/                # Unit, integration, and security tests
│   ├── unit/
│   ├── integration/
│   ├── security/
│   └── diagnostic/
│
├── docs/                 # Architecture and development documentation
│   ├── architecture/
│   ├── api/
│   ├── security/
│   └── development/
│
├── docker-compose.yml    # Development services
├── README.md             # This file
└── .gitignore           # Git ignore rules
```

## Development Phases

Follow the [development roadmap](PRD.md#12-development-roadmap) incrementally:

- **Phase 1**: Project Foundation - monorepo setup, dev environment, basic interfaces
- **Phase 2**: Authentication and Device Pairing
- **Phase 3**: Local Diagnostic Agent
- **Phase 4**: AI Diagnosis
- **Phase 5**: Repair Planning and Approval
- **Phase 6**: Controlled Repair Execution
- **Phase 7**: Verification and Reporting
- **Phase 8**: Testing and Beta Release

See [PRD.md](PRD.md) for complete product specifications and acceptance criteria.