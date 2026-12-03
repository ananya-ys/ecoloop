
"""Capacity-aware, location-aware allocation of forecasts to collection points."""

from datetime import datetime, timezone
import math

from sqlalchemy.orm import Session

from app.models import CollectionPoint, Forecast


# Coordinates rounded to five decimal places are used to identify records
# that represent the same physical collection location.
_COORDINATE_PRECISION = 5
_QUANTITY_PRECISION = 2
_REMAINING_EPSILON = 0.005


def _finite_number(value: object) -> float | None:
    """Return a finite float, or None when the value is invalid."""
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None

    return result if math.isfinite(result) else None


def _get_distinct_collection_points(
    db: Session,
) -> list[CollectionPoint]:
    """Return eligible points, deduplicated by physical coordinates.

    When multiple active records share the same coordinates, keep the point
    with the greatest capacity. Ties are resolved by the lowest database ID.
    """
    records = (
        db.query(CollectionPoint)
        .filter(
            CollectionPoint.active.is_(True),
            CollectionPoint.capacity_kg > 0,
        )
        .order_by(CollectionPoint.id.asc())
        .all()
    )

    eligible: list[tuple[CollectionPoint, float, float, float]] = []

    for point in records:
        latitude = _finite_number(point.latitude)
        longitude = _finite_number(point.longitude)
        capacity = _finite_number(point.capacity_kg)

        if latitude is None or longitude is None or capacity is None:
            continue

        if not (-90 <= latitude <= 90):
            continue

        if not (-180 <= longitude <= 180):
            continue

        if capacity <= 0:
            continue

        eligible.append((point, latitude, longitude, capacity))

    # The highest-capacity record wins when coordinates overlap.
    eligible.sort(key=lambda item: (-item[3], int(item[0].id)))

    distinct: dict[tuple[float, float], CollectionPoint] = {}

    for point, latitude, longitude, _capacity in eligible:
        location_key = (
            round(latitude, _COORDINATE_PRECISION),
            round(longitude, _COORDINATE_PRECISION),
        )
        distinct.setdefault(location_key, point)

    # Stable output order makes allocation reproducible.
    return sorted(distinct.values(), key=lambda point: int(point.id))


def build_schedule(
    db: Session,
    scope: str,
    forecast_ids: list[int],
    scheduled_date: datetime | None = None,
) -> list[dict]:
    """Allocate forecast quantities across eligible physical locations.

    This function prepares schedule records for the caller to persist.
    It does not commit database changes itself.

    Forecast quantities are allocated in chronological order. When a forecast
    exceeds the capacity of one location, it may be split across multiple
    locations. Assignments are balanced by job count and normalized allocated
    capacity, with deterministic tie-breaking.

    Geographic suitability cannot be guaranteed by this allocator because
    the current CollectionPoint model has no service-area field. If forecasts
    must only be assigned to locations within a particular service area, that
    constraint must be modeled and enforced separately.
    """
    normalized_scope = (scope or "").strip().lower()

    if not normalized_scope:
        raise ValueError("Scope is required")

    # Normalize explicitly supplied IDs and avoid duplicate-ID false failures.
    selected_ids = list(dict.fromkeys(int(item) for item in (forecast_ids or [])))

    query = db.query(Forecast).filter(
        Forecast.scope == normalized_scope
    )

    if selected_ids:
        selected_forecasts = (
            db.query(Forecast)
            .filter(Forecast.id.in_(selected_ids))
            .all()
        )

        forecasts_by_id = {
            int(forecast.id): forecast for forecast in selected_forecasts
        }

        missing_ids = [
            forecast_id
            for forecast_id in selected_ids
            if forecast_id not in forecasts_by_id
        ]

        if missing_ids:
            raise ValueError(
                f"Forecast IDs were not found: {missing_ids}"
            )

        wrong_scope = [
            forecast_id
            for forecast_id in selected_ids
            if (forecasts_by_id[forecast_id].scope or "").strip().lower()
            != normalized_scope
        ]

        if wrong_scope:
            raise ValueError(
                "All selected forecasts must belong to the requested scope"
            )

        query = query.filter(Forecast.id.in_(selected_ids))

    forecasts = (
        query
        .order_by(Forecast.target_date.asc(), Forecast.id.asc())
        .all()
    )

    if not forecasts:
        raise ValueError(
            "No matching forecasts found for this scope; generate a forecast first"
        )

    points = _get_distinct_collection_points(db)

    if not points:
        raise ValueError(
            "No active collection points with valid coordinates and positive "
            "capacity. Create or activate a valid collection point first."
        )

    requested = scheduled_date or datetime.now(timezone.utc)

    if requested.tzinfo is None:
        requested = requested.replace(tzinfo=timezone.utc)

    output: list[dict] = []

    assignment_count = {int(point.id): 0 for point in points}
    assigned_kg = {int(point.id): 0.0 for point in points}

    for forecast in forecasts:
        remaining = _finite_number(forecast.predicted_kg)

        if remaining is None:
            raise ValueError(
                f"Forecast {forecast.id} has an invalid predicted quantity"
            )

        # There is nothing to schedule for a zero or negative forecast.
        if remaining <= 0:
            continue

        while remaining > _REMAINING_EPSILON:
            capacities = {
                int(point.id): float(point.capacity_kg)
                for point in points
            }

            # Prefer a single location that can hold the remaining forecast.
            # If none can, split the amount into capacity-bounded allocations.
            fitting = [
                point
                for point in points
                if capacities[int(point.id)] >= remaining
            ]

            candidates = fitting if fitting else points

            point = min(
                candidates,
                key=lambda candidate: (
                    assignment_count[int(candidate.id)],
                    (
                        assigned_kg[int(candidate.id)]
                        / capacities[int(candidate.id)]
                    ),
                    # Among equally loaded fitting locations, avoid excess
                    # capacity while still respecting the capacity limit.
                    capacities[int(candidate.id)]
                    - min(remaining, capacities[int(candidate.id)]),
                    int(candidate.id),
                ),
            )

            point_id = int(point.id)
            capacity = capacities[point_id]
            raw_amount = min(remaining, capacity)

            # Round down to two decimal places so the allocated total cannot
            # exceed the forecast because of rounding.
            amount = math.floor(
                raw_amount * (10 ** _QUANTITY_PRECISION) + 1e-9
            ) / (10 ** _QUANTITY_PRECISION)

            if amount <= 0:
                # The remaining quantity is too small to represent in 0.01 kg.
                # Do not create a zero-quantity task or silently over-allocate.
                break

            priority = (
                "high"
                if amount >= capacity * 0.8
                else "normal"
            )

            output.append(
                {
                    "collection_point_id": point_id,
                    "forecast_id": int(forecast.id),
                    "scheduled_for": requested,
                    "planned_kg": round(amount, _QUANTITY_PRECISION),
                    "priority": priority,
                    "status": "planned",
                    "rationale": (
                        f"Allocated {amount:.2f} kg from forecast "
                        f"{forecast.id} to {point.name} "
                        f"(capacity {capacity:.2f} kg). "
                        "Assignments are balanced across distinct physical "
                        "locations and remain subject to operator confirmation."
                    ),
                }
            )

            assignment_count[point_id] += 1
            assigned_kg[point_id] += amount

            remaining = max(0.0, remaining - amount)

    if not output:
        raise ValueError(
            "No schedulable forecast quantities were found. Check forecast "
            "values and the 0.01 kg scheduling precision."
        )

    return output
