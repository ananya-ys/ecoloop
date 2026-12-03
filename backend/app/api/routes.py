"""ECO-LOOP API endpoints.

All write operations use one database transaction, and protected endpoints require
JWT authentication. Routing metrics are explicitly nullable when OSRM is unavailable.
"""

from datetime import datetime, timezone
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db import get_db
from app.dependencies import get_current_user, require_roles
from app.models import (
    AuditLog,
    CircularMatch,
    CollectionPoint,
    CollectionSchedule,
    Forecast,
    RecoveryRecommendation,
    RoutePlan,
    Stakeholder,
    User,
    WasteRecord,
)
from app.schemas import (
    CollectionPointIn,
    CollectionPointOut,
    ForecastIn,
    ForecastOut,
    LoginIn,
    RegisterIn,
    RouteIn,
    ScheduleIn,
    ScheduleOut,
    StakeholderIn,
    StakeholderOut,
    TokenOut,
    UserOut,
    WasteRecordIn,
    WasteRecordOut,
    WASTE_CATEGORIES,
)
from app.services.audit import audit
from app.services.classification import CATEGORIES as IMAGE_CATEGORIES
from app.services.classification import classify_image
from app.services.forecasting import make_forecast
from app.services.matching import rank_stakeholders
from app.services.recovery import recommend
from app.services.routing import candidate_orders, osrm_route
from app.services.scheduling import build_schedule

router = APIRouter()


@router.post("/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        email=email,
        full_name=body.full_name,
        password_hash=hash_password(body.password),
        role=body.role,
    )
    try:
        db.add(user)
        db.flush()
        audit(db, "user.registered", "user", user.id, user, {"role": user.role})
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered") from exc


@router.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower()).first()
    if not user or not verify_password(body.password, user.password_hash) or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(str(user.id), user.role)
    audit(db, "user.login", "user", user.id, user)
    db.commit()
    return {"access_token": token, "user": user}


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/collection-points", response_model=CollectionPointOut, status_code=201)
def create_collection_point(
    body: CollectionPointIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator")),
):
    point = CollectionPoint(**body.model_dump())
    db.add(point)
    db.flush()
    audit(db, "collection_point.created", "collection_point", point.id, user)
    db.commit()
    db.refresh(point)
    return point


