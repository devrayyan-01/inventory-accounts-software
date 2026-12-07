# Inventory Accounts Software

Inventory, distribution, and accounting for pharmaceutical and surgical businesses in Pakistan.

The owner selected ERPNext and Docker on 12 November 2026. Each company is a separate business with separate data and books. The local Docker foundation now runs company sites, the custom distribution app and a separate restore environment. The shared native Desk theme is implemented on both company sites. The separate sample frontend has been removed. Client feature-profile enforcement and central administration remain Phase 2 work.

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

## Repository map

This is a native Frappe app, with frontend and backend code together:

| Location | Purpose |
|---|---|
| `apps/distribution_suite/distribution_suite/public/js/` | Desk navigation, theme controls and live-view JavaScript |
| `apps/distribution_suite/distribution_suite/public/css/` | Shared interface styles and theme colours |
| `apps/distribution_suite/distribution_suite/public/images/` | Brand and product image assets |
| `apps/distribution_suite/distribution_suite/` | Python hooks, permissions, navigation and distribution modules |
| `deploy/` | Docker image, Compose services and pinned versions |
| `tests/` | Python, JavaScript and browser verification |

The active development checkout is `.local/worktrees/phase-01` beneath the project vault. ERPNext and Frappe core code is installed into the Docker image from the pinned upstream versions; the custom app extends it. There is no separate Next.js frontend in this project.

## Current evidence

- Git repository and standard Obsidian project memory initialised.
- Docker client/engine 29.6.2 and Compose 5.3.1 detected on this Windows host; the engine uses Linux containers.
- Company login and cross-site session checks passed; native stock/accounting transactions and reports reconciled; an isolated restore recovered stock, balances, private files and an encrypted setting.
- [Local development](docs/operations/local-development.md), [site setup](docs/operations/site-setup.md), [backup/restore](docs/operations/backup-restore.md).
- [Native Desk design and full business scope](docs/design/simplified-navigation.md). Use the existing Desk at `http://company-a.localhost:8090/desk/accounts/accounting`.
- [Native Desk controls and rollout](docs/operations/native-desk.md), [verified UI evidence](docs/evidence/native-desk-appearance.md).
- [Refined native design and verification](docs/evidence/trivio-desk-refinement.md): clearer module labels, compact typography, dashboard cards and shared forms. The app displays as ERP System, with Inventory, Sales and Purchases terminology.
- [Illustrated local demo](docs/operations/demo.md): `http://demo.localhost:8090/desk/accounts/dashboard-view/Accounts`, with five image-equipped products and reconciled native transactions.
- No production secrets or business records belong in this repository.

See [Current State](Memory/Current%20State.md) for current implementation state.

- [Simplified native Desk verification](docs/evidence/simple-native-desk.md): curated six-section navigation, floating sidebar, theme colours, account-tree styling and tutorial removal.
