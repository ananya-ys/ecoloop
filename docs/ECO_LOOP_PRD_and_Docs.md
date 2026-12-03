# ECO-LOOP --- Complete Product & Engineering Documentation

**Project:** ECO-LOOP --- Smart Waste Management and Circular Enablement
Platform\
**Project Type:** Software / AI Platform\
**Document Version:** 1.0\
**Source Baseline:** ECO-LOOP Mini Project Review-1 deck\
**Primary Backend:** FastAPI / Python\
**Frontend:** React + Tailwind CSS\
**ML:** Scikit-learn / XGBoost\
**Databases:** PostgreSQL / MongoDB\
**Routing:** OpenStreetMap + OSRM\
**Deployment:** Docker\
**CI/CD:** GitHub Actions

> **Scope rule:** ECO-LOOP is a software-only system. This documentation
> does not assume smart bins, sensors, Arduino/Raspberry Pi, physical
> IoT devices, or hardware simulation.

------------------------------------------------------------------------

# 1. Product Requirements Document (PRD)

## 1.1 Product Summary

ECO-LOOP is a software/AI platform for intelligent waste-management and
circular-economy decision support.

The platform addresses five related operational problems:

1.  Poor waste segregation.
2.  Limited waste-generation data and forecasting.
3.  Inefficient collection scheduling.
4.  Unoptimized transportation routes.
5.  Limited visibility into recoverable materials and downstream
    reuse/recycling opportunities.

The platform connects these stages into a single software workflow:

**Waste Classification → Waste Prediction → Collection Scheduling →
Route Optimization → Resource Recovery → Circular Matching →
Sustainability Analytics**

The Review-1 deck explicitly positions the project as software and
identifies waste classification, waste-generation prediction, smart
scheduling, route optimization, and a waste-management dashboard as core
objectives.

## 1.2 Problem Statement

Rapid urbanization and consumption increase municipal and commercial
waste generation. Existing workflows may prioritize collection and
disposal while providing weaker support for intelligent segregation,
resource recovery, and reuse.

Poor segregation increases contamination. Weak historical data makes
proactive planning difficult. Inefficient scheduling and transportation
increase unnecessary travel and operating cost. Fragmented processes
also reduce visibility into recoverable materials.

ECO-LOOP aims to provide an integrated decision-support platform rather
than a collection-only application.

## 1.3 Product Vision

Build a software platform that converts heterogeneous waste-related data
into actionable operational decisions:

-   What type of waste is this?
-   How much waste is likely to be generated?
-   When should collection occur?
-   Which collection route should be used?
-   Which material may be recoverable?
-   Who could potentially use or recycle the recovered material?
-   What sustainability outcomes are being achieved?

## 1.4 Goals

### Primary Goals

-   Provide AI-assisted waste classification.
-   Generate segregation recommendations.
-   Forecast future waste generation from historical data.
-   Support proactive collection scheduling.
-   Optimize collection routes using geographic/routing data.
-   Identify potential resource-recovery pathways.
-   Match recovered resources with relevant stakeholders.
-   Provide operational and sustainability analytics.
-   Expose functionality through APIs and a web dashboard.
-   Deploy the software reproducibly using Docker.
-   Automate quality checks through CI/CD.

### Secondary Goals

-   Maintain traceable prediction results.
-   Provide role-based access control.
-   Maintain auditable operational records.
-   Support future extension of individual AI/optimization components.

## 1.5 Non-Goals

The following are outside the current project scope:

-   Physical smart bins.
-   IoT sensors.
-   Arduino/Raspberry Pi integration.
-   Hardware-based fill-level monitoring.
-   Real-world vehicle control.
-   Autonomous physical waste collection.
-   Payment settlement between recyclers and users.
-   Legal certification of recyclability.
-   Guaranteed commercial matching or marketplace transactions.
-   Medical/hazardous-waste compliance certification.
-   A claim that software predictions are equivalent to ground truth
    without validation.

## 1.6 Target Users

### Administrator

Responsible for platform configuration, users, roles, datasets, system
health, and high-level analytics.

### Waste Management Operator

Uses forecasts, schedules, route recommendations, collection records,
and operational dashboards.

### Recovery/Recycling Stakeholder

Provides information about accepted material categories, capacity, and
potential resource requirements.

### Resource User / Organization

Can be represented as a potential recipient of recoverable resources.

### Analyst / Project Evaluator

Uses analytics, model metrics, system KPIs, and historical results to
evaluate system performance.

## 1.7 Core User Journeys

### Journey A --- Waste Classification

1.  User uploads or submits a waste image.
2.  Backend validates the input.
3.  Classification model processes the image.
4.  System returns predicted waste category.
5.  System returns confidence/quality information where supported.
6.  System provides a segregation recommendation.
7.  Prediction is persisted for analytics.

### Journey B --- Waste Forecasting

