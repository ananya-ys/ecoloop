# ECO-LOOP — Implementation & Engineering Strategy PRD

**Project:** ECO-LOOP — Smart Waste Management and Circular Enablement Platform  
**Document:** Implementation PRD / Engineering Build Specification  
**Version:** 1.0  
**Status:** Build Baseline  
**Project Type:** Software / AI  
**Primary Source:** ECO-LOOP Review-1 project deck  
**Backend:** Python + FastAPI  
**ML/Data:** Python, Pandas, NumPy, Scikit-learn / XGBoost as specified by the project deck  
**Database:** PostgreSQL / MongoDB as specified by the deck; implementation should choose one primary operational store unless a justified second store is required  
**Frontend:** React + Tailwind CSS as specified by the technology section  
**Routing:** OpenStreetMap + OSRM  
**Auth:** JWT + bcrypt as specified by the deck  
**Deployment:** Docker  
**CI/CD:** GitHub Actions

> **Critical scope boundary:** ECO-LOOP is a software-only project. No smart-bin sensors, Arduino/Raspberry Pi, IoT devices, physical vehicle control, or hardware simulation are part of the core implementation.

---

# 0. How to Use This Document

This document is the **build contract** for implementation.

Use it in this order:

```text
Read requirement
    ↓
Implement domain logic
    ↓
Write unit tests
    ↓
Connect repository/database
    ↓
Expose FastAPI endpoint
    ↓
Add integration tests
    ↓
Connect frontend
    ↓
Run end-to-end test
    ↓
Measure behavior
    ↓
Debug failures
    ↓
Document result
```

Do not begin by building the dashboard.

The correct dependency order is:

```text
Foundation
  ↓
Data contracts
  ↓
Core domain logic
  ↓
ML models
  ↓
Scheduling
  ↓
Routing
  ↓
Recovery
  ↓
Circular matching
  ↓
API
  ↓
Frontend
  ↓
Evaluation
  ↓
Deployment hardening
```

---

# 1. Source Baseline and Non-Negotiable Requirements

The Review-1 deck defines ECO-LOOP as **Software** and identifies these core objectives:

- Waste classification and segregation recommendations.
- Waste-generation prediction.
- Smart scheduling and route optimization.
- Waste-management dashboard.
- Reduction of collection cost and landfill dependency.

The deck identifies major challenges as:

- Lack of accurate waste-generation data.
- Improper source segregation.
- Inefficient collection scheduling.
- Unoptimized transportation routes.
- Limited visibility into recoverable materials.

The proposed integrated workflow in the deck is:

```text
classification
→ prediction
→ collection
→ routing
→ recovery
→ circular matching
```

The deck also identifies the following data sources:

- World Bank — What a Waste 3.0.
- TrashNet.
- Waste Management & Recycling in Indian Cities.
- OpenStreetMap.
- OSRM.
- Integrated Waste Dataset.

## 1.1 Source Inconsistencies That Must Be Resolved During Build

### Frontend inconsistency

The deck's technology section identifies:

```text
React + Tailwind CSS
```

but the requirements section also lists:

```text
Flutter SDK + Dart
```

This implementation specification assumes **React + Tailwind CSS** because it is the stack named in the technology section and dashboard requirement. If the team chooses Flutter instead, record the change in an ADR and update all documentation.

### TrashNet labeling inconsistency

The technology table associates TrashNet with "Waste generation data", while the dataset section correctly describes TrashNet as image data for AI-based waste classification.

Implementation must treat TrashNet as a **classification dataset**.

### Model ambiguity

The deck states Scikit-learn / XGBoost for classification and segregation but does not specify a final image-classification architecture.

Therefore this PRD defines a **model interface and evaluation contract**, not an invented final model.

---

# 2. Product Objective

ECO-LOOP is a decision-support platform that converts waste data into operational actions.

The system must answer:

```text
What waste is this?
        ↓
How should it be segregated?
        ↓
How much waste is expected?
        ↓
When should collection happen?
        ↓
What route should be used?
        ↓
What material may be recovered?
        ↓
Who can potentially use/recycle it?
        ↓
What happened operationally?
```

The platform is not merely a CRUD application.

The research and engineering value is in the **decision pipeline** connecting these stages.

---

# 3. Engineering Principles

## 3.1 Domain-first

Business rules must be implementable without FastAPI, React, PostgreSQL, OSRM, or external services.

Bad:

```text
FastAPI endpoint contains scheduling algorithm.
```

Preferred:

```text
FastAPI route
    ↓
application service
    ↓
domain scheduling function
```

## 3.2 Deterministic core logic

Where possible:

```text
same valid input + same configuration
        ↓
same result
```

Randomized ML processes must explicitly control random seeds during experiments.

## 3.3 Explicit inputs and outputs

Every engine should have:

- input schema;
- output schema;
- validation rules;
- error conditions;
- invariants;
- test cases.

## 3.4 Fail closed

If required information is missing, the engine must not silently invent it.

Example:

```text
Missing coordinates
    → route optimization unavailable
    → return structured validation error
```

Not:

```text
Missing coordinates
    → guess a location
```

## 3.5 Separate recommendation from observed fact

The system must distinguish:

```text
predicted_quantity
recommended_route
potential_recovery
candidate_match
```

from:

```text
actual_collected_quantity
actual_route
confirmed_recovery
confirmed_transaction
```

The software should not claim a recommendation actually happened unless an observed event exists.

---

# 4. Target System Architecture

```text
                           ┌───────────────────────┐
                           │       React UI        │
                           │    Tailwind CSS       │
                           └───────────┬───────────┘
                                       │ HTTPS
                                       ▼
                           ┌───────────────────────┐
                           │      FastAPI API      │
                           │ Auth / RBAC / Routing │
                           └───────────┬───────────┘
                                       │
                   ┌───────────────────┼────────────────────┐
                   │                   │                    │
                   ▼                   ▼                    ▼
          ┌────────────────┐  ┌────────────────┐  ┌────────────────┐
          │ Classification │  │ Forecasting    │  │ Scheduling     │
          │ Service        │  │ Service        │  │ Service        │
          └───────┬────────┘  └───────┬────────┘  └───────┬────────┘
                  │                   │                   │
                  └───────────────────┼───────────────────┘
                                      ▼
                         ┌────────────────────────┐
                         │ Decision Orchestration │
                         └────────────┬───────────┘
                                      │
                 ┌────────────────────┼─────────────────────┐
                 ▼                    ▼                     ▼
        ┌────────────────┐   ┌────────────────┐   ┌────────────────┐
        │ Route Engine   │   │ Recovery       │   │ Circular       │
        │ OSM + OSRM     │   │ Engine         │   │ Matching       │
        └───────┬────────┘   └──────┬─────────┘   └──────┬─────────┘
                │                   │                    │
                └───────────────────┼────────────────────┘
                                    ▼
                         ┌────────────────────────┐
                         │ Operational Database   │
                         │ PostgreSQL              │
                         └────────────────────────┘
```

