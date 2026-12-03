# Architecture and domain decisions

## Application layers

- `backend/app/api/routes.py`: HTTP contracts, authentication/authorization, input validation, and transaction boundaries.
- `backend/app/services/`: forecast baseline, scheduling allocation, OSRM adapter, recovery rules, circular matching, and image classification.
- `backend/app/models.py`: SQLAlchemy persistence entities.
- `backend/app/schemas.py`: Pydantic request validation and response contracts.
- `backend/app/core/`: configuration and security primitives.
- `frontend/src/App.jsx`: React UI for auth, waste records, classification, forecasting, scheduling, routing, recovery, collection points, and stakeholders.
- `backend/scripts/seed_demo.py`: repeat-safe synthetic data loader.

## Engineering choices and limits

- PostgreSQL is the local operational database; isolated API tests override it with in-memory SQLite.
- React + Vite is used for the frontend, following the implementation strategy's selected stack.
- Passwords are hashed with bcrypt. API access uses expiring HS256 JWT bearer tokens. Self-registration cannot select the `admin` role.
- Forecasting uses a documented historical daily-mean baseline with a bounded recent trend. It is reproducible, not a validated production forecasting model.
- Classification uses [`prithivMLmods/Trash-Net`](https://huggingface.co/prithivMLmods/Trash-Net), a community-published supervised classifier for the six TrashNet classes (model card lists Apache-2.0). Its published benchmark is not an ECO-LOOP evaluation. The model has not been validated on this project's own images and may still misclassify uploads. Softmax scores are not calibrated probabilities. The model is lazy-loaded so model/network failures do not prevent unrelated API features from starting.
- The image model is stored in the Compose volume `ecoloop_model_cache`; repeated restarts should reuse its downloaded weights. First-time model warmup requires internet access and substantial download disk space.
- Scheduling splits forecast quantities into jobs whose planned amount does not exceed collection-point capacity. It is a recommendation; collection is not marked complete.
- Routing evaluates deterministic candidate orders using OSRM road metrics when accessible. If external routing fails, a fallback stop order is saved and road distance/time remain null.
- Recovery pathways are explainable rules. Matching checks accepted category and declared capacity; it represents potential compatibility, not a transaction or verified partner commitment.
- Audit events are written in the same database transaction as the operation. `/api/v1/audit-logs` is restricted to `admin` and `analyst` roles.
- `Base.metadata.create_all` keeps first-run local setup simple. Alembic migration scaffolding is included for future schema evolution. No cloud deployment is part of the supplied local setup.

## API map

- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`
- `POST/GET /api/v1/collection-points`
- `POST/GET /api/v1/waste-records`, `POST /api/v1/classification`
- `POST/GET /api/v1/forecasts`
- `POST/GET /api/v1/schedules`
- `POST/GET /api/v1/routes`
- `POST /api/v1/recovery/{waste_record_id}`, `GET /api/v1/recovery`
- `POST/GET /api/v1/stakeholders`
- `POST /api/v1/matching/{recovery_id}`
- `GET /api/v1/dashboard`, restricted `GET /api/v1/audit-logs`
- `GET /health` (liveness), `GET /ready` (database readiness)

## Data and testing

`seed_demo.py` adds 3,780 synthetic waste observations across 90 days, six scopes, and seven waste-record categories (six are image-model classes; organic is a manual/forecast category); eight named collection points and twelve named sample stakeholders. It never truncates tables. Names and quantities are illustrative and must not be presented as real city measurements or actual partners.

Automated classification API tests monkeypatch the model output so the suite does not download model weights. These tests verify the upload/API contract and error handling; they do not verify real-world image accuracy. A separate labelled image evaluation is required for that claim; `backend/scripts/evaluate_classifier.py` produces a classification report and confusion matrix for a held-out class-folder dataset.