1.  Historical waste data is loaded.
2.  Data validation and preprocessing are performed.
3.  Features are generated.
4.  Forecasting model predicts future waste quantity.
5.  Prediction is stored with timestamp, scope, model version, and
    relevant metadata.
6.  Forecast is exposed to scheduling and dashboard services.

### Journey C --- Scheduling

1.  System receives forecast quantities and collection constraints.
2.  Collection requirements are generated.
3.  Candidate collection windows are evaluated.
4.  Schedule is generated.
5.  Schedule is stored and presented to operators.

### Journey D --- Route Optimization

1.  Scheduled collection points are identified.
2.  Geographic locations are validated.
3.  OpenStreetMap/OSRM is used to obtain routing information.
4.  Candidate routes are evaluated.
5.  Selected route is returned with distance/time information.
6.  Route results are stored for comparison and analytics.

### Journey E --- Resource Recovery

1.  Waste composition/category is identified.
2.  Relevant material is evaluated against recovery rules/data.
3.  Potential recovery pathway is generated.
4.  Recovery recommendation is stored.
5.  Recovery results feed circular matching.

### Journey F --- Circular Matching

1.  Recoverable material becomes available.
2.  Stakeholder profiles are filtered by material compatibility.
3.  Additional constraints such as location/capacity can be applied when
    available.
4.  Candidate stakeholders are returned.
5.  Match rationale and relevant metadata are retained.

## 1.8 Functional Requirements

### FR-001 Authentication

The system shall authenticate users using JWT-based authentication.

### FR-002 Authorization

The system shall support role-based access control.

### FR-003 Waste Classification

The system shall accept supported waste images and return a predicted
waste category.

### FR-004 Segregation Recommendation

The system shall translate classification output into a segregation
recommendation.

### FR-005 Waste Forecasting

The system shall accept historical waste data and generate future
waste-generation forecasts.

### FR-006 Forecast Persistence

The system shall persist forecasts with timestamps and model/version
metadata.

### FR-007 Collection Scheduling

The system shall generate collection schedules using forecast and
collection information.

### FR-008 Route Optimization

The system shall use OpenStreetMap/OSRM-derived routing information to
support route optimization.

### FR-009 Route Metrics

The system shall expose route distance and travel-time information where
available.

### FR-010 Resource Recovery

The system shall generate recommendations for potential
recovery/recycling pathways.

### FR-011 Circular Matching

The system shall identify potentially relevant recyclers, users, or
other stakeholders for recovered materials.

### FR-012 Dashboard

The system shall provide dashboard views for operational and
sustainability metrics.

### FR-013 Alerts

The system shall expose actionable alerts for relevant operational
conditions.

### FR-014 Auditability

The system shall retain sufficient metadata to trace important
predictions, schedules, routes, and recommendations.

### FR-015 API

The backend shall expose REST APIs for frontend and system integration.

## 1.9 Non-Functional Requirements

### Performance

-   API endpoints should respond within defined project SLOs.
-   Model inference latency should be measured independently from
    network latency.
-   Route-service latency should be measured because routing is
    externally dependent.

### Reliability

-   Invalid input shall not crash the service.
-   External routing failures shall produce controlled errors.
-   Model failures shall be observable.
-   Database operations shall use transactional boundaries where
    required.

### Security

-   Passwords shall never be stored in plaintext.
-   JWTs shall be validated server-side.
-   Authorization shall be enforced on protected endpoints.
-   Upload validation shall restrict unsupported files.
-   Secrets shall not be committed to source control.

### Maintainability

-   Services should have clear module boundaries.
-   Business logic should not be tightly coupled to HTTP handlers.
-   Model versions should be identifiable.
-   Configuration should be environment-driven.

### Reproducibility

-   Development and production dependencies should be pinned
    appropriately.
-   Docker should provide a reproducible runtime.
-   CI should run automated quality checks.

## 1.10 Success Criteria

The system is considered functionally complete when:

-   A user can authenticate.
-   Waste classification can be executed end-to-end.
-   Waste forecasts can be generated from supported historical data.
-   A schedule can be generated from forecast/collection inputs.
-   A route can be generated using geographic/routing data.
-   Recovery recommendations can be produced.
-   Circular matches can be returned.
-   Dashboard metrics reflect persisted system data.
-   Automated tests cover critical backend behavior.
-   Dockerized deployment succeeds.
-   CI executes automated checks.

------------------------------------------------------------------------

# 2. Software Requirements Specification (SRS)

## 2.1 System Scope

ECO-LOOP is a modular web-based AI platform consisting of:

-   React frontend.
-   FastAPI backend.
-   Authentication and authorization.
-   Data persistence.
-   ML inference/training components.
-   Scheduling service.
-   Route optimization service.
-   Recovery engine.
-   Circular matching engine.
-   Analytics layer.
-   External routing integration.

## 2.2 High-Level Architecture