## 4.1 Recommended Implementation Boundary

Use these logical layers:

```text
API Layer
Application Layer
Domain Layer
Infrastructure Layer
ML Layer
```

### API Layer

Responsible for:

- HTTP.
- Authentication.
- Request/response mapping.
- Status codes.

### Application Layer

Responsible for:

- Orchestrating workflows.
- Calling domain functions.
- Transactions.
- Repository coordination.

### Domain Layer

Responsible for:

- Business rules.
- Validation.
- Scoring.
- Scheduling.
- Recovery decisions.
- Matching logic.

### Infrastructure Layer

Responsible for:

- PostgreSQL.
- External OSRM calls.
- File/object storage if added.
- Model loading adapters.

### ML Layer

Responsible for:

- Dataset processing.
- Training.
- Evaluation.
- Artifact/version management.
- Inference.

---

# 5. Recommended Repository Structure

```text
ecoloop/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── v1/
│   │   │       ├── auth.py
│   │   │       ├── waste.py
│   │   │       ├── classification.py
│   │   │       ├── forecasts.py
│   │   │       ├── schedules.py
│   │   │       ├── routes.py
│   │   │       ├── recovery.py
│   │   │       ├── matching.py
│   │   │       └── analytics.py
│   │   │
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   ├── errors.py
│   │   │   └── logging.py
│   │   │
│   │   ├── domain/
│   │   │   ├── classification/
│   │   │   ├── forecasting/
│   │   │   ├── scheduling/
│   │   │   ├── routing/
│   │   │   ├── recovery/
│   │   │   └── matching/
│   │   │
│   │   ├── application/
│   │   │   ├── classification_service.py
│   │   │   ├── forecast_service.py
│   │   │   ├── scheduling_service.py
│   │   │   ├── routing_service.py
│   │   │   ├── recovery_service.py
│   │   │   └── matching_service.py
│   │   │
│   │   ├── infrastructure/
│   │   │   ├── db/
│   │   │   ├── repositories/
│   │   │   ├── routing/
│   │   │   └── model_store/
│   │   │
│   │   ├── schemas/
│   │   └── main.py
│   │
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── e2e/
│   │
│   ├── alembic/
│   ├── Dockerfile
│   └── pyproject.toml
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── types/
│   │   └── utils/
│   ├── tests/
│   ├── Dockerfile
│   └── package.json
│
├── ml/
│   ├── classification/
│   ├── forecasting/
│   ├── common/
│   ├── evaluation/
│   └── notebooks/
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── README.md
│
├── docs/
│   └── ...
│
├── docker-compose.yml
├── .env.example
├── Makefile
└── README.md
```

---

# 6. Build Strategy — What to Implement First

Do not implement all modules simultaneously.

## Phase 1 — Repository and Runtime Foundation

Build:

```text
Git repository
Python environment
FastAPI app
React app
PostgreSQL
Docker
environment configuration
logging
CI
```

### Exit criteria

```text
backend starts
frontend starts
database starts
health endpoint works
database connection works
CI runs
```

### First endpoint

```http
GET /api/v1/health
```

Response:

```json
{
  "status": "ok"
}
```

Test:

```text
backend health
database health
application startup
```

---

# 7. Phase 2 — Database and Domain Model

Implement database migrations before feature endpoints.

## 7.1 Core Tables

Start with:

```text
users
waste_records
collection_points
forecasts
collection_schedules
routes
recovery_recommendations
stakeholders
circular_matches
model_versions
audit_logs
```

Do not create tables merely because they sound useful. Every table needs a domain use case.

## 7.2 Database Rules

### Waste quantity

Must satisfy:

```text
quantity >= 0
```

### Coordinates

Must satisfy:

```text
-90 <= latitude <= 90
-180 <= longitude <= 180
```

### Prediction timestamp

Must exist for every stored forecast.

### Model version

Every persisted ML prediction must identify the model version.

---

# 8. Phase 3 — Authentication and RBAC

## 8.1 Business Functions

Implement:

```python
register_user()
authenticate_user()
create_access_token()
decode_access_token()
require_authenticated_user()
require_role()
```

## 8.2 Authentication Logic

```text
register
  ↓
validate email
  ↓
validate password
  ↓
hash password
  ↓
store user
```

Login:

```text
email
  ↓
lookup user
  ↓
verify password hash
  ↓
create JWT
  ↓
return token
```

## 8.3 Security Tests

Test:

```text
valid registration
duplicate email
weak input
wrong password
unknown user
expired token
malformed token
missing token
wrong role
inactive user
```

---

# 9. Phase 4 — Waste Data Ingestion

The system needs a canonical waste record.

## 9.1 Canonical Record

```python
WasteRecordInput:
    location_id
    category
    quantity
    unit
    recorded_at
    source
```

## 9.2 Validation Rules

```text
category must be supported
quantity must be >= 0
unit must be supported
timestamp must be valid
location must exist
```

## 9.3 Functions

```python
validate_waste_record()
normalize_waste_category()
normalize_quantity()
create_waste_record()
list_waste_records()
get_waste_record()
```

## 9.4 Tests

### Normal

```text
plastic, 10 kg, valid timestamp
```

### Edge

```text
quantity = 0
very large quantity
future timestamp
missing category
unknown location
negative quantity
invalid unit
```

---

# 10. Phase 5 — Waste Classification Engine

## 10.1 Responsibility

Convert an image into:

```text
predicted category
confidence (if model supplies it)
model version
segregation recommendation
```

