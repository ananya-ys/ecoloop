# ECO-LOOP — Complete Setup and Testing Guide

This guide targets Windows + PowerShell + Docker Desktop and the complete codebase in this ZIP. It describes a local development setup, not cloud deployment.

## 1. Start from a clean, separate folder

1. Extract the ZIP to a **new folder**, for example `D:\ecoloop_complete_fixed`. Keep the previous project copy untouched until this version passes tests.
2. Open Docker Desktop and wait for the engine to finish starting.
3. Open PowerShell in the new folder (the one containing `docker-compose.yml`). Check:

   ```powershell
   docker --version
   docker compose version
   ```

4. Run the one-command setup:

   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\setup.ps1
   ```

`setup.ps1` creates a local `.env` with a generated signing secret if one does not exist, selects alternate host ports for this project, builds and starts the services, waits for API/database readiness, adds demo data, and tries to download/cache the classifier model. It never removes database volumes.

## 2. Local URLs and ports

| Component | URL / port | Purpose |
|---|---|---|
| Frontend | `http://localhost:5174` | React UI |
| Swagger | `http://localhost:8001/docs` | Inspect and test all API endpoints |
| Liveness | `http://localhost:8001/health` | Confirms API process responds |
| Readiness | `http://localhost:8001/ready` | Confirms database connectivity |
| PostgreSQL host port | `5435` | Optional external DB inspection; API uses service DNS internally |

The alternate port defaults avoid clashing with the earlier ECO-LOOP stack commonly using ports 5173, 8000, and 5434. If those new ports are already occupied, edit `FRONTEND_HOST_PORT`, `API_HOST_PORT`, and `POSTGRES_HOST_PORT` in `.env`; when changing API port, also change `VITE_API_URL` in `docker-compose.yml`, then run `docker compose up -d`.

## 3. Check that services are healthy

```powershell
docker compose ps -a
docker compose logs --tail=120 api
docker compose logs --tail=80 frontend
docker compose logs --tail=80 db
Invoke-RestMethod http://localhost:8001/health
Invoke-RestMethod http://localhost:8001/ready
```

Expected status: `db` healthy, `api` running/healthy, and `frontend` running. If API exits, read the first traceback from `docker compose logs --tail=150 api`; don't delete database volumes to solve Python dependency or import errors.

## 4. Demo data (synthetic)

The setup script runs this automatically; it is safe to run again:

```powershell
docker compose exec -T api python -m scripts.seed_demo
```

The seed fills missing named collection points and stakeholders and adds any missing synthetic scope/category/date observations. It is safe to rerun and preserves existing/manual data. It does not truncate or overwrite existing data. It includes:

- 90 days × 6 scopes × 7 waste-record categories = **3,780 synthetic waste records**.
- **8 collection points** distributed around illustrative Bengaluru coordinates.
- **12 potential recovery/resource stakeholders** with sample accepted material categories and capacities.

All waste quantities, locations, partner names and capacities are synthetic test data, not real municipal measurements or verified commercial commitments. Existing earlier seed/manual rows are preserved.

Check counts:

```powershell
docker compose exec -T api python -c "from app.db import SessionLocal; from app.models import WasteRecord, CollectionPoint, Stakeholder; d=SessionLocal(); print('waste_records=',d.query(WasteRecord).count()); print('synthetic_seed=',d.query(WasteRecord).filter(WasteRecord.source=='synthetic_seed').count()); print('collection_points=',d.query(CollectionPoint).count()); print('stakeholders=',d.query(Stakeholder).count()); d.close()"
```

## 5. Create an account

Open `http://localhost:5174`, select **Register**, and create a test account. Use `operator` role for the complete workflow. A valid password is 10–72 UTF-8 bytes. The app does not ship with a hard-coded user or password.

You can also use Swagger:

`POST /api/v1/auth/register`:

```json
{
  "email": "ecoloop.operator@example.com",
  "full_name": "ECO-LOOP Test Operator",
  "password": "LocalTestPass@2026",
  "role": "operator"
}
```