``` text
                        ┌──────────────────────┐
                        │      React UI        │
                        │   Tailwind CSS       │
                        └──────────┬───────────┘
                                   │ HTTPS / REST
                                   ▼
                        ┌──────────────────────┐
                        │     FastAPI API      │
                        │ Auth + RBAC + API    │
                        └──────────┬───────────┘
                                   │
          ┌────────────────────────┼────────────────────────┐
          │                        │                        │
          ▼                        ▼                        ▼
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│ Classification  │      │ Forecasting     │      │ Scheduling      │
│ Service         │      │ Service         │      │ Service         │
└────────┬────────┘      └────────┬────────┘      └────────┬────────┘
         │                        │                        │
         └────────────────────────┼────────────────────────┘
                                  ▼
                       ┌─────────────────────┐
                       │ Decision / Workflow │
                       │ Orchestration       │
                       └──────────┬──────────┘
                                  │
              ┌───────────────────┼──────────────────┐
              ▼                   ▼                  ▼
      ┌───────────────┐   ┌───────────────┐  ┌───────────────┐
      │ Route Engine  │   │ Recovery      │  │ Circular      │
      │ OSM + OSRM    │   │ Engine        │  │ Matching      │
      └───────┬───────┘   └──────┬────────┘  └──────┬────────┘
              │                  │                  │
              └──────────────────┼──────────────────┘
                                 ▼
                    ┌─────────────────────────┐
                    │ PostgreSQL / MongoDB    │
                    │ Operational + AI Data   │
                    └─────────────────────────┘
```

## 2.3 Architecture Principle

The system should be modular enough that individual components can be
evaluated independently while still supporting an end-to-end workflow.

The research claim should not be based merely on the presence of
modules. Integration must be demonstrated through measurable data flow
and end-to-end experiments.

## 2.4 Suggested Backend Layers

``` text
app/
├── api/
│   └── routes/
├── core/
│   ├── config.py
│   ├── security.py
│   └── logging.py
├── domain/
│   ├── entities/
│   └── services/
├── application/
│   ├── classification/
│   ├── forecasting/
│   ├── scheduling/
│   ├── routing/
│   ├── recovery/
│   └── matching/
├── infrastructure/
│   ├── database/
│   ├── repositories/
│   ├── routing/
│   └── model_store/
├── schemas/
├── models/
└── main.py
```

This structure is a recommended engineering organization, not something
explicitly shown in the Review-1 deck.

------------------------------------------------------------------------

# 3. Data Architecture

## 3.1 Dataset Inventory

  -----------------------------------------------------------------------
  Domain                  Dataset / Source        Intended Use
  ----------------------- ----------------------- -----------------------
  Waste generation        World Bank --- What a   Waste-generation
                          Waste 3.0               analysis and
                                                  forecasting

  Waste classification    TrashNet                Image-based waste
                                                  classification

  Indian context          Waste Management &      India-specific analysis
                          Recycling in Indian     and prediction
                          Cities                  

  Geographic              OpenStreetMap           Road/location features

  Routing                 OSRM                    Route distance, time
                                                  and path

  Recovery                What a Waste 3.0        Recovery
                                                  recommendations

  End-to-end              Integrated Waste        Combined system
                          Dataset                 evaluation
  -----------------------------------------------------------------------

The Review-1 deck explicitly lists these sources and purposes.

## 3.2 Data Validation

Every ingestion pipeline should validate:

-   Required columns.
-   Data types.
-   Missing values.
-   Invalid timestamps.
-   Invalid geographic coordinates.
-   Negative quantities.
-   Duplicate records.
-   Unsupported image formats.
-   Corrupted image files.
-   Category consistency.

## 3.3 Data Provenance

Each ML result should ideally retain:

``` text
dataset/source
data_version
model_version
prediction_timestamp
input_reference
output
confidence/metric where applicable
```

## 3.4 Suggested Core Entities

### User

``` text
id
email
password_hash
role
is_active
created_at
updated_at
```

### WasteClassification

``` text
id
input_reference
predicted_category
confidence
model_version
created_at
```

### WasteRecord

``` text
id
location_id
waste_category
quantity
unit
recorded_at
source
```

### Forecast

``` text
id
location_id
target_timestamp
predicted_quantity
model_version
created_at
```

### CollectionPoint

``` text
id
name
latitude
longitude
capacity_or_requirement
active
```

### CollectionSchedule

``` text
id
collection_point_id
scheduled_at
expected_quantity
status
created_at
```

### Route

``` text
id
schedule_id
distance
duration
geometry/reference
routing_source
created_at
```

### RecoveryRecommendation

``` text
id
waste_category
material
recovery_pathway
rationale
created_at
```

### Stakeholder

``` text
id
name
stakeholder_type
accepted_materials
location
capacity
active
```

### CircularMatch

``` text
id
recovery_id
stakeholder_id
match_score
match_reasons
created_at
```