## 10.2 Interface

```python
class WasteClassifier:
    def predict(image) -> ClassificationResult:
        ...
```

## 10.3 Output Contract

```python
ClassificationResult:
    category
    confidence
    model_version
    recommendation
```

## 10.4 Pipeline

```text
Upload
 ↓
File validation
 ↓
Image decode
 ↓
Preprocessing
 ↓
Model inference
 ↓
Prediction validation
 ↓
Segregation rule lookup
 ↓
Persist result
 ↓
Return response
```

## 10.5 Business Rule: Segregation

Classification and segregation should not be hardcoded into the model.

Separate:

```text
MODEL
```

from:

```text
POLICY / RULES
```

Example:

```python
SEGREGATION_RULES = {
    "plastic": "Place in recyclable dry-waste stream.",
    "glass": "Place in recyclable dry-waste stream.",
    "paper": "Keep clean and dry; place in paper/recyclable stream.",
    "cardboard": "Flatten and place in dry recyclable stream.",
    "metal": "Place in recyclable metal stream.",
    "trash": "Place in residual-waste stream."
}
```

The final category/rules must match the actual dataset and project policy.

## 10.6 Classification Tests

### Unit

```text
valid prediction
unknown class
confidence outside valid range
missing model version
invalid image
corrupt image
unsupported format
oversized input
```

### Model

```text
accuracy
precision
recall
F1
confusion matrix
per-class errors
```

### Integration

```text
upload → inference → database → response
```

---

# 11. Phase 6 — Waste-Generation Forecasting

## 11.1 Responsibility

Generate future waste quantity from historical observations.

## 11.2 Input

```text
historical waste records
target location
forecast horizon
model version
```

## 11.3 Pipeline

```text
Raw history
 ↓
Validate
 ↓
Sort by time
 ↓
Aggregate to time grain
 ↓
Create temporal features
 ↓
Train/validate
 ↓
Generate forecast
 ↓
Store forecast
```

## 11.4 Critical Anti-Leakage Rule

For a prediction at time `T`, features must not use information that would only become available after `T`.

Bad:

```text
feature = next week's actual waste
```

Good:

```text
feature = information available before forecast time
```

## 11.5 Forecast Functions

```python
clean_forecast_data()
aggregate_waste_history()
build_forecast_features()
split_temporally()
train_forecast_model()
predict_future_waste()
evaluate_forecast()
store_forecast()
```

## 11.6 Baselines

At least one naive baseline should be implemented:

```text
last observed value
```

or:

```text
historical mean
```

Then compare the ML model to the baseline.

## 11.7 Metrics

```text
MAE
RMSE
MAPE where valid
R² where useful
```

## 11.8 Forecast Tests

### Data tests

```text
unsorted timestamps
missing quantity
negative quantity
missing location
duplicate rows
```

### Time tests

```text
single observation
short series
missing time periods
irregular intervals
future-dated observations
```

### Leakage tests

```text
train contains no test period
future target is not included as a feature
scaler/preprocessor is fitted only on training data
```

---

# 12. Phase 7 — Collection Scheduling Engine

This is the first major **business-logic engine**.

## 12.1 Responsibility

Convert expected waste demand into collection tasks.

## 12.2 Inputs

```text
forecast
collection points
collection constraints
current schedule
```

## 12.3 Outputs

```text
collection task
scheduled time
expected quantity
priority
status
```

## 12.4 Scheduling Rules

A schedule candidate is valid only when:

```text
collection point exists
forecast exists
quantity >= 0
scheduled time is valid
required constraints are satisfied
```

## 12.5 Priority Logic

Use an explicit function:

```python
calculate_collection_priority(
    expected_quantity,
    threshold,
    days_since_last_collection,
    other_constraints
)
```

Do not hide business logic inside SQL or UI code.

## 12.6 Suggested Priority Model

A simple deterministic strategy:

```text
quantity pressure
+
time pressure
+
operational urgency
```

Normalize each component before combining.

Example:

```text
priority_score =
    0.50 * quantity_pressure
  + 0.30 * time_pressure
  + 0.20 * urgency
```

The actual weights are **design parameters**, not facts from the deck. They must be documented and evaluated.

## 12.7 Scheduling Functions

```python
calculate_collection_priority()
validate_collection_constraints()
generate_collection_candidates()
select_collection_window()
generate_schedule()
validate_schedule()
persist_schedule()
```

## 12.8 Scheduling Invariants

```text
no invalid location
no negative quantity
no duplicate task for the same collection requirement
no impossible timestamp
all required collection points represented
```

## 12.9 Tests

```text
zero forecast
high forecast
equal priorities
missing forecast
duplicate points
invalid timestamp
conflicting schedule
```

---

# 13. Phase 8 — Route Optimization Engine

The project deck explicitly specifies OpenStreetMap and OSRM for route optimization.

## 13.1 Important Principle

OSRM provides routing information.

It is not, by itself, proof that your application performed a novel optimization algorithm.

Therefore distinguish:

```text
routing service
```

from:

```text
optimization algorithm
```

## 13.2 Inputs

```text
collection points
coordinates
route constraints
OSRM response
```

## 13.3 Pipeline

```text
Schedule
 ↓
Extract collection points
 ↓
Validate coordinates
 ↓
Request route data
 ↓
Build distance/time matrix if available
 ↓
Generate candidate sequence(s)
 ↓
Calculate route cost
 ↓
Compare against baseline
 ↓
Return optimized candidate
```

## 13.4 Baseline

At minimum:

```text
input/original ordering
```

Optimized route:

```text
algorithm-generated ordering
```

Compare:

```text
baseline distance vs optimized distance
baseline time vs optimized time
```

## 13.5 Route Cost

A simple objective can be:

```python
route_cost = total_distance_km
```

A richer objective can be:

```text
route_cost =
    w_distance * distance
  + w_time * duration
  + w_penalty * constraint_violations
```

Do not claim "cost reduction" unless a monetary cost model exists.

## 13.6 Functions

```python
validate_coordinates()
fetch_route_matrix()
fetch_route()
calculate_route_distance()
calculate_route_duration()
generate_baseline_route()
generate_candidate_routes()
score_route()
select_best_route()
persist_route()
```

## 13.7 Route Failure Handling