@router.get("/collection-points", response_model=list[CollectionPointOut])
def list_collection_points(
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(CollectionPoint)
    if not include_inactive:
        query = query.filter(CollectionPoint.active.is_(True))
    return query.order_by(CollectionPoint.id.asc()).all()


@router.post("/waste-records", response_model=WasteRecordOut, status_code=201)
def create_waste_record(
    body: WasteRecordIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = body.model_dump()
    data["observed_at"] = data["observed_at"] or datetime.now(timezone.utc)
    record = WasteRecord(**data, source="manual", created_by=user.id)
    db.add(record)
    db.flush()
    audit(
        db,
        "waste_record.created",
        "waste_record",
        record.id,
        user,
        {"category": record.category, "quantity_kg": record.quantity_kg},
    )
    db.commit()
    db.refresh(record)
    return record


@router.get("/waste-records", response_model=list[WasteRecordOut])
def list_waste_records(
    scope: str | None = None,
    category: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(WasteRecord)
    if scope:
        query = query.filter(WasteRecord.scope == scope.strip().lower())
    if category:
        key = category.strip().lower()
        if key not in WASTE_CATEGORIES:
            raise HTTPException(422, f"Unknown category. Allowed values: {', '.join(sorted(WASTE_CATEGORIES))}")
        query = query.filter(WasteRecord.category == key)
    return query.order_by(WasteRecord.observed_at.desc(), WasteRecord.id.desc()).limit(limit).all()


@router.post("/classification")
async def classify(
    file: UploadFile = File(...),
    scope: str = "default",
    quantity_kg: float = Query(default=1.0, gt=0, le=1_000_000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(415, "Only JPEG, PNG, and WebP images are supported")
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if not data:
        raise HTTPException(422, "Uploaded image is empty")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"Image exceeds the {settings.max_upload_mb} MB limit")

    try:
        result = classify_image(data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        # The classifier may fail to download/load; this must not terminate the API.
        raise HTTPException(503, str(exc)) from exc

    category = result.get("category")
    if category not in IMAGE_CATEGORIES:
        raise HTTPException(503, "Classifier returned an unsupported category; no record was saved")
    if not isinstance(result.get("confidence"), (int, float)):
        raise HTTPException(503, "Classifier returned an invalid score; no record was saved")

    settings.upload_path.mkdir(parents=True, exist_ok=True)
    suffix = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[file.content_type]
    saved_name = f"{uuid.uuid4().hex}{suffix}"
    target = settings.upload_path / saved_name
    target.write_bytes(data)

    record = WasteRecord(
        scope=scope.strip().lower()[:120] or "default",
        category=category,
        quantity_kg=quantity_kg,
        source="image_classification",
        image_path=saved_name,
        classification_confidence=float(result["confidence"]),
        model_version=str(result.get("model_version", "unknown"))[:80],
        created_by=user.id,
    )
    try:
        db.add(record)
        db.flush()
        audit(
            db,
            "waste.classified",
            "waste_record",
            record.id,
            user,
            {"category": category, "model_version": record.model_version},
        )
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        target.unlink(missing_ok=True)
        raise

    return {**result, "waste_record_id": record.id}


@router.post("/forecasts", response_model=list[ForecastOut], status_code=201)
def create_forecast(
    body: ForecastIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator", "analyst")),
):
    try:
        rows = make_forecast(db, body.scope, body.horizon_days, body.category)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    objects = [Forecast(**row) for row in rows]
    if not objects:
        raise HTTPException(422, "No forecast rows were produced from the available history")
    db.add_all(objects)
    db.flush()
    audit(
        db,
        "forecast.created",
        "forecast",
        objects[0].id,
        user,
        {"scope": body.scope, "horizon_days": body.horizon_days, "model_version": objects[0].model_version},
    )
    db.commit()
    for obj in objects:
        db.refresh(obj)
    return objects


@router.get("/forecasts", response_model=list[ForecastOut])
def list_forecasts(
    scope: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(Forecast)
    if scope:
        query = query.filter(Forecast.scope == scope.strip().lower())
    return query.order_by(Forecast.target_date.desc(), Forecast.id.desc()).limit(limit).all()


@router.post("/schedules", response_model=list[ScheduleOut], status_code=201)
def create_schedules(
    body: ScheduleIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator")),
):
    try:
        rows = build_schedule(db, body.scope, body.forecast_ids, body.scheduled_date)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if not rows:
        raise HTTPException(422, "No positive forecast quantities were available to schedule")
    objects = [CollectionSchedule(**row) for row in rows]
    db.add_all(objects)
    db.flush()
    audit(db, "schedule.created", "collection_schedule", objects[0].id, user, {"count": len(objects), "scope": body.scope})
    db.commit()
    for obj in objects:
        db.refresh(obj)
    return objects


@router.get("/schedules", response_model=list[ScheduleOut])
def list_schedules(
    status_filter: str | None = None,
    scope: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(CollectionSchedule)
    if status_filter:
        query = query.filter(CollectionSchedule.status == status_filter.strip().lower())
    if scope:
        query = query.join(Forecast, CollectionSchedule.forecast_id == Forecast.id).filter(Forecast.scope == scope.strip().lower())
    return query.order_by(CollectionSchedule.scheduled_for.asc(), CollectionSchedule.id.asc()).all()


@router.post("/routes")
async def create_route(
    body: RouteIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator")),
):
    schedules = db.query(CollectionSchedule).filter(CollectionSchedule.id.in_(body.schedule_ids)).all()
    if len(schedules) != len(body.schedule_ids):
        raise HTTPException(404, "One or more schedule IDs were not found")

    point_ids = {schedule.collection_point_id for schedule in schedules}
    points = (
        db.query(CollectionPoint)
        .filter(CollectionPoint.id.in_(point_ids), CollectionPoint.active.is_(True))
        .all()
    )
    if len(points) != len(point_ids):
        raise HTTPException(422, "A scheduled collection point is missing or inactive")

    point_rows = [
        {"id": point.id, "name": point.name, "latitude": point.latitude, "longitude": point.longitude}
        for point in points
    ]
    candidates = candidate_orders((body.start_latitude, body.start_longitude), point_rows)
    evaluated = []
    for candidate in candidates:
        coordinates = [(body.start_latitude, body.start_longitude)] + [
            (point["latitude"], point["longitude"]) for point in candidate
        ]
        metrics = await osrm_route(coordinates)
        evaluated.append((candidate, metrics))

    available = [item for item in evaluated if item[1].get("distance_km") is not None]
    if available:
        ordered, metrics = min(
            available,
            key=lambda item: (item[1]["distance_km"], item[1].get("duration_minutes") or float("inf")),
        )
    else:
        ordered, metrics = evaluated[0]

    route = RoutePlan(
        schedule_ids=body.schedule_ids,
        stop_order=[{"collection_point_id": point["id"], "name": point["name"]} for point in ordered],
        distance_km=metrics.get("distance_km"),
        duration_minutes=metrics.get("duration_minutes"),
        provider=metrics.get("provider", "nearest-neighbour-fallback"),
        status="metrics_unavailable" if metrics.get("distance_km") is None else "computed",
        rationale=(
            f"Evaluated {len(candidates)} deterministic stop-order candidate(s). "
            "The shortest available OSRM road distance is selected; when OSRM is unavailable, "
            "nearest-neighbour order is retained and road metrics remain null. This heuristic "
            "does not guarantee a globally optimal route."
        ),
    )
    db.add(route)
    db.flush()
    audit(db, "route.created", "route", route.id, user, {"provider": route.provider, "stop_count": len(ordered)})
    db.commit()
    db.refresh(route)
    return {
        "id": route.id,
        "schedule_ids": route.schedule_ids,
        "stop_order": route.stop_order,
        "distance_km": route.distance_km,
        "duration_minutes": route.duration_minutes,
        "provider": route.provider,
        "status": route.status,
        "rationale": route.rationale,
    }


@router.get("/routes")
def list_routes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [
        {
            "id": route.id,
            "schedule_ids": route.schedule_ids,
            "stop_order": route.stop_order,
            "distance_km": route.distance_km,
            "duration_minutes": route.duration_minutes,
            "provider": route.provider,
            "status": route.status,
            "rationale": route.rationale,
            "created_at": route.created_at,
        }
        for route in db.query(RoutePlan).order_by(RoutePlan.created_at.desc()).limit(100).all()
    ]


@router.post("/recovery/{waste_record_id}")
def create_recovery(
    waste_record_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    record = db.get(WasteRecord, waste_record_id)
    if not record:
        raise HTTPException(404, "Waste record not found")

    existing = (
        db.query(RecoveryRecommendation)
        .filter(RecoveryRecommendation.waste_record_id == record.id)
        .order_by(RecoveryRecommendation.created_at.desc())
        .first()
    )
    if existing:
        obj = existing
    else:
        obj = RecoveryRecommendation(waste_record_id=record.id, **recommend(record.category))
        db.add(obj)
        db.flush()
        audit(db, "recovery.recommended", "recovery_recommendation", obj.id, user, {"category": record.category, "pathway": obj.pathway})
        db.commit()
        db.refresh(obj)

    return {
        "id": obj.id,
        "waste_record_id": obj.waste_record_id,
        "category": obj.category,
        "pathway": obj.pathway,
        "recoverability": obj.recoverability,
        "instructions": obj.instructions,
        "rationale": obj.rationale,
    }


@router.get("/recovery")
def list_recovery(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [
        {
            "id": item.id,
            "waste_record_id": item.waste_record_id,
            "category": item.category,
            "pathway": item.pathway,
            "recoverability": item.recoverability,
            "instructions": item.instructions,
            "rationale": item.rationale,
            "created_at": item.created_at,
        }
        for item in db.query(RecoveryRecommendation).order_by(RecoveryRecommendation.created_at.desc()).limit(100).all()
    ]


@router.post("/stakeholders", response_model=StakeholderOut, status_code=201)
def create_stakeholder(
    body: StakeholderIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator", "stakeholder")),
):
    values = body.model_dump()
    values["accepted_categories"] = [category.lower() for category in body.accepted_categories]
    stakeholder = Stakeholder(**values)
    db.add(stakeholder)
    db.flush()
    audit(db, "stakeholder.created", "stakeholder", stakeholder.id, user)
    db.commit()
    db.refresh(stakeholder)
    return stakeholder


@router.get("/stakeholders", response_model=list[StakeholderOut])
def list_stakeholders(
    category: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(Stakeholder).filter(Stakeholder.active.is_(True))
    if category:
        key = category.strip().lower()
        if key not in WASTE_CATEGORIES:
            raise HTTPException(422, f"Unknown category. Allowed values: {', '.join(sorted(WASTE_CATEGORIES))}")
        # Filter JSON arrays in Python for consistent SQLite-test and PostgreSQL behavior.
        candidates = query.order_by(Stakeholder.id.asc()).all()
        return [item for item in candidates if key in {str(value).lower() for value in (item.accepted_categories or [])}]
    return query.order_by(Stakeholder.id.asc()).all()


@router.post("/matching/{recovery_id}")
def match_recovery(
    recovery_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    recovery = db.get(RecoveryRecommendation, recovery_id)
    if not recovery:
        raise HTTPException(404, "Recovery recommendation not found")
    record = db.get(WasteRecord, recovery.waste_record_id)
    if not record:
        raise HTTPException(422, "The waste record linked to this recovery recommendation is missing")

    existing = (
        db.query(CircularMatch, Stakeholder.name)
        .join(Stakeholder, Stakeholder.id == CircularMatch.stakeholder_id)
        .filter(CircularMatch.recovery_id == recovery.id)
        .order_by(CircularMatch.score.desc(), CircularMatch.id.asc())
        .all()
    )
    if existing:
        results = [
            {
                "id": match.id,
                "stakeholder_id": match.stakeholder_id,
                "stakeholder_name": name,
                "score": match.score,
                "rationale": match.rationale,
                "status": match.status,
            }
            for match, name in existing
        ]
        return {"recovery_id": recovery.id, "matches": results, "note": "Potential matches only; no transaction or guaranteed acceptance is implied."}

    stakeholders = db.query(Stakeholder).filter(Stakeholder.active.is_(True)).all()
    ranked = rank_stakeholders(recovery, stakeholders, record.quantity_kg)
    results = []
    for item in ranked:
        match = CircularMatch(
            recovery_id=recovery.id,
            stakeholder_id=item["stakeholder"].id,
            score=item["score"],
            rationale=item["rationale"],
        )
        db.add(match)
        db.flush()
        results.append(
            {
                "id": match.id,
                "stakeholder_id": match.stakeholder_id,
                "stakeholder_name": item["stakeholder"].name,
                "score": match.score,
                "rationale": match.rationale,
                "status": match.status,
            }
        )
    audit(db, "circular.matching.completed", "recovery_recommendation", recovery.id, user, {"matches": len(results)})
    db.commit()
    return {
        "recovery_id": recovery.id,
        "matches": results,
        "note": "Potential matches only; no transaction or guaranteed acceptance is implied.",
    }


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    waste_count = db.query(func.count(WasteRecord.id)).scalar() or 0
    observed_kg = db.query(func.coalesce(func.sum(WasteRecord.quantity_kg), 0.0)).scalar() or 0.0
    forecast_count = db.query(func.count(Forecast.id)).scalar() or 0
    planned_count = db.query(func.count(CollectionSchedule.id)).filter(CollectionSchedule.status == "planned").scalar() or 0
    route_count = db.query(func.count(RoutePlan.id)).scalar() or 0
    recovery_count = db.query(func.count(RecoveryRecommendation.id)).scalar() or 0
    match_count = db.query(func.count(CircularMatch.id)).scalar() or 0
    unavailable_routes = db.query(func.count(RoutePlan.id)).filter(RoutePlan.status == "metrics_unavailable").scalar() or 0
    low_confidence = (
        db.query(func.count(WasteRecord.id))
        .filter(WasteRecord.classification_confidence.is_not(None), WasteRecord.classification_confidence < 0.5)
        .scalar()
        or 0
    )

    alerts = []
    if waste_count == 0:
        alerts.append({"severity": "info", "message": "No waste records yet. Add observations or classify an image to begin."})
    if waste_count and forecast_count == 0:
        alerts.append({"severity": "warning", "message": "No forecasts exist. Generate a forecast from historical waste records."})
    if unavailable_routes:
        alerts.append({"severity": "warning", "message": f"{unavailable_routes} route(s) have no OSRM road metrics; a fallback stop order was retained."})
    if low_confidence:
        alerts.append({"severity": "warning", "message": f"{low_confidence} low-score image classification result(s) need manual review."})

    return {
        "metrics": {
            "waste_records": int(waste_count),
            "observed_waste_kg": round(float(observed_kg), 2),
            "forecasts": int(forecast_count),
            "planned_collections": int(planned_count),
            "routes": int(route_count),
            "recovery_recommendations": int(recovery_count),
            "potential_matches": int(match_count),
        },
        "alerts": alerts,
        "data_note": "Metrics are computed from persisted records. Predictions and recommendations are not observed outcomes.",
    }


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "analyst")),
):
    return [
        {
            "id": row.id,
            "user_id": row.user_id,
            "action": row.action,
            "entity_type": row.entity_type,
            "entity_id": row.entity_id,
            "details": row.details,
            "created_at": row.created_at,
        }
        for row in db.query(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).all()
    ]