------------------------------------------------------------------------

# 4. AI/ML Specification

## 4.1 Waste Classification

### Objective

Classify waste images into supported categories and generate segregation
recommendations.

### Proposed Baseline

The deck lists Scikit-learn/XGBoost as ML technologies, but TrashNet is
image data. Therefore, the exact image-classification model must be
finalized during implementation.

Do not claim that XGBoost directly performs image classification unless
a documented feature-extraction pipeline is implemented.

### Evaluation

Use classification metrics appropriate to the dataset:

-   Accuracy.
-   Precision.
-   Recall.
-   F1-score.
-   Confusion matrix.
-   Per-class performance.

For imbalanced classes, report macro and weighted metrics separately.

## 4.2 Waste-Generation Forecasting

### Objective

Predict future waste quantities using historical observations.

### Candidate Features

Potential features include:

-   Historical quantity.
-   Waste category.
-   Location.
-   Day/week/month.
-   Collection frequency.
-   Other fields actually available in the selected dataset.

Do not introduce features that are absent from the final dataset without
explicitly documenting how they are obtained.

### Baselines

At minimum compare against a simple baseline such as:

-   Last-value / persistence baseline.
-   Historical mean baseline.

Then compare the selected ML model against those baselines.

### Metrics

Depending on the target:

-   MAE.
-   RMSE.
-   MAPE, where mathematically appropriate.
-   R², where useful.

## 4.3 Recovery Recommendation Engine

This component should initially be treated as a decision/rule engine
unless a validated predictive model is actually trained.

Example:

``` text
Input:
    waste_category = "plastic"

Candidate pathways:
    recycling
    reuse
    disposal

Constraints:
    material type
    contamination status
    available stakeholder capabilities

Output:
    ranked feasible recovery pathways
```

The system must not present a recovery recommendation as a guaranteed
recycling outcome.

## 4.4 Circular Matching Engine

Matching can be formulated as constrained ranking.

Possible matching attributes:

-   Material compatibility.
-   Stakeholder type.
-   Geographic proximity.
-   Capacity.
-   Current availability.
-   Required material quantity.

A basic score can be represented as:

``` text
match_score =
    w1 * material_compatibility
  + w2 * capacity_fit
  + w3 * geographic_fit
  + w4 * availability
```

The weights must be experimentally justified or clearly documented as
design parameters.

------------------------------------------------------------------------

# 5. Scheduling and Route Optimization Specification

## 5.1 Scheduling Inputs

``` text
forecast quantity
collection points
collection frequency
time constraints
operational constraints
```

## 5.2 Scheduling Output

``` text
collection point
date/time
expected quantity
priority
status
```

## 5.3 Route Optimization Inputs

``` text
collection points
coordinates
scheduled collection requirements
routing network/service
```

## 5.4 Routing Pipeline

``` text
Collection Schedule
        ↓
Validate Coordinates
        ↓
Obtain Route Matrix / Routes
        ↓
Generate Candidate Sequences
        ↓
Calculate Route Cost
        ↓
Select Candidate
        ↓
Persist Route
        ↓
Display on Dashboard
```

## 5.5 Route Evaluation

The paper should report measurable values such as:

-   Total distance.
-   Estimated travel time.
-   Number of collection points.
-   Baseline distance/time.
-   Optimized distance/time.
-   Percentage reduction relative to baseline.

Do not claim cost reduction unless a cost model is explicitly defined.

------------------------------------------------------------------------

# 6. Circular Economy Workflow

``` text
Waste Classification
        ↓
Waste Category / Composition
        ↓
Recovery Eligibility
        ↓
Recoverable Material
        ↓
Stakeholder Filtering
        ↓
Candidate Matching
        ↓
Match Ranking
        ↓
Recovery / Reuse Recommendation
        ↓
Circularity KPIs
```

## 6.1 Important Research Boundary

The platform can recommend potential recovery and matching
opportunities.

It should not claim that material was physically recycled, reused, or
diverted from landfill unless the project has actual evidence of those
events.

------------------------------------------------------------------------

# 7. API Specification

Suggested endpoint groups:

## Authentication

``` text
POST /api/v1/auth/register
POST /api/v1/auth/login
GET  /api/v1/auth/me
```

## Classification

``` text
POST /api/v1/classification/predict
GET  /api/v1/classification/{prediction_id}
```

## Waste Data

``` text
POST /api/v1/waste
GET  /api/v1/waste
GET  /api/v1/waste/{id}
```

## Forecasting

``` text
POST /api/v1/forecast
GET  /api/v1/forecast
GET  /api/v1/forecast/{id}
```

## Scheduling

``` text
POST /api/v1/schedules/generate
GET  /api/v1/schedules
PATCH /api/v1/schedules/{id}
```

## Routing

``` text
POST /api/v1/routes/optimize
GET  /api/v1/routes/{id}
```

## Recovery