Handle:

```text
OSRM timeout
OSRM 4xx/5xx
invalid coordinates
unreachable points
empty route
malformed response
rate/service limitations
```

Never silently return a fake route.

## 13.8 Route Tests

### Unit

```text
distance calculation
duration aggregation
route scoring
baseline creation
candidate selection
```

### Integration

```text
schedule → OSRM → route result
```

### Regression

Store known route fixtures and ensure algorithm changes do not create unexpected regressions.

---

# 14. Phase 9 — Resource Recovery Engine

## 14.1 Responsibility

Identify potential recovery/recycling pathways for detected waste/materials.

This is a **recommendation engine**, not proof of actual recycling.

## 14.2 Inputs

```text
waste category
material
quantity
contamination/status information if available
```

## 14.3 Output

```text
recovery option
feasibility
rationale
required conditions
```

## 14.4 Rules

Example structure:

```python
RecoveryRule(
    material="plastic",
    pathway="recycling",
    min_quantity=...,
    accepted=True,
    conditions=[...]
)
```

The final rules must be based on the project data/reference source used by the implementation.

## 14.5 Functions

```python
identify_recoverable_material()
get_recovery_rules()
evaluate_recovery()
generate_recovery_recommendations()
rank_recovery_options()
```

## 14.6 Recovery Tests

```text
supported material
unsupported material
zero quantity
insufficient quantity
multiple recovery pathways
missing rule
conflicting rule
```

---

# 15. Phase 10 — Circular Matching Engine

## 15.1 Responsibility

Match potentially recoverable material to compatible stakeholders.

## 15.2 Stakeholder Inputs

```text
stakeholder type
accepted materials
capacity
location
availability/status
```

## 15.3 Matching Pipeline

```text
Recovered material
 ↓
Filter compatible materials
 ↓
Filter inactive stakeholders
 ↓
Check capacity
 ↓
Calculate fit
 ↓
Calculate location relevance
 ↓
Rank candidates
 ↓
Return explainable matches
```

## 15.4 Hard Constraints vs Soft Ranking

This distinction matters.

### Hard constraints

A candidate must satisfy:

```text
accepted_material == recovered_material
stakeholder.active == true
capacity >= required_quantity
```

### Soft ranking

Then rank with:

```text
material compatibility
capacity fit
distance/geographic relevance
availability
```

## 15.5 Match Score

Example design:

```text
match_score =
    w1 * material_fit
  + w2 * capacity_fit
  + w3 * geographic_fit
  + w4 * availability
```

All component scores must be normalized.

Weights are configurable design parameters.

## 15.6 Explainability

Every match should be explainable:

```json
{
  "stakeholder_id": 17,
  "score": 0.84,
  "reasons": [
    "Accepts required material",
    "Capacity is sufficient",
    "Within configured geographic preference"
  ]
}
```

## 15.7 Functions

```python
filter_material_compatible_stakeholders()
filter_capacity_compatible_stakeholders()
calculate_capacity_fit()
calculate_geographic_fit()
calculate_availability_score()
calculate_match_score()
rank_matches()
generate_match_reasons()
```

## 15.8 Matching Tests

```text
perfect match
material mismatch
capacity insufficient
inactive stakeholder
equal scores
empty candidate pool
missing location
zero quantity
```

---

# 16. Phase 11 — End-to-End Workflow Orchestration

This is the core integration layer.

## 16.1 Main Workflow

```text
Waste Input
   ↓
Classification
   ↓
Segregation Recommendation
   ↓
Historical/Current Waste Record
   ↓
Forecast
   ↓
Schedule
   ↓
Route Optimization
   ↓
Recovery Recommendation
   ↓
Circular Match
   ↓
Dashboard / Analytics
```

## 16.2 Important Caveat

Not every classification event should automatically trigger a new forecast.

Not every forecast should automatically create a route.

The orchestration layer needs **explicit workflow triggers**.

## 16.3 Recommended Trigger Model

```text
classification:
    user-triggered

forecast:
    scheduled/manual generation

scheduling:
    operator-triggered or scheduled generation

route optimization:
    schedule-triggered

recovery:
    material/recovery event-triggered

matching:
    recoverable material available
```

## 16.4 Orchestration Function

```python
generate_collection_plan(
    forecast_batch,
    collection_points,
    constraints
)
```

and:

```python
process_recovery_opportunity(
    recovered_material
)
```

Do not create one giant function containing all business logic.

---

# 17. API Contract

## 17.1 Authentication

```http
POST /api/v1/auth/register
POST /api/v1/auth/login
GET  /api/v1/auth/me
```

## 17.2 Waste

```http
POST /api/v1/waste
GET  /api/v1/waste
GET  /api/v1/waste/{id}
```

## 17.3 Classification

```http
POST /api/v1/classification/predict
GET  /api/v1/classification/{id}
```

## 17.4 Forecast

```http
POST /api/v1/forecasts/generate
GET  /api/v1/forecasts
GET  /api/v1/forecasts/{id}
```

## 17.5 Scheduling

```http
POST /api/v1/schedules/generate
GET  /api/v1/schedules
GET  /api/v1/schedules/{id}
PATCH /api/v1/schedules/{id}
```

## 17.6 Routing

```http
POST /api/v1/routes/optimize
GET  /api/v1/routes/{id}
```

## 17.7 Recovery

```http
POST /api/v1/recovery/recommend
GET  /api/v1/recovery/recommendations
```

## 17.8 Matching

```http
POST /api/v1/matches/generate
GET  /api/v1/matches
GET  /api/v1/matches/{id}
```

## 17.9 Analytics

```http
GET /api/v1/analytics/overview
GET /api/v1/analytics/forecast
GET /api/v1/analytics/collection
GET /api/v1/analytics/recovery
GET /api/v1/analytics/circularity
```

---

# 18. API Error Contract

Do not return arbitrary strings from different endpoints.

Use a consistent structure:

```json
{
  "error": {
    "code": "INVALID_COORDINATES",
    "message": "Latitude must be between -90 and 90.",
    "details": {}
  }
}
```

Suggested error codes:

