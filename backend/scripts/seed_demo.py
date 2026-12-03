"""Seed a reproducible, additive synthetic dataset for local testing.

Run: docker compose exec api python -m scripts.seed_demo

The seed never truncates data. Existing demo rows are identified by the
source marker `synthetic_seed` and are not duplicated on repeated runs.
All locations, organizations, and quantities in this file are illustrative.
"""

from datetime import datetime, timedelta, timezone
import math
import random

from app.db import Base, SessionLocal, engine
from app.models import CollectionPoint, Stakeholder, WasteRecord

SEED = 20261021
randomizer = random.Random(SEED)
Base.metadata.create_all(bind=engine)

POINTS = [
    ("Central Ward Depot", 12.9716, 77.5946, 300.0, 15),
    ("Indiranagar Collection Hub", 12.9784, 77.6408, 220.0, 12),
    ("Koramangala Recovery Point", 12.9352, 77.6245, 250.0, 14),
    ("Whitefield Transfer Point", 12.9698, 77.7500, 450.0, 20),
    ("Yelahanka Collection Hub", 13.1007, 77.5963, 350.0, 18),
    ("Jayanagar Ward Depot", 12.9250, 77.5838, 200.0, 12),
    ("Hebbal Collection Point", 13.0358, 77.5970, 275.0, 15),
    ("Electronic City Transfer Point", 12.8452, 77.6602, 500.0, 22),
]

PARTNERS = [
    ("GreenLoop Paper Recovery", "recycler", ["paper", "cardboard"], 1800.0, 12.980, 77.600),
    ("Bengaluru Cardboard Aggregator", "recycler", ["cardboard", "paper"], 1200.0, 12.955, 77.615),
    ("PET Cycle Materials", "recycler", ["plastic"], 950.0, 12.910, 77.610),
    ("Polymer Recovery Cooperative", "recycler", ["plastic"], 700.0, 12.890, 77.645),
    ("GlassBack Processing Unit", "recycler", ["glass"], 1100.0, 12.965, 77.680),
    ("MetalLoop Scrap Recovery", "recycler", ["metal"], 1600.0, 12.940, 77.570),
    ("Circular Materials Exchange", "resource_user", ["paper", "cardboard", "plastic"], 800.0, 12.990, 77.630),
    ("Residual Waste Transfer Facility", "processor", ["trash"], 400.0, 12.920, 77.650),
    ("Packaging Reuse Collective", "resource_user", ["cardboard"], 500.0, 12.975, 77.620),
    ("Community Recycling Network", "aggregator", ["paper", "plastic", "metal"], 650.0, 13.010, 77.585),
    ("Glass Resource Partners", "resource_user", ["glass"], 550.0, 12.900, 77.600),
    ("Mixed Materials Sorting Centre", "processor", ["paper", "cardboard", "plastic", "glass", "metal"], 2000.0, 12.950, 77.700),
]

SCOPES = ["north", "south", "central", "east", "west", "whitefield"]
CATEGORIES = ["paper", "cardboard", "plastic", "glass", "metal", "organic", "trash"]
BASE_KG = {"paper": 18, "cardboard": 26, "plastic": 22, "glass": 9, "metal": 8, "organic": 28, "trash": 34}
SCOPE_MULTIPLIER = {
    "north": 1.00,
    "south": 1.12,
    "central": 1.25,
    "east": 1.18,
    "west": 0.92,
    "whitefield": 1.30,
}


def seed() -> None:
    db = SessionLocal()
    try:
        existing_point_names = {name for (name,) in db.query(CollectionPoint.name).all()}
        new_points = [
            CollectionPoint(
                name=name,
                latitude=latitude,
                longitude=longitude,
                capacity_kg=capacity,
                service_minutes=service_minutes,
                active=True,
            )
            for name, latitude, longitude, capacity, service_minutes in POINTS
            if name not in existing_point_names
        ]
        db.add_all(new_points)
        db.flush()
        print(f"Collection points added: {len(new_points)}; preserved existing points.")

        existing_partner_names = {name for (name,) in db.query(Stakeholder.name).all()}
        new_partners = [
            Stakeholder(
                name=name,
                stakeholder_type=kind,
                accepted_categories=categories,
                capacity_kg=capacity,
                latitude=latitude,
                longitude=longitude,
                active=True,
            )
            for name, kind, categories, capacity, latitude, longitude in PARTNERS
            if name not in existing_partner_names
        ]
        db.add_all(new_partners)
        db.flush()
        print(f"Stakeholders added: {len(new_partners)}; preserved existing stakeholders.")

        # Track dates by scope/category so this script can add newly introduced
        # categories to an already-seeded database without duplicating prior rows.
        seeded_rows = (
            db.query(WasteRecord.scope, WasteRecord.category, WasteRecord.observed_at)
            .filter(WasteRecord.source == "synthetic_seed")
            .all()
        )
        existing_dates: dict[tuple[str, str], set] = {}
        for scope, category, observed_at in seeded_rows:
            existing_dates.setdefault((scope, category), set()).add(observed_at.date())

        now = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        records = []
        # 90 days * 6 scopes * 7 supported waste categories = 3,780 observations.
        for day_offset in range(89, -1, -1):
            day = now - timedelta(days=day_offset)
            weekday_factor = 1.12 if day.weekday() in (4, 5) else (0.88 if day.weekday() == 6 else 1.0)
            seasonal_factor = 1.0 + 0.08 * math.sin(day_offset / 8.0)
            for scope in SCOPES:
                for category_index, category in enumerate(CATEGORIES):
                    if day.date() in existing_dates.get((scope, category), set()):
                        continue
                    noise = randomizer.uniform(0.82, 1.20)
                    kg = BASE_KG[category] * SCOPE_MULTIPLIER[scope] * weekday_factor * seasonal_factor * noise
                    records.append(
                        WasteRecord(
                            scope=scope,
                            category=category,
                            quantity_kg=round(kg, 2),
                            source="synthetic_seed",
                            observed_at=day + timedelta(hours=8 + category_index % 4),
                        )
                    )
                    existing_dates.setdefault((scope, category), set()).add(day.date())
        if records:
            db.add_all(records)
            db.flush()
            print(f"Synthetic waste observations added: {len(records)}.")
        else:
            print("Synthetic waste history already complete; no duplicate observations added.")

        db.commit()
        print("Seed completed successfully. No existing rows were deleted or overwritten.")
        print("DATA NOTICE: synthetic observations, collection sites, and partner names are for demonstration only.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