``` text
POST /api/v1/recovery/recommend
GET  /api/v1/recovery/recommendations
```

## Matching

``` text
POST /api/v1/matches
GET  /api/v1/matches
GET  /api/v1/matches/{id}
```

## Analytics

``` text
GET /api/v1/analytics/overview
GET /api/v1/analytics/collection
GET /api/v1/analytics/recovery
GET /api/v1/analytics/sustainability
```

These are proposed API contracts and must be aligned with the final
implementation.

------------------------------------------------------------------------

# 8. Frontend Specification

## 8.1 Main Views

### Login

-   Authentication.
-   Role-aware redirect.

### Dashboard

Show:

-   Waste volume.
-   Forecast.
-   Collection activity.
-   Route metrics.
-   Recovery opportunities.
-   Circular matches.
-   Sustainability indicators.

### Classification

-   Image upload.
-   Prediction.
-   Confidence.
-   Segregation recommendation.

### Forecasting

-   Historical trend.
-   Forecast horizon.
-   Forecast values.
-   Model information.

### Scheduling

-   Upcoming collection schedule.
-   Expected quantities.
-   Status.
-   Priority.

### Route Planning

-   Collection locations.
-   Route summary.
-   Distance.
-   Duration.

### Recovery

-   Recoverable categories.
-   Recommended pathways.
-   Recovery statistics.

### Circular Matching

-   Material.
-   Candidate stakeholders.
-   Match score.
-   Match rationale.

### Analytics

-   Trends.
-   Model metrics.
-   Operational KPIs.
-   Sustainability indicators.

------------------------------------------------------------------------

# 9. Security Specification

## Authentication

-   JWT-based authentication.
-   Secure password hashing.
-   Token expiration.
-   Protected endpoints.

## Authorization

Example roles:

``` text
ADMIN
OPERATOR
ANALYST
STAKEHOLDER
```

Actual roles should be finalized according to implemented requirements.

## Input Security

-   Validate uploaded files.
-   Limit file size.
-   Validate MIME/type and extension.
-   Sanitize text inputs.
-   Validate coordinates and numeric quantities.

## Secrets

Store secrets using environment variables or deployment secret
management.

Never commit:

``` text
JWT_SECRET
DATABASE_PASSWORD
API_KEYS
```

## Auditability

Record important state-changing operations with:

``` text
actor
action
timestamp
resource
result/status
```

------------------------------------------------------------------------

# 10. Testing Strategy

## 10.1 Unit Tests

Test:

-   Classification preprocessing.
-   Forecast feature generation.
-   Forecast inference.
-   Schedule generation.
-   Route-cost calculation.
-   Recovery rules.
-   Matching score.
-   Authentication utilities.
-   Validation.

## 10.2 Integration Tests

Test:

``` text
API → service → database
API → model
API → routing service
schedule → route
recovery → matching
```

## 10.3 End-to-End Tests

Example:

``` text
Login
  ↓
Submit waste information
  ↓
Classify
  ↓
Generate forecast
  ↓
Create schedule
  ↓
Optimize route
  ↓
Generate recovery recommendation
  ↓
Generate circular matches
  ↓
Verify dashboard
```

## 10.4 ML Testing

Ensure:

-   Train/test separation.
-   No target leakage.
-   Reproducible preprocessing.
-   Reproducible evaluation.
-   Saved model/version identification.
-   Baseline comparison.

## 10.5 CI

GitHub Actions should run:

``` text
lint
type checks
unit tests
integration tests
backend build
frontend build
```

Database migrations should also be validated where practical.

------------------------------------------------------------------------

# 11. Research Methodology

## 11.1 Research Problem

The project identifies fragmentation across waste classification,
prediction, routing, recovery, and reuse.

The research question should therefore not be:

> Can we build a waste-management dashboard?

A stronger formulation is:

> Can an integrated software workflow connecting waste classification,
> waste-generation forecasting, collection planning, route optimization,
> recovery recommendation, and circular matching provide measurable
> improvements over isolated or baseline decision processes?

This formulation must be refined after the final implementation and
available datasets are known.

## 11.2 Research Contributions

Potential contributions, subject to experimental validation:

1.  An integrated software architecture connecting multiple
    waste-management decision stages.
2.  A prediction-to-action workflow linking forecasts with collection
    planning.
3.  Integration of geographic routing into predicted collection
    requirements.
4.  A recovery recommendation layer.
5.  A circular matching mechanism connecting recoverable resources with
    stakeholder requirements.
6.  Unified operational and sustainability analytics.

These should be presented as contributions only if the implementation
and experiments support them.

## 11.3 Experimental Design

The system should be evaluated at multiple levels.

### Experiment A --- Classification

Compare model performance across supported waste categories.

### Experiment B --- Forecasting

Compare ML model against simple baselines.

### Experiment C --- Routing

Compare an unoptimized/baseline route against the optimized route.

