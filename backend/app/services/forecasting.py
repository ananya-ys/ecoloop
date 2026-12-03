from collections import defaultdict
from datetime import datetime, timedelta, timezone
from statistics import mean
from sqlalchemy.orm import Session
from app.models import WasteRecord

MODEL_VERSION = "historical-mean-trend-baseline-0.1"

def make_forecast(db: Session, scope: str, horizon_days: int, category: str | None = None) -> list[dict]:
    query = db.query(WasteRecord).filter(WasteRecord.scope == scope)
    if category: query = query.filter(WasteRecord.category == category)
    records = query.order_by(WasteRecord.observed_at.asc()).all()
    if not records: raise ValueError("No historical waste records for this scope; add observations before forecasting")
    daily=defaultdict(float)
    for record in records: daily[record.observed_at.date()] += record.quantity_kg
    values=list(daily.values())
    baseline=mean(values)
    # Simple recent-vs-overall trend, bounded to avoid unstable extrapolation.
    recent=mean(values[-min(7, len(values)):])
    trend=max(-0.25, min(0.25, (recent-baseline)/baseline if baseline > 0 else 0.0))
    last_date=max(daily.keys())
    output=[]
    for day in range(1, horizon_days+1):
        predicted=max(0.0, baseline * (1 + trend * min(day, 7)/7))
        target=datetime.combine(last_date + timedelta(days=day), datetime.min.time(), tzinfo=timezone.utc)
        output.append({"scope":scope,"target_date":target,"predicted_kg":round(predicted, 2),"category":category,"model_version":MODEL_VERSION,"metadata_json":{"method":"daily historical mean with bounded recent trend","historical_days":len(values),"trend_factor":round(trend,4),"limitations":"Baseline only; validate against a time-based holdout before operational use."}})
    return output