```text
AUTH_REQUIRED
FORBIDDEN
INVALID_INPUT
RESOURCE_NOT_FOUND
DUPLICATE_RESOURCE
MODEL_UNAVAILABLE
MODEL_INFERENCE_FAILED
FORECAST_NOT_AVAILABLE
SCHEDULE_CONFLICT
ROUTING_SERVICE_UNAVAILABLE
ROUTE_NOT_FOUND
RECOVERY_RULE_NOT_FOUND
NO_MATCHES_AVAILABLE
INTERNAL_ERROR
```

---

# 19. Database Transactions

Use transactions for workflows that mutate multiple related records.

Example:

```text
generate schedule
 ↓
create schedule records
 ↓
create audit record
 ↓
commit
```

If any required operation fails:

```text
rollback
```

Do not leave half-created workflows.

---

# 20. Idempotency Rules

Repeated requests should not accidentally create duplicate business events.

Examples:

```text
same forecast batch + same location + same target period
```

should be handled deterministically according to an explicit policy.

Similarly:

```text
same recovery opportunity + same stakeholder
```

should not create endless duplicate matches.

---

# 21. Analytics Logic

Dashboard values must come from backend calculations, not frontend guesses.

## 21.1 Operational KPIs

Potential:

```text
total waste recorded
predicted waste
scheduled collection quantity
number of routes
total route distance
estimated route duration
```

## 21.2 Circularity KPIs

Potential:

```text
potentially recoverable quantity
number of recovery recommendations
number of circular matches
potential landfill-diversion quantity
```

Do not label a "potentially recoverable" quantity as "actually recycled".

## 21.3 Dashboard API Rule

Every chart must have a clear backend source.

Example:

```text
GET /analytics/forecast
      ↓
backend aggregation
      ↓
frontend chart
```

Not:

```text
frontend loads raw records
frontend independently computes KPI
```

---

# 22. Testing Architecture

Testing is part of implementation, not a final phase.

```text
Unit Tests
    ↓
Integration Tests
    ↓
Contract Tests
    ↓
End-to-End Tests
    ↓
ML Evaluation
    ↓
Performance Tests
    ↓
Regression Tests
```

---

# 23. Unit Test Matrix

## Authentication

```text
register valid user
register duplicate user
login valid credentials
login invalid password
token decode
token expiry
role validation
```

## Waste

```text
create valid record
negative quantity rejected
invalid category rejected
invalid unit rejected
invalid location rejected
```

## Classification

```text
valid image
invalid image
unsupported format
model failure
unknown class
confidence bounds
```

## Forecasting

```text
valid dataset
missing value
invalid quantity
temporal split
feature creation
baseline forecast
model forecast
metric calculation
```

## Scheduling

```text
valid schedule
zero demand
priority calculation
conflicting time
duplicate task
invalid location
```

## Routing

```text
valid coordinates
invalid coordinates
single stop
multiple stops
empty route
service failure
route scoring
```

## Recovery

```text
known material
unknown material
no recovery pathway
multiple pathways
quantity constraint
```

## Matching

```text
compatible stakeholder
wrong material
insufficient capacity
inactive stakeholder
distance scoring
tie handling
empty result
```

---

# 24. Integration Test Matrix

## Test I-01 — Classification Persistence

```text
upload image
→ model inference
→ save prediction
→ retrieve prediction
```

Expected:

```text
persisted record == returned result
```

## Test I-02 — Forecast Persistence

```text
historical records
→ generate forecast
→ persist forecast
→ query forecast
```

## Test I-03 — Schedule Uses Forecast

```text
forecast
→ schedule engine
→ persisted collection schedule
```

Expected:

```text
schedule.expected_quantity
```

must reference the correct forecast/input period.

## Test I-04 — Route Uses Schedule

```text
schedule
→ route engine
→ OSRM
→ persisted route
```

## Test I-05 — Recovery Uses Waste Category

```text
waste/category
→ recovery engine
→ recommendation
```

## Test I-06 — Matching Uses Recovery Result

```text
recovery output
→ matching engine
→ compatible stakeholder list
```

---

# 25. End-to-End Test

## E2E-001 — Complete Decision Workflow

```text
1. Authenticate
2. Create/ingest waste records
3. Generate classification
4. Generate forecast
5. Generate collection schedule
6. Optimize route
7. Generate recovery recommendation
8. Generate circular matches
9. Load dashboard analytics
```

Validation:

```text
classification result exists
forecast exists
schedule exists
route exists
recovery recommendation exists
matches exist or correct empty state
analytics reflect persisted data
```

---

# 26. Business Invariants

These are the rules that must always remain true.

## Invariant 1

```text
quantity >= 0
```

## Invariant 2

```text
forecast target time > relevant training cutoff
```

for future prediction.

## Invariant 3

```text
all route coordinates are valid
```

## Invariant 4

```text
inactive stakeholder cannot receive a new match
```

## Invariant 5

```text
stakeholder capacity must satisfy hard capacity constraint
```

where capacity is enforced.

## Invariant 6

```text
match must satisfy required material compatibility
```

## Invariant 7

```text
recommendation != confirmation
```

## Invariant 8

```text
failed external routing request
≠ successful route
```

## Invariant 9

```text
ML prediction must identify model version
```

## Invariant 10

```text
authorization is checked at the backend
```

not only in the frontend.

---

# 27. Debugging Strategy

Debug from the outside inward.

## Step 1 — Reproduce

Record:

```text
endpoint
request
user role
input data
timestamp
error
```

## Step 2 — Determine Failure Layer

```text
Frontend?
API?
Application service?
Domain logic?
Database?
ML?
External routing service?
```

## Step 3 — Test Domain Function Directly

If schedule generation fails:

```text
do not begin with the React page
```

Call:

```python
generate_schedule(...)
```

with a small deterministic fixture.

## Step 4 — Inspect Intermediate State

For each pipeline stage inspect:

```text
input
normalized input
intermediate result
output
```

## Step 5 — Verify Persistence

Check:

```text
was the correct record written?
was transaction committed?
was old data reused?
```

## Step 6 — Verify External Dependencies

For OSRM:

```text
request URL
coordinates
HTTP status
response body
timeout
```

## Step 7 — Add Regression Test

Every production/debugging bug should become a reproducible test.

---

# 28. Failure Taxonomy

## Input Failure

Examples:

```text
invalid file
negative quantity
bad coordinates
missing field
```