### Experiment D --- Recovery

Evaluate recommendation correctness against a documented
rule/ground-truth reference.

### Experiment E --- Matching

Evaluate whether matching constraints are satisfied and whether the
ranking produces sensible candidates.

### Experiment F --- End-to-End

Measure whether upstream predictions can successfully produce downstream
actionable outputs.

------------------------------------------------------------------------

# 12. Evaluation Metrics

  -----------------------------------------------------------------------
  Component                           Primary Metrics
  ----------------------------------- -----------------------------------
  Classification                      Accuracy, Precision, Recall, F1,
                                      confusion matrix

  Forecasting                         MAE, RMSE, MAPE where appropriate,
                                      R²

  Scheduling                          Constraint satisfaction, schedule
                                      feasibility, processing time

  Routing                             Distance, duration, improvement vs
                                      baseline

  Recovery                            Recommendation precision/recall or
                                      rule agreement where ground truth
                                      exists

  Matching                            Precision@K, constraint
                                      satisfaction, ranking quality where
                                      ground truth exists

  API                                 Latency, throughput, error rate

  System                              Availability/reliability metrics
                                      where measurable
  -----------------------------------------------------------------------

## 12.1 Baselines

A credible paper should include baselines.

Examples:

``` text
Classification:
selected model vs simpler baseline

Forecasting:
ML model vs persistence/mean baseline

Routing:
original/input order vs optimized route

Matching:
unranked compatible set vs ranked matching
```

The exact baselines depend on the implemented algorithms.

------------------------------------------------------------------------

# 13. Observability

Track:

``` text
request_count
request_latency
error_rate
model_inference_latency
routing_latency
database_latency
forecast_generation_time
classification_count
route_count
recovery_recommendation_count
match_count
```

Log structured events rather than arbitrary print statements.

Avoid logging passwords, tokens, or sensitive uploaded content.

------------------------------------------------------------------------

# 14. Deployment

## 14.1 Dockerized Services

Potential containers:

``` text
frontend
backend
database
```

Additional services should only be introduced if required by the
implementation.

## 14.2 Environment Configuration

Example:

``` text
DATABASE_URL=
JWT_SECRET=
OSRM_BASE_URL=
MODEL_PATH=
ENVIRONMENT=
LOG_LEVEL=
```

## 14.3 Deployment Flow

``` text
Developer
   ↓
Git Push
   ↓
GitHub
   ↓
GitHub Actions
   ↓
Lint / Type Check / Tests
   ↓
Build
   ↓
Docker Image
   ↓
Deployment Environment
```

------------------------------------------------------------------------

# 15. Project Directory Structure

Recommended structure:

``` text
ecoloop/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── domain/
│   │   ├── application/
│   │   ├── infrastructure/
│   │   ├── models/
│   │   └── schemas/
│   ├── tests/
│   ├── alembic/
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── types/
│   ├── Dockerfile
│   └── package.json
│
├── ml/
│   ├── classification/
│   ├── forecasting/
│   ├── evaluation/
│   └── notebooks/
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── README.md
│
├── docs/
│   ├── PRD.md
│   ├── SRS.md
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── DATA.md
│   ├── ML.md
│   ├── RESEARCH.md
│   ├── TESTING.md
│   └── DEPLOYMENT.md
│
├── docker-compose.yml
├── .github/
│   └── workflows/
└── README.md
```

------------------------------------------------------------------------

# 16. Requirements Traceability Matrix

  -------------------------------------------------------------------------
  Requirement             Component                 Validation
  ----------------------- ------------------------- -----------------------
  Authentication          Auth service              API tests

  RBAC                    Auth/service layer        Authorization tests

  Classification          ML service                Classification metrics

  Segregation             Classification/decision   Functional tests
  recommendation          layer                     

  Forecasting             Forecast service          MAE/RMSE/etc.

  Scheduling              Scheduling service        Feasibility tests

  Route optimization      Routing service           Distance/time
                                                    comparison

  Recovery                Recovery engine           Rule/ground-truth
                                                    evaluation

  Matching                Matching engine           Matching
                                                    metrics/constraint
                                                    checks

  Dashboard               React                     E2E/UI validation

  Persistence             Database                  Integration tests

  Deployment              Docker                    Build/deployment
                                                    validation

  CI/CD                   GitHub Actions            Pipeline execution
  -------------------------------------------------------------------------

------------------------------------------------------------------------

# 17. Risk Register

## Risk 1 --- Dataset mismatch

**Problem:** Available datasets may not contain all fields needed for
end-to-end integration.

**Mitigation:** Define a canonical internal schema and document every
transformation.

## Risk 2 --- Weak research novelty

**Problem:** Combining existing techniques in one application may not by
itself constitute a strong research contribution.

**Mitigation:** Define a precise integration hypothesis and conduct
comparative experiments.

## Risk 3 --- Unsupported sustainability claims