Use a unique test email if the account already exists. Expected response `201`. Registration cannot grant the `admin` role.

Then log in using `POST /api/v1/auth/login` with the same email/password. In Swagger, click **Authorize** and enter `Bearer YOUR_ACCESS_TOKEN` locally. Do not share the token or real credentials. `GET /api/v1/auth/me` should return the account profile.

## 6. Run repeatable regression checks

From the project root:

```powershell
.\test.ps1
```

This runs the backend tests inside the API container, creates a production build of the frontend, and checks liveness/database readiness. Equivalent direct commands:

```powershell
docker compose exec -T api pytest -q /app/tests
docker compose exec -T frontend npm run build
```

The classification API tests mock the classifier to avoid downloading the model for every test run. These tests verify request validation, API integration, persistence and controlled classifier errors; they do **not** prove real image prediction accuracy.

## 7. End-to-end API smoke test

```powershell
.\smoke-test.ps1
```

The script creates a uniquely named test user, adds and reads a waste record, creates a three-day forecast from synthetic `north/cardboard` history, creates a collection point, schedules a collection, attempts a route, adds a sample recycler, requests recovery and matching, and reads dashboard metrics. It **adds test rows** and does not delete data. Routing can return `metrics_unavailable` if OSRM is down; that is a controlled pass as long as the stop order exists and unknown road metrics remain null.

## 8. Feature-by-feature verification guide

Run tests in this order because downstream features depend on upstream data. Keep Swagger authorization active for protected endpoints.

### A. Authentication / role security

- Register with `POST /api/v1/auth/register`, expecting `201`.
- Register the same email again, expecting `409`.
- Log in with `POST /api/v1/auth/login`, expecting `200` with `access_token`.
- Call `GET /api/v1/auth/me`, expecting `200` for a valid token and `401` without it.
- As an `operator`, `GET /api/v1/audit-logs` should return `403` because that endpoint is restricted to `admin`/`analyst`.

### B. Waste-record create/read

`POST /api/v1/waste-records` request body:

```json
{
  "scope": "north",
  "category": "cardboard",
  "quantity_kg": 12.5,
  "observed_at": "2026-10-21T12:00:00Z"
}
```

Expect `201`, then use `GET /api/v1/waste-records?scope=north&category=cardboard&limit=20`. Verify the new row and quantity are present. A zero/negative quantity or invalid category should return `422`.

### C. Collection points / stakeholders

Use `GET /api/v1/collection-points` and `GET /api/v1/stakeholders`. In an empty database after seed, expect eight named points and twelve sample stakeholders. Add one using the UI forms or `POST /api/v1/collection-points` and `POST /api/v1/stakeholders` in Swagger. Invalid coordinates/capacity should return `422`.

### D. Forecasting

`POST /api/v1/forecasts`:

```json
{
  "scope": "north",
  "horizon_days": 7,
  "category": "cardboard"
}
```

Expect `201` and seven rows. Check target dates, non-negative quantities, scope/category, model version and metadata. For a scope with no historical observations, expect controlled `422`. Forecasting is a historical-mean/recent-trend baseline, not a validated advanced model.

### E. Scheduling

Use the returned forecast IDs with `POST /api/v1/schedules`:

```json
{
  "scope": "north",
  "forecast_ids": [1],
  "scheduled_date": "2026-10-22T08:00:00Z"
}
```

Replace `1` with an actual forecast ID for the requested scope. Expect `201`, positive planned quantities, valid collection point references and a rationale. If the forecast exceeds every point's capacity, the service splits it into jobs no larger than capacity. Verify with `GET /api/v1/schedules`.

### F. Routing

Use actual schedule IDs in `POST /api/v1/routes`:

```json
{
  "schedule_ids": [1, 2],
  "start_latitude": 12.9716,
  "start_longitude": 77.5946
}
```

Replace IDs with real schedule IDs. Expect route ID and non-empty stop order. If OSRM is reachable, road distance/duration are present; otherwise status is `metrics_unavailable` and those values are null. The fallback is a heuristic, not a global optimum.

### G. Recovery / circular matching