Action:

```text
4xx
structured error
```

## Business Rule Failure

Examples:

```text
schedule conflict
no eligible recovery path
no compatible stakeholder
```

Action:

```text
clear domain error / valid empty result
```

## Infrastructure Failure

Examples:

```text
database unavailable
OSRM timeout
```

Action:

```text
controlled error
retry only where safe
log incident
```

## ML Failure

Examples:

```text
model file missing
feature schema mismatch
inference exception
```

Action:

```text
model-specific error
model health alert
```

## Programming Bug

Examples:

```text
None handling bug
index error
unexpected state
```

Action:

```text
5xx
stack trace in server logs
regression test
fix root cause
```

---

# 29. Logging Strategy

Use structured logs.

Example:

```json
{
  "event": "route_optimization_failed",
  "schedule_id": 101,
  "reason": "OSRM_TIMEOUT",
  "duration_ms": 5000
}
```

Never log:

```text
password
JWT secret
raw auth token
sensitive uploaded content
```

Useful event names:

```text
user_registered
user_authenticated
classification_started
classification_completed
classification_failed
forecast_started
forecast_completed
schedule_generated
schedule_failed
route_requested
route_completed
route_failed
recovery_generated
matching_generated
```

---

# 30. Debugging by Module

## Classification Debug Checklist

```text
image received?
file valid?
image decoded?
preprocessing shape correct?
model loaded?
feature shape correct?
class mapping correct?
confidence range valid?
database write successful?
```

## Forecast Debug Checklist

```text
timestamps sorted?
time grain correct?
missing values handled?
train/test split chronological?
future leakage absent?
features aligned?
model loaded?
prediction shape correct?
metrics calculated correctly?
```

## Scheduling Debug Checklist

```text
forecast exists?
collection points exist?
constraints valid?
priority values normalized?
duplicate tasks removed?
time windows valid?
```

## Routing Debug Checklist

```text
coordinates valid?
correct coordinate order?
OSRM endpoint correct?
route matrix received?
baseline generated?
candidate route calculated?
distance aggregation correct?
```

## Recovery Debug Checklist

```text
material normalized?
rule exists?
quantity constraint evaluated?
pathway returned?
```

## Matching Debug Checklist

```text
material filter correct?
inactive stakeholders removed?
capacity checked?
location score normalized?
ties deterministic?
reasons generated?
```

---

# 31. Model Versioning

Every model artifact must have:

```text
model_name
model_version
training_dataset
training_date
feature_schema_version
metrics
artifact_path/reference
```

Example:

```text
classification-v1
forecasting-v1
```

Never overwrite an important production model without recording the version change.

---

# 32. ML/Data Experiment Structure

```text
ml/
├── classification/
│   ├── prepare.py
│   ├── train.py
│   ├── evaluate.py
│   └── infer.py
│
├── forecasting/
│   ├── prepare.py
│   ├── train.py
│   ├── evaluate.py
│   └── infer.py
│
└── evaluation/
    ├── metrics.py
    └── reports.py
```

Do not place exploratory notebook logic directly inside API code.

---

# 33. Model Evaluation Gates

A model should not enter application-serving code just because it trains successfully.

Required:

```text
dataset validated
↓
baseline established
↓
train/validation/test protocol defined
↓
metrics generated
↓
error analysis completed
↓
model artifact versioned
↓
inference contract tested
```

---

# 34. Data Quality Gates

Before model training:

```text
schema check
null check
duplicate check
range check
category check
timestamp check
outlier review
```

For images:

```text
file integrity
class labels
unsupported files
duplicate/image leakage checks
```

---

# 35. Route Evaluation Gates

A route optimization feature is not complete when a line appears on a map.

Require:

```text
baseline route
optimized route
distance for both
duration for both
optimization runtime
number of stops
```

Store results in a reproducible evaluation record.

---

# 36. Scheduling Evaluation Gates

Require:

```text
number of collection tasks
forecasted demand covered
constraint violations
duplicate tasks
execution time
```

---

# 37. Recovery Evaluation Gates

Because the deck does not define a complete ground-truth recovery dataset, implementation must first establish a reference/rule set.

Then measure:

```text
recommendation agreement
unsupported recommendation rate
missing recommendation rate
```

Do not invent an ML accuracy number where no ground truth exists.

---

# 38. Matching Evaluation Gates

At minimum verify:

```text
material compatibility
capacity compatibility
active stakeholder
ranking determinism
explainable reasons
```

If labeled ground truth becomes available, add:

```text
Precision@K
Recall@K
ranking metrics
```

---

# 39. API Testing Strategy

Use:

```text
pytest
HTTP client test fixtures
test database
dependency overrides
mocked external services
```

Do not call the live OSRM service in every unit test.

Use:

```text
unit tests → mocked adapter
integration tests → controlled external fixture
selected E2E test → live service where appropriate
```

---

# 40. External Service Adapter Pattern

Wrap OSRM behind an interface:

```python
class RoutingProvider:
    def get_route(self, coordinates):
        ...
```

Implementation:

```python
class OSRMProvider(RoutingProvider):
    ...
```

This makes it possible to test:

```text
route logic
```

without depending on the network.

---

# 41. Repository Pattern

Domain logic should not directly contain SQL.

Example:

```python
class WasteRepository:
    def create(...)
    def get(...)
    def list(...)
```

Then:

```text
application service
    ↓
repository
    ↓
database
```

This makes business rules testable with fake repositories.

---

# 42. Configuration Strategy

Environment variables:

```text
APP_ENV=
DATABASE_URL=
JWT_SECRET=
JWT_EXPIRE_MINUTES=
OSRM_BASE_URL=
MODEL_DIR=
LOG_LEVEL=
```

Never hardcode secrets or environment-specific URLs.

---

# 43. Docker Strategy

Initial services:

```text
backend
frontend
postgres
```

Only add more containers when the implementation requires them.

Development:

```text
docker compose up
```

Deployment:

```text
build
test
image
deploy
```

---

# 44. CI Strategy

Pipeline:

```text
Checkout
  ↓
Install backend
  ↓
Lint
  ↓
Type check
  ↓
Unit tests
  ↓
Integration tests
  ↓
Build frontend
  ↓
Build backend
  ↓
Docker build
```