**Problem:** A software recommendation does not prove actual recycling
or landfill diversion.

**Mitigation:** Separate predicted/recommended outcomes from observed
real-world outcomes.

## Risk 4 --- Routing evaluation weakness

**Problem:** A route displayed on a map is not evidence of optimization.

**Mitigation:** Define an explicit baseline and compare distance/time.

## Risk 5 --- Forecast leakage

**Problem:** Future information can accidentally enter training
features.

**Mitigation:** Use chronological train/validation/test splits and audit
feature generation.

## Risk 6 --- Classification model mismatch

**Problem:** TrashNet is image data while the current deck lists
Scikit-learn/XGBoost generically.

**Mitigation:** Document the actual image feature/model pipeline and use
metrics appropriate to image classification.

## Risk 7 --- Scope expansion

**Problem:** Adding IoT, hardware, mobile apps, marketplace/payment
features, or unnecessary microservices can dilute the project.

**Mitigation:** Keep the current implementation software/AI-focused.

## Risk 8 --- React/Flutter inconsistency

**Problem:** The deck identifies React/Tailwind as the frontend but also
lists Flutter SDK + Dart under software requirements.

**Mitigation:** Decide and document the actual frontend stack before
implementation. If React is retained, remove Flutter/Dart unless
genuinely required.

------------------------------------------------------------------------

# 18. Known Documentation Issues From Review-1

The following are directly observable inconsistencies or gaps in the
current deck:

### 18.1 TrashNet labeling

The technology table labels TrashNet under:

> Waste Classification --- TrashNet --- Waste generation data

while the dataset section correctly describes TrashNet as image data
used for AI-based waste classification.

This should be corrected.

### 18.2 Frontend inconsistency

The technology stack identifies:

``` text
React + Tailwind CSS
```

but the requirements list:

``` text
Flutter SDK + Dart
```

The final project documentation should contain one clear frontend
decision.

### 18.3 System Overview detail

The deck contains a System Overview section, but the extracted content
does not provide enough architectural detail to treat a particular
diagram/data flow as the authoritative implementation architecture.

The actual implementation should therefore determine the final
architecture diagram.

### 18.4 Evaluation gap

The deck identifies an integrated platform but does not yet define
sufficient quantitative evaluation methodology.

This is a major research-paper work item.

### 18.5 End-to-end dataset

The deck lists an "Integrated Waste Dataset" for end-to-end evaluation.
The final project must document its actual origin, schema, construction
procedure, transformations, and licensing/provenance before using it as
experimental evidence.

------------------------------------------------------------------------

# 19. Implementation Roadmap

## Phase 0 --- Scope Freeze

Deliverables:

-   Final scope.
-   User roles.
-   Architecture decision.
-   Dataset inventory.
-   Frontend decision.
-   Research questions.

## Phase 1 --- Foundation

Deliverables:

-   Repository structure.
-   FastAPI application.
-   React application.
-   PostgreSQL.
-   Authentication.
-   Docker.
-   CI. 

## Phase 2 --- Data Pipeline

Deliverables:

-   Dataset ingestion.
-   Validation.
-   Cleaning.
-   Canonical schemas.
-   Data versioning/provenance.

## Phase 3 --- Classification

Deliverables:

-   Preprocessing.
-   Baseline.
-   Model.
-   Evaluation.
-   API.
-   Persistence.

## Phase 4 --- Forecasting

Deliverables:

-   Feature engineering.
-   Baseline.
-   Model.
-   Evaluation.
-   Forecast API.
-   Persistence.

## Phase 5 --- Scheduling

Deliverables:

-   Scheduling rules.
-   Forecast integration.
-   Constraint validation.
-   Schedule API.

## Phase 6 --- Routing

Deliverables:

-   OSM/OSRM integration.
-   Route generation.
-   Optimization method.
-   Baseline comparison.
-   Route metrics.

## Phase 7 --- Recovery

Deliverables:

-   Recovery data model.
-   Recommendation engine.
-   Evaluation rules.

## Phase 8 --- Circular Matching

Deliverables:

-   Stakeholder model.
-   Compatibility rules.
-   Ranking.
-   Matching API.

## Phase 9 --- Dashboard

Deliverables:

-   Operational dashboard.
-   Forecast dashboard.
-   Route view.
-   Recovery view.
-   Circular matching view.
-   Sustainability analytics.

## Phase 10 --- Research Evaluation

Deliverables:

-   Experimental datasets.
-   Baselines.
-   Metrics.
-   Ablation/integration analysis where appropriate.
-   Results tables.
-   Error analysis.

## Phase 11 --- Production Hardening

Deliverables:

-   Security review.
-   Test coverage.
-   CI/CD.
-   Docker deployment.
-   Logging.
-   Documentation.

------------------------------------------------------------------------

# 20. Definition of Done

A feature is not complete merely because its endpoint works.

For each major feature:

