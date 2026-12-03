# ECO-LOOP Phase Acceptance Checklist

Do not mark a phase complete based only on an HTTP 200 response. Keep the command output or test result for each item.

## Phase 1 — Foundation and local runtime
- [ ] `docker compose ps -a` shows database, API, and frontend running; database/API health checks are healthy.
- [ ] `GET /health` returns `status=ok`.
- [ ] `GET /ready` confirms database connectivity.
- [ ] `http://localhost:5174` loads and browser console has no fatal startup errors.

## Phase 2 — Data contracts and database
- [ ] Create a valid waste record and retrieve it after the request.
- [ ] Invalid category, quantity, timestamp, and scope return clear validation errors.
- [ ] Collection points and stakeholders can be created and listed.
- [ ] Demo seed creates 3,780 synthetic historical observations and does not duplicate them on re-run.

## Phase 3 — Authentication and authorization
- [ ] Registration stores a bcrypt password hash, never plain-text password.
- [ ] Login returns a bearer token; `/auth/me` works with it.
- [ ] Missing/invalid token returns `401`.
- [ ] Operator cannot read protected audit logs (`403`).
- [ ] Public registration cannot grant admin role.

## Phase 4 — Classification and segregation
- [ ] Valid JPG/PNG/WebP upload passes file validation.
- [ ] Invalid or oversized image returns a controlled validation error.
- [ ] Model loading failure returns a controlled `503`; API liveness remains healthy.
- [ ] Category and segregation guidance have the documented response shape.
- [ ] Evaluate predictions on a labelled dataset before claiming accuracy. Model scores are not calibrated probabilities; model is not yet validated on ECO-LOOP images.

## Phase 5 — Forecasting
- [ ] Forecast is generated and persisted for a scope/category with seeded history.
- [ ] Empty/missing history returns a useful message.
- [ ] Forecast quantities are checked against held-out historical data before operational use.

## Phase 6 — Scheduling
- [ ] Schedule uses real persisted forecast IDs and collection-point capacities.
- [ ] Invalid or duplicate forecast IDs are rejected.
- [ ] Every generated job respects configured capacity or returns a controlled error.

## Phase 7 — Routing
- [ ] Valid schedules produce a stop order.
- [ ] When OSRM responds, road distance/time are populated from the response.
- [ ] When OSRM is unavailable, no fabricated road metrics are returned.

## Phase 8 — Recovery and circular matching
- [ ] Recovery recommendation is persisted for a waste record.
- [ ] Matching filters by accepted category/capacity and reports rationale.
- [ ] Repeating recovery/matching requests is idempotent where specified.

## Phase 9 — Dashboard and frontend
- [ ] Dashboard metrics reconcile with database records.
- [ ] Navigation controls scroll to relevant working panels.
- [ ] Forms show validation/API errors and success messages.
- [ ] Browser console and network tab contain no unexplained failures.

## Phase 10 — Full verification
- [ ] `.\test.ps1` passes backend tests, frontend production build, health, and readiness checks.
- [ ] `.\smoke-test.ps1` completes the end-to-end workflow.
- [ ] Model evaluation, limitations, and unresolved failures are documented honestly.