Failure of critical tests should stop the pipeline.

---

# 45. Pull Request Checklist

Every PR should answer:

```text
What requirement does this implement?
What business rule changed?
What tests were added?
What edge cases were tested?
Does this change database schema?
Does this change API contract?
Does this change model behavior?
Was documentation updated?
```

---

# 46. Definition of Done

A feature is DONE only when:

```text
[ ] Requirement defined
[ ] Domain logic implemented
[ ] Validation implemented
[ ] Unit tests written
[ ] Edge cases tested
[ ] Integration test written
[ ] API contract documented
[ ] Error handling implemented
[ ] Logging added
[ ] Database migration added if needed
[ ] Frontend integrated if required
[ ] Regression tests pass
[ ] CI passes
[ ] README/docs updated
```

---

# 47. Build Order — Detailed Execution Sequence

Use the following exact order.

## Step 1

Repository + Docker + PostgreSQL + FastAPI + React.

## Step 2

Config + logging + global error handling.

## Step 3

Database base + migrations.

## Step 4

User + auth + RBAC.

## Step 5

Waste records + locations.

## Step 6

Classification interfaces + model pipeline.

## Step 7

Forecasting pipeline.

## Step 8

Scheduling domain engine.

## Step 9

OSRM routing adapter.

## Step 10

Route optimization algorithm.

## Step 11

Recovery engine.

## Step 12

Stakeholder + matching engine.

## Step 13

Cross-module orchestration.

## Step 14

Analytics service.

## Step 15

React dashboard.

## Step 16

End-to-end workflow tests.

## Step 17

Research evaluation.

## Step 18

Docker hardening + CI/CD.

---

# 48. First Vertical Slice

Before building all modules, prove this slice:

```text
Login
  ↓
Create waste record
  ↓
Read waste record
  ↓
Show it on dashboard
```

Then prove:

```text
Waste record
  ↓
Forecast
  ↓
Dashboard
```

Then:

```text
Forecast
  ↓
Schedule
  ↓
Dashboard
```

Then:

```text
Schedule
  ↓
Route
  ↓
Map/dashboard
```

Then:

```text
Waste
  ↓
Recovery
  ↓
Matching
```

Only after those slices work should the system be called end-to-end integrated.

---

# 49. Core Function Catalog

## Authentication

```python
register_user
authenticate_user
hash_password
verify_password
create_access_token
decode_access_token
require_role
```

## Waste

```python
validate_waste_record
normalize_waste_category
normalize_quantity
create_waste_record
get_waste_record
list_waste_records
```

## Classification

```python
validate_image
preprocess_image
load_classifier
predict_waste
validate_prediction
get_segregation_recommendation
persist_classification
```

## Forecasting

```python
clean_history
aggregate_history
build_features
split_temporal_data
train_forecaster
predict_forecast
calculate_forecast_metrics
persist_forecast
```

## Scheduling

```python
calculate_collection_priority
validate_collection_constraints
generate_collection_candidates
select_collection_window
generate_schedule
validate_schedule
persist_schedule
```

## Routing

```python
validate_coordinates
fetch_osrm_route
fetch_osrm_matrix
generate_baseline_route
generate_candidate_routes
calculate_route_cost
select_best_route
persist_route
```

## Recovery

```python
normalize_material
lookup_recovery_rules
evaluate_recovery
rank_recovery_options
persist_recommendation
```

## Matching

```python
filter_material_matches
filter_capacity_matches
calculate_capacity_fit
calculate_geographic_fit
calculate_availability
calculate_match_score
rank_matches
generate_match_reasons
persist_matches
```

## Analytics

```python
calculate_waste_kpis
calculate_forecast_kpis
calculate_collection_kpis
calculate_route_kpis
calculate_recovery_kpis
calculate_circularity_kpis
```

---

# 50. Core Business Logic Contracts

Each domain function should follow this mental contract:

```text
Input
 ↓
Validate
 ↓
Normalize
 ↓
Apply business rules
 ↓
Calculate
 ↓
Validate output
 ↓
Return typed result
```

Example:

```python
def calculate_match_score(candidate, requirement, weights):
    # 1. validate
    # 2. calculate normalized components
    # 3. apply weights
    # 4. validate score bounds
    # 5. return result
```

---

# 51. Property-Based / Invariant Testing

Where practical, test invariants rather than only examples.

Examples:

```text
route distance >= 0
forecast quantity >= 0
match score within [0,1]
priority within configured range
latitude/longitude valid
```

Useful properties:

```text
Adding an incompatible stakeholder must not create a valid match.

Changing an inactive stakeholder to active may create eligibility,
but must not bypass material/capacity constraints.

A route with no stops cannot have positive collection distance.

A prediction record without model_version is invalid.
```

---

# 52. Performance Test Plan

Measure:

## API

```text
p50 latency
p95 latency
error rate
```

## Classification

```text
preprocessing time
inference time
total request time
```

## Forecasting

```text
feature generation time
prediction time
```

## Routing

```text
external request time
optimization time
total route generation time
```

Do not optimize prematurely.

First establish measurements.

---

# 53. Security Test Plan

Test:

```text
unauthenticated endpoint access
wrong-role access
expired JWT
malformed JWT
SQL injection attempts
unsafe file upload
oversized upload
invalid JSON
mass assignment attempts
secret leakage in logs
```

---

# 54. Data/ML Reproducibility

Every reported experiment should identify:

```text
dataset version
data preprocessing version
feature version
model version
random seed
train/test split
metrics
timestamp
```

Without this, research results are difficult to reproduce.

---

# 55. Research Claim Discipline

Do not use:

```text
reduces landfill dependency
```

as a measured result unless the experiment actually measures landfill diversion.

Use:

```text
provides landfill-diversion estimation/recommendation
```

when it is only a computed potential.

Do not use:

```text
reduces collection cost
```

unless a monetary cost model and baseline comparison exist.

Use:

```text
reduces route distance/time in the evaluated scenario
```

when that is what was actually measured.

Do not use:

```text
recycling is guaranteed
```

for a software match.

Use:

```text
potential recovery/recycling pathway
```

unless confirmed external evidence exists.

---

# 56. Release Gates

## Alpha

