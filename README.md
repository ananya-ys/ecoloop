# ECO-LOOP — complete local codebase

ECO-LOOP is a software-only waste-management and circular-resource decision-support application. This repository includes a FastAPI API, PostgreSQL, React/Vite frontend, synthetic demo data, automated tests, setup scripts, and the original project requirement documents.

**Local development only.** This package does not deploy to a public server and does not include IoT hardware or physical vehicle control.

## Easy setup — Windows + Docker Desktop

1. Extract the ZIP into a new folder such as `D:\ECO_LOOP_Complete`.
2. Start Docker Desktop and wait until it says the engine is running.
3. Open PowerShell in the extracted folder (where `docker-compose.yml` is located).
4. Run:

   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\setup.ps1
   ```

   Or double-click `setup.bat`.

The script creates `.env` with a fresh local signing secret, starts PostgreSQL + API + frontend, checks readiness, seeds synthetic demo data and attempts to cache the image model. It will not delete database volumes or reuse the previous project's volumes.

### Open the app

- Frontend: <http://localhost:5174>
- API docs: <http://localhost:8001/docs>
- Health: <http://localhost:8001/health>
- Database readiness: <http://localhost:8001/ready>
- PostgreSQL host port (optional external tools): `5435`

These ports deliberately differ from the original common local setup (`5173`, `8000`, `5434`). They can be changed in `.env`; if changing `API_HOST_PORT`, update `VITE_API_URL` in `docker-compose.yml` too.

## Test and verify

Run backend tests + frontend production build + API health checks:

```powershell
.\test.ps1
```

Run a workflow smoke test against the local API:

```powershell
.\smoke-test.ps1
```

The smoke test creates uniquely named records and does not delete existing data. The automated tests mock out model inference so a model download is not required to run the backend test suite.

Useful diagnostics:

```powershell
docker compose ps -a
docker compose logs --tail=120 api
docker compose logs --tail=80 frontend
docker compose logs --tail=80 db
```

If the API exits, inspect the first traceback in its logs. Do not delete database volumes to solve a Python dependency or startup issue.

## Synthetic data

Setup adds (when not already present) 3,780 synthetic historical waste observations covering 90 days, six scopes, and seven waste-record categories, plus eight illustrative collection points and twelve example recovery/resource stakeholders. Re-running seeding is designed to be additive and idempotent for its synthetic dataset. This is **synthetic data**, not real municipal measurements or verified commercial partners.

To seed manually:

```powershell
docker compose exec -T api python -m scripts.seed_demo
```

To check counts:

```powershell
docker compose exec -T api python -c "from app.db import SessionLocal; from app.models import WasteRecord, CollectionPoint, Stakeholder; d=SessionLocal(); print('waste_records=',d.query(WasteRecord).count()); print('synthetic_seed=',d.query(WasteRecord).filter(WasteRecord.source=='synthetic_seed').count()); print('collection_points=',d.query(CollectionPoint).count()); print('stakeholders=',d.query(Stakeholder).count()); d.close()"
```

## Create the first account

Register via the UI or Swagger `POST /api/v1/auth/register`. Use role `operator` for local workflow testing. Registration does not grant administrator privileges. There is no hard-coded demo password.

## AI/model limitation — read before demo day

The Docker image installs the core dependencies from `backend/requirements.txt` plus model dependencies from `backend/requirements-ml.txt`. The default checkpoint is [prithivMLmods/Trash-Net](https://huggingface.co/prithivMLmods/Trash-Net), whose model card lists an Apache-2.0 license and six TrashNet labels. For local Python development with image classification, install both files. The classifier uses `prithivMLmods/Trash-Net`, a pretrained supervised image classifier published for the six TrashNet categories (cardboard, glass, metal, paper, plastic, trash). Softmax scores are **not calibrated probabilities**, and this model has **not been validated on an ECO-LOOP-labelled dataset**. The model card reports benchmark results on TrashNet, but ECO-LOOP has not independently reproduced those results; domain shift means accuracy on your own upload images can differ. Its prediction must not be represented as guaranteed accuracy or ground truth. The first classifier request needs internet connectivity to download model files if they are not cached. The configured model can be changed with `WASTE_CLASSIFIER_MODEL` in `.env` when selecting a compatible six-class checkpoint. The rest of the API is designed to remain alive if model loading fails; classification then returns a controlled service error, not a fake prediction.

The first model download needs internet access and can be large. If you are working without Docker and want every API feature, install both dependency groups from `backend/`:

```powershell
python -m pip install -r requirements.txt -r requirements-ml.txt
```

To warm/cache the model manually:

```powershell
docker compose exec -T api python -m scripts.warm_classifier
```

### Evaluate classification against labelled images

The model repository is [prithivMLmods/Trash-Net](https://huggingface.co/prithivMLmods/Trash-Net). For a meaningful local evaluation, prepare a held-out, manually labelled folder (do not use the model's own predictions as labels):

```text
waste-evaluation-images/
  cardboard/  # labelled JPG/PNG/WebP images
  glass/
  metal/
  paper/
  plastic/
  trash/
```

On the host, install both backend dependency files in your backend Python environment, then run from `backend/`:

```powershell
python -m scripts.evaluate_classifier ..\waste-evaluation-images --output ..\classifier-evaluation
```

The script reports accuracy, per-class precision/recall/F1, a confusion matrix, per-image predictions, and inference failures. Use a held-out split and check for near-duplicate images or leakage before presenting the score as an evaluation result.

Routing uses OSRM if available; when unavailable, the API should retain the planned stop order and report road metrics as unavailable rather than inventing distance/time. Forecasting is a baseline and should be measured against held-out historical data before operational use.

## Developer layout

- `backend/app/api/routes.py` — HTTP routes and orchestration
- `backend/app/models.py` / `schemas.py` — database models and request validation
- `backend/app/services/` — forecasting, classification, scheduling, routing, recovery, matching
- `backend/tests/` — automated API and domain tests
- `frontend/src/App.jsx` — local dashboard UI and feature workflows
- `docs/` — architecture and provided PRD materials
- `PHASE_ACCEPTANCE.md` — phase acceptance checklist

## Scope guardrails

No IoT/hardware, physical vehicle control, payment settlement, guaranteed marketplace transaction or legal certification of recyclability. Classifier/forecast outputs are decision-support estimates, not ground truth.
