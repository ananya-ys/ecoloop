# Phase deliverables — ECO-LOOP

This is a single integrated codebase. The outputs below are cumulative: later phases reuse earlier contracts and modules instead of duplicating implementations.

| Phase | Deliverable in this repository | Gate before proceeding |
|---|---|---|
| 1. Foundation/runtime | FastAPI entry point, configuration, health endpoint, React/Vite app, local PostgreSQL Compose service, local CI workflow | Health endpoint, frontend loads, Python tests and frontend build pass |
| 2. Data/domain | SQLAlchemy entities for users, collection points, waste records, forecasts, schedules, routes, recovery, stakeholders, matches and audit logs; Pydantic validation; seed script; Alembic environment | Invalid quantities/coordinates rejected; observations and collection points persist |
| 3. Authentication/authorization | bcrypt password hashing, JWT issuance/validation, protected endpoints, role dependencies, audit events | Password never returned, duplicate email rejected, unauthorized requests fail closed |
| 4. Classification/segregation | MIME/size/content validation, generated upload filenames, classifier adapter, model version metadata, category-to-segregation rules | Valid image produces a persisted record and advice; malformed image is rejected |
| 5. Forecasting | Historical daily aggregation, bounded trend baseline, horizon generation, persisted forecast scope/date/model metadata | Empty history fails clearly; forecast records persist with limitations disclosed |
| 6. Scheduling | Forecast-aware capacity allocation, split jobs for large quantities, priority and rationale | No schedule without forecasts/active points; no planned job exceeds point capacity |
| 7. Routing | Coordinate validation, nearest-neighbour and reverse candidate orders, OSRM road metrics, timeout/failure fallback, persisted route audit | Invalid schedule IDs rejected; road metrics are null if unavailable, never invented |
| 8. Recovery/matching | Rule-based recovery pathways, material acceptance filter, capacity filter, explainable scores and match rationale | Incompatible or under-capacity stakeholders are excluded; no transaction is implied |
| 9. Workflow/dashboard | API-backed dashboard metrics and alerts; UI for auth, observations, classification, forecasting, scheduling, routing and recovery/matching | Full workflow can be exercised locally through UI and API docs |
| 10. Evaluation/final verification | Unit/domain/API workflow tests, frontend production build command, acceptance checklist, architecture/runbook, model limitations | All automated checks pass and the manual acceptance path is completed |

## Status note

The repository has been generated and Python source syntax plus frontend package JSON were statically checked. Full automated tests and the frontend build were **not run in this environment** because the environment cannot reach the package registry to install missing dependencies. Run the checks locally after installing the pinned dependencies and fix any environment-specific failures before marking the project accepted.