```text
[ ] Backend foundation
[ ] Database
[ ] Auth
[ ] Waste records
[ ] Classification prototype
[ ] Tests
```

## Beta

```text
[ ] Forecasting
[ ] Scheduling
[ ] Routing
[ ] Recovery
[ ] Matching
[ ] Dashboard
[ ] E2E workflow
```

## Research Release

```text
[ ] Baselines
[ ] Evaluation datasets
[ ] Metrics
[ ] Error analysis
[ ] Reproducible experiments
[ ] Figures/tables
```

## Final Release

```text
[ ] Security checks
[ ] CI/CD
[ ] Docker deployment
[ ] Documentation
[ ] Demo workflow
[ ] Research results
```

---

# 57. Debugging Protocol for Team Use

For every defect create:

```text
BUG-ID
Title
Environment
Input
Expected
Actual
Reproduction steps
Root cause
Fix
Regression test
Status
```

Example:

```text
BUG-ROUTE-001

Title:
Route distance is zero for multiple stops.

Expected:
Distance > 0 when valid stops are geographically distinct.

Actual:
Distance = 0.

Likely investigation:
1. coordinate ordering
2. OSRM response parsing
3. distance aggregation
4. unit conversion

Fix:
Correct parser/aggregation.

Regression:
test_route_distance_multiple_stops()
```

---

# 58. Team Development Rules

## Rule 1

No direct SQL from route handlers.

## Rule 2

No business rules inside React components.

## Rule 3

No production model without evaluation metrics.

## Rule 4

No external-service dependency inside unit tests.

## Rule 5

No schema change without migration.

## Rule 6

No bug fix without a regression test for a reproducible defect.

## Rule 7

No KPI without a documented calculation.

## Rule 8

No research claim without an experiment or explicit qualification.

---

# 59. What NOT to Build Yet

Avoid starting with:

```text
microservices everywhere
Kubernetes
real-time streaming
IoT
mobile application
payment system
full marketplace
advanced LLM agents
computer vision hardware
```

These are not required to prove the central ECO-LOOP workflow.

The strongest first target is:

```text
Software platform
+
validated datasets
+
ML prediction
+
deterministic business engines
+
routing
+
recoverability/matching
+
measurable evaluation
```

---

# 60. Immediate First Sprint

The team should begin with:

```text
1. Freeze React vs Flutter decision.
2. Freeze primary database.
3. Create repository structure.
4. Create Docker Compose.
5. Create FastAPI skeleton.
6. Create React skeleton.
7. Add PostgreSQL.
8. Add Alembic.
9. Add /health endpoint.
10. Add pytest setup.
11. Add database test fixture.
12. Add user/auth tables.
13. Add JWT authentication.
14. Add WasteRecord schema.
15. Add first CRUD tests.
```

Only after this passes should ML work be wired into the backend.

---

# 61. First Milestone: Vertical Integration

The first meaningful milestone is:

```text
User
 ↓
Login
 ↓
Create waste record
 ↓
Forecast
 ↓
Generate schedule
 ↓
Generate route
 ↓
Generate recovery recommendation
 ↓
Generate circular match
 ↓
Read results from dashboard
```

This milestone proves the **integration claim**.

The second milestone is quantitative:

```text
classification metrics
+
forecast metrics
+
route baseline comparison
+
recovery evaluation
+
matching evaluation
```

That milestone proves the **research evaluation**.

---

# 62. Final Implementation Acceptance Criteria

ECO-LOOP is implementation-ready only when all of the following are explicit:

### Product

```text
[ ] Problem definition
[ ] User roles
[ ] Core workflow
[ ] Non-goals
```

### Data

```text
[ ] Dataset sources documented
[ ] Schemas defined
[ ] Data validation defined
[ ] Provenance tracked
```

### AI/ML

```text
[ ] Model interfaces
[ ] Baselines
[ ] Evaluation protocol
[ ] Model versions
[ ] Leakage controls
```

### Business Logic

```text
[ ] Scheduling rules
[ ] Route objective
[ ] Recovery rules
[ ] Matching constraints
[ ] Matching score
[ ] Analytics definitions
```

### Backend

```text
[ ] FastAPI
[ ] Authentication
[ ] RBAC
[ ] Repositories
[ ] Services
[ ] Error contract
[ ] Transactions
```

### Frontend

```text
[ ] Login
[ ] Dashboard
[ ] Classification UI
[ ] Forecast UI
[ ] Scheduling UI
[ ] Route UI
[ ] Recovery UI
[ ] Matching UI
```

### Quality

```text
[ ] Unit tests
[ ] Integration tests
[ ] E2E tests
[ ] Regression tests
[ ] Security tests
[ ] Performance measurements
```

### DevOps

```text
[ ] Docker
[ ] CI
[ ] environment configuration
[ ] structured logs
[ ] reproducible deployment
```

### Research

```text
[ ] Research questions
[ ] Baselines
[ ] Experimental datasets
[ ] Metrics
[ ] Error analysis
[ ] Reproducible results
```

---

# 63. Final Engineering Strategy

The project should be built as:

```text
                 DATA
                  ↓
          ┌───────────────┐
          │ DOMAIN MODEL  │
          └───────┬───────┘
                  ↓
       ┌──────────────────────┐
       │ DETERMINISTIC LOGIC  │
       │ schedule / recovery  │
       │ matching / scoring   │
       └──────────┬───────────┘
                  ↓
          ┌───────────────┐
          │     ML        │
          │ classify      │
          │ forecast      │
          └───────┬───────┘
                  ↓
          ┌───────────────┐
          │  OPTIMIZATION │
          │ routing       │
          └───────┬───────┘
                  ↓
          ┌───────────────┐
          │ APPLICATION   │
          │ API + DB      │
          └───────┬───────┘
                  ↓
          ┌───────────────┐
          │   DASHBOARD   │
          └───────────────┘
                  ↓
          MEASURABLE RESULTS
```

The key implementation strategy is:

**Build the decision engines first, expose them through clean APIs second, connect the UI third, and prove every claimed improvement with a baseline and testable metric.**

That approach prevents ECO-LOOP from becoming a collection of disconnected CRUD screens and gives the classification → prediction → scheduling → routing → recovery → matching workflow a real engineering contract.
