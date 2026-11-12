# Inventory Accounts Software

Inventory, distribution, and accounting for pharmaceutical and surgical businesses in Pakistan.

The owner selected ERPNext and Docker on 12 November 2026. Each company is a separate business with separate data and books. This repository currently contains project setup and planning documents; no ERP deployment has been created.

## Start here

1. [Complete phased plan](docs/superpowers/plans/2026-11-12-complete-project-plan.md)
2. [Architecture and execution design](docs/superpowers/specs/2026-11-12-architecture-and-execution.md)
3. [Phase 1 detailed execution plan](docs/superpowers/plans/2026-11-12-phase-01-docker-foundation.md)
4. [Original developer handoff](docs/reference/developer-handoff.md)
5. [Decisions and questions](docs/decisions/decision-register.md)

The original handoff is retained as a requirements reference. Its repository-selection discussion is superseded by the owner's ERPNext choice. The numbered phases in the complete project plan supersede the handoff's preliminary milestone numbering.

## Development approach

Recommended architecture: a modular monolith for company operations, plus a separate administration application for company lifecycle and central monitoring. Native ERPNext owns stock and accounting. Custom modules extend it through supported Frappe mechanisms.

Recommended execution: one phase at a time, small testable tasks, independent review for accounting/access changes, and verified Git checkpoints. Phase plans are refined against the pinned source before their code is written.

## Current evidence

- Git repository and standard Obsidian project memory initialised.
- Docker client/engine 29.6.2 and Compose 5.3.1 detected on this Windows host; the engine uses Linux containers.
- Docker connectivity was verified with a read-only version request. Application startup, migration, and accounting tests have not run.
- No production secrets or business records belong in this repository.

See [Current State](Memory/Current%20State.md) for current implementation state.