Pick a real record ID and call `POST /api/v1/recovery/{waste_record_id}`. Then pass the returned recovery ID to `POST /api/v1/matching/{recovery_id}`. Expect a pathway, rationale and zero or more compatible stakeholder matches. Matching is only a suggestion; it does not guarantee capacity is currently available or that a transaction will occur. `GET /api/v1/recovery` lists saved recommendations.

### H. Dashboard

Use `GET /api/v1/dashboard`. Check that waste-record count and total observed kilograms match persisted data; forecast, collection, route, recovery and matching metrics should change as you use those functions.

### I. Image classification

The image endpoint accepts **multipart/form-data**, not a JSON body. In Swagger expand `POST /api/v1/classification`, upload a real JPEG/PNG/WebP showing one waste item, then execute. The API saves a record after getting a supported category from the six-class TrashNet image-classification model. It returns category scores, the model version, and segregation guidance.

The first setup attempts to download the TrashNet classifier weights. If it failed, inspect the message then retry with:

```powershell
docker compose exec -T api python -m scripts.warm_classifier
```

If download fails, the endpoint returns `503` rather than stopping the whole API. Confirm `ecoloop_model_cache` is available and network access to Hugging Face works.

**Accuracy warning:** The supervised model is fine-tuned for the six TrashNet classes but has not been validated on an ECO-LOOP-labelled dataset. It can still misclassify images outside its training distribution. Scores are not calibrated probabilities. To claim accuracy, build a labelled image set for all six supported classes and calculate accuracy, class precision/recall, and a confusion matrix. Do not hard-code one sample to pass.

For an actual labelled evaluation, arrange held-out examples in one folder per label (`cardboard`, `glass`, `metal`, `paper`, `plastic`, `trash`). On the host, install both backend dependency groups in your Python environment, then run from `backend/`:

```powershell
python -m scripts.evaluate_classifier ..\waste-evaluation-images --output ..\classifier-evaluation
```

This writes `predictions.csv`, `failures.csv`, and `classification_report.txt`. Use manually verified labels, not predictions, as ground truth.

## 9. Browser test for every button

At `http://localhost:5174`:

1. Register/login as an `operator`.
2. Click every sidebar button. It should scroll to the relevant section.
3. Save a waste observation and verify it appears in the recent-observation table.
4. Generate a forecast, create a schedule, and optimize route in that order.
5. Upload a real image and inspect the category, score note and guidance.
6. Add a collection point and recovery stakeholder.
7. Press “Recommend recovery” for an observation; confirm a recovery and potential matching message.
8. Use **F12 → Network** to see the request, status and JSON response. Use **Console** for frontend errors.
9. Refresh the page; after logging in again, data should remain because it is stored in PostgreSQL.

A button is not verified just because it reacts visually. Verify the underlying HTTP request and persisted output as well.

## 10. Troubleshooting

### The site cannot connect to the API

```powershell
docker compose ps -a
docker compose logs --tail=150 api
```

Fix the first traceback. Avoid deleting database volumes for application-code errors.

### API exits with a missing module

Make sure you extracted the **complete ZIP**, not just a hotfix overlay. Then run:

```powershell
docker compose build --no-cache api
docker compose up -d api
```

### `401 Bearer token required`

Log in, open Swagger Authorize, and enter `Bearer <actual token>`. Do not type a placeholder literally.

### `409 Email already registered`

Log in using the existing account, or choose a new email for testing.

### `422 Unprocessable Entity`

Read response details. Usually the body field/type, date, category, quantity or ID is invalid.

### `503` from image classification

API is still available; the classifier dependency or model download failed. Re-run the warmup command above and read its traceback. Do not hard-code a category or claim accuracy without evaluation.

### No OSRM metrics

Check network access to OSRM. Keep returned distance/time null if the external service is unavailable; do not fabricate road metrics.

## 11. Safe shutdown

```powershell
docker compose stop
```

This stops services without deleting the database, model cache, or package cache. **Do not use `docker compose down -v` as routine troubleshooting; `-v` deletes persistent volumes.**