``` text
Requirement defined
        ↓
Data contract defined
        ↓
Implementation completed
        ↓
Unit tests
        ↓
Integration tests
        ↓
Error handling
        ↓
Logging
        ↓
API documentation
        ↓
Frontend integration
        ↓
Performance measurement
        ↓
Research evaluation where applicable
        ↓
Documentation updated
```

------------------------------------------------------------------------

# 21. Final Research-Paper Evidence Checklist

Before claiming that ECO-LOOP improves waste-management decision making,
collect:

## Classification

-   Dataset split.
-   Number of samples/classes.
-   Model configuration.
-   Accuracy.
-   Precision.
-   Recall.
-   F1.
-   Confusion matrix.
-   Failure cases.

## Forecasting

-   Dataset period.
-   Train/validation/test methodology.
-   Baseline.
-   Model.
-   MAE.
-   RMSE.
-   Error analysis.

## Routing

-   Number of locations/routes.
-   Baseline route.
-   Optimized route.
-   Distance before/after.
-   Time before/after.
-   Optimization runtime.

## Recovery

-   Recommendation rules/model.
-   Ground-truth/reference methodology.
-   Correctness measurement.
-   Failure cases.

## Matching

-   Matching constraints.
-   Candidate pool.
-   Ranking method.
-   Precision@K or another justified metric where ground truth exists.
-   Constraint satisfaction.

## End-to-End

-   Input dataset.
-   Pipeline stages.
-   Processing time.
-   Successful workflow rate.
-   Failure/error rate.
-   Evidence that upstream outputs actually feed downstream components.

------------------------------------------------------------------------

# 22. Recommended Research Questions

### RQ1

Can machine-learning-based waste classification provide reliable
category predictions on the selected waste-image dataset?

### RQ2

Can historical waste-generation data support forecasting accuracy
sufficient for proactive collection planning?

### RQ3

Can forecast-informed scheduling combined with route optimization reduce
route distance or estimated travel time relative to a defined baseline?

### RQ4

Can a rule/model-based recovery engine provide consistent and
explainable recovery recommendations?

### RQ5

Can a circular matching mechanism identify compatible downstream
stakeholders based on material and operational constraints?

### RQ6

Does integrating these stages into a single workflow provide measurable
end-to-end benefits compared with evaluating each stage independently?

The final paper should select only the questions that the implementation
can actually test.

------------------------------------------------------------------------

# 23. Architecture Decision Records

## ADR-001 --- Software-Only Architecture

**Decision:** Implement ECO-LOOP as a software/AI platform.

**Reason:** The project is categorized as Software in the Review-1
specification.

**Rejected:** IoT/hardware architecture.

------------------------------------------------------------------------

## ADR-002 --- FastAPI Backend

**Decision:** Use FastAPI for REST APIs and model serving.

**Reason:** It is the backend technology specified by the project.

------------------------------------------------------------------------

## ADR-003 --- React Frontend

**Decision:** Use React + Tailwind CSS unless the team explicitly
changes the frontend decision.

**Reason:** This is the frontend stack listed in the technology section.

**Open issue:** Flutter/Dart appears in the requirements and should be
removed or justified.

------------------------------------------------------------------------

## ADR-004 --- PostgreSQL / MongoDB

**Decision:** Use databases based on actual data-model requirements.

**Open decision:** Avoid using both databases without a concrete reason.
Select one primary operational database unless a second database
provides a demonstrable benefit.

------------------------------------------------------------------------

## ADR-005 --- External Routing Service

**Decision:** Use OpenStreetMap geographic data and OSRM routing
services.

**Reason:** These are specified by the project for route optimization.

**Operational requirement:** Handle routing-service failures, latency,
unavailable routes, and invalid coordinates.

------------------------------------------------------------------------

# 24. README-Level Project Description

ECO-LOOP is a software-only AI platform for intelligent waste management
and circular-economy decision support. It integrates waste
classification, waste-generation forecasting, collection scheduling,
geographic route optimization, resource-recovery recommendations,
circular stakeholder matching, and sustainability analytics into a
unified workflow.

The platform is designed to move beyond collection-centric waste
management by connecting upstream waste intelligence with downstream
recovery and reuse decisions.

------------------------------------------------------------------------

# 25. Source Boundary

This document is derived primarily from the ECO-LOOP Review-1 project
deck.

Statements explicitly supported by the deck include:

-   Software classification.
-   Problem definition.
-   Core objectives.
-   Technology stack.
-   Dataset inventory.
-   Literature-gap framing.
-   Proposed end-to-end workflow.
-   Proposed recovery and circular matching components.

Recommended architecture details, API structures, database schemas,
testing strategy, research questions, experimental methodology, and
implementation practices in this document are engineering/research
planning additions and should be validated against the actual
implementation before being presented as completed project
functionality.

**Primary project source:** ECO-LOOP Review-1 deck.
