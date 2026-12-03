"""Road-routing utilities for ECO-LOOP."""

import math

import httpx

from app.core.config import settings


EARTH_RADIUS_KM = 6371.0


def _validate_coordinate(latitude: float, longitude: float) -> tuple[float, float]:
    """Validate and normalize a latitude/longitude pair."""
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Coordinates must be numeric.") from exc

    if not math.isfinite(lat) or not math.isfinite(lon):
        raise ValueError("Coordinates must be finite numbers.")

    if not -90 <= lat <= 90:
        raise ValueError(f"Invalid latitude: {lat}.")

    if not -180 <= lon <= 180:
        raise ValueError(f"Invalid longitude: {lon}.")

    return lat, lon


def haversine_km(
    a: tuple[float, float],
    b: tuple[float, float],
) -> float:
    """Calculate straight-line distance in km between two (lat, lon) points."""
    lat1, lon1 = _validate_coordinate(*a)
    lat2, lon2 = _validate_coordinate(*b)

    lat1, lon1, lat2, lon2 = map(
        math.radians,
        (lat1, lon1, lat2, lon2),
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    h = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    # Floating-point rounding can otherwise make h slightly exceed 1.
    h = max(0.0, min(1.0, h))

    return EARTH_RADIUS_KM * 2 * math.asin(math.sqrt(h))


def nearest_neighbour(
    start: tuple[float, float],
    points: list[dict],
) -> list[dict]:
    """Build a deterministic nearest-neighbour stop order.

    This is a straight-line-distance heuristic, not an optimal road route.
    Each point must contain id, latitude, longitude, and name where available.
    """
    start = _validate_coordinate(*start)

    remaining = []

    for point in points:
        if "id" not in point:
            raise ValueError("Every route stop must have an ID.")

        latitude, longitude = _validate_coordinate(
            point["latitude"],
            point["longitude"],
        )

        normalized = {
            **point,
            "latitude": latitude,
            "longitude": longitude,
        }

        remaining.append(normalized)

    # Duplicate IDs can cause the same scheduled physical stop to appear
    # more than once. Keep the first occurrence deterministically.
    unique_by_id = {}

    for point in remaining:
        unique_by_id.setdefault(point["id"], point)

    remaining = list(unique_by_id.values())

    ordered = []
    current = start

    while remaining:
        chosen = min(
            remaining,
            key=lambda point: (
                haversine_km(
                    current,
                    (point["latitude"], point["longitude"]),
                ),
                str(point["id"]),
            ),
        )

        ordered.append(chosen)
        remaining.remove(chosen)

        current = (chosen["latitude"], chosen["longitude"])

    return ordered


async def osrm_route(
    coordinates: list[tuple[float, float]],
) -> dict:
    """Fetch road distance, travel time, and GeoJSON geometry from OSRM.

    Args:
        coordinates: Ordered coordinates as (latitude, longitude).

    Returns:
        A dictionary containing distance_km, duration_minutes, provider,
        geometry, and an optional error message.

        Geometry is a GeoJSON LineString whose coordinate order is
        [longitude, latitude], as specified by OSRM.

        If routing fails, the returned metrics and geometry are None.
        Callers must display this as a routing failure, not as a successful
        route with zero distance.
    """
    if len(coordinates) < 2:
        return {
            "distance_km": None,
            "duration_minutes": None,
            "provider": "unavailable",
            "geometry": None,
            "error": "At least two coordinates are required for road routing.",
        }

    try:
        validated_coordinates = [
            _validate_coordinate(latitude, longitude)
            for latitude, longitude in coordinates
        ]

        # OSRM requires longitude,latitude order in the URL.
        coords = ";".join(
            f"{longitude},{latitude}"
            for latitude, longitude in validated_coordinates
        )

        base_url = settings.osrm_base_url.rstrip("/")
        url = f"{base_url}/route/v1/driving/{coords}"

        async with httpx.AsyncClient(
            timeout=settings.route_timeout_seconds
        ) as client:
            response = await client.get(
                url,
                params={
                    "overview": "full",
                    "geometries": "geojson",
                    "steps": "false",
                },
            )
            response.raise_for_status()
            payload = response.json()

        routes = payload.get("routes")

        if payload.get("code") != "Ok" or not isinstance(routes, list) or not routes:
            raise ValueError(
                f"OSRM returned no valid route: {payload.get('code', 'unknown error')}."
            )

        route = routes[0]

        distance_m = float(route["distance"])
        duration_s = float(route["duration"])

        if (
            not math.isfinite(distance_m)
            or not math.isfinite(duration_s)
            or distance_m < 0
            or duration_s < 0
        ):
            raise ValueError("OSRM returned invalid distance or duration.")

        geometry = route.get("geometry")

        if not isinstance(geometry, dict):
            raise ValueError("OSRM did not return route geometry.")

        if geometry.get("type") != "LineString":
            raise ValueError("OSRM returned an unexpected geometry type.")

        geometry_coordinates = geometry.get("coordinates")

        if (
            not isinstance(geometry_coordinates, list)
            or len(geometry_coordinates) < 2
        ):
            raise ValueError("OSRM returned incomplete route geometry.")

        # Validate the GeoJSON coordinates. GeoJSON uses [lon, lat].
        normalized_geometry_coordinates = []

        for coordinate in geometry_coordinates:
            if not isinstance(coordinate, (list, tuple)) or len(coordinate) < 2:
                raise ValueError("OSRM returned an invalid geometry coordinate.")

            longitude, latitude = _validate_coordinate(
                coordinate[1],
                coordinate[0],
            )

            normalized_geometry_coordinates.append(
                [longitude, latitude]
            )

        normalized_geometry = {
            **geometry,
            "type": "LineString",
            "coordinates": normalized_geometry_coordinates,
        }

        return {
            "distance_km": round(distance_m / 1000, 3),
            "duration_minutes": round(duration_s / 60, 2),
            "provider": "osrm",
            "geometry": normalized_geometry,
        }

    except (
        httpx.HTTPError,
        KeyError,
        TypeError,
        ValueError,
        IndexError,
    ) as exc:
        # Keep failures explicit. Do not fabricate road distance, duration,
        # or geometry when the provider is unavailable.
        return {
            "distance_km": None,
            "duration_minutes": None,
            "provider": "nearest-neighbour-fallback",
            "geometry": None,
            "error": str(exc),
        }


def candidate_orders(
    start: tuple[float, float],
    points: list[dict],
) -> list[list[dict]]:
    """Return deterministic stop-order candidates for evaluation.

    The nearest-neighbour order and its reverse are candidates, not proof
    of a globally optimal route. Their road metrics should be evaluated
    using OSRM before selecting a winner.
    """
    start = _validate_coordinate(*start)

    if not points:
        return []

    first = nearest_neighbour(start, points)
    candidates = [first]

    reverse = list(reversed(first))

    first_ids = [point["id"] for point in first]
    reverse_ids = [point["id"] for point in reverse]

    if reverse_ids != first_ids:
        candidates.append(reverse)

    return candidates
