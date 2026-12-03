from app.services.routing import haversine_km

def rank_stakeholders(recovery, stakeholders, quantity_kg: float, origin: tuple[float,float] | None = None) -> list[dict]:
    matches=[]
    category=recovery.category.lower()
    for s in stakeholders:
        if not s.active: continue
        accepted={str(x).lower() for x in (s.accepted_categories or [])}
        if category not in accepted: continue
        if s.capacity_kg < quantity_kg: continue
        score=70.0; reasons=[f"Accepts {category}",f"Capacity {s.capacity_kg:.1f} kg covers {quantity_kg:.1f} kg"]
        if origin and s.latitude is not None and s.longitude is not None:
            distance=haversine_km(origin,(s.latitude,s.longitude))
            score += max(0, 30-min(30,distance))
            reasons.append(f"Approximate straight-line distance {distance:.1f} km; not a road route")
        else: reasons.append("Location unavailable; distance not scored")
        matches.append({"stakeholder":s,"score":round(min(100,score),2),"rationale":"; ".join(reasons)})
    return sorted(matches,key=lambda m:(-m["score"],m["stakeholder"].id))
