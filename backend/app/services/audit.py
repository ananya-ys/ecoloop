from sqlalchemy.orm import Session
from app.models import AuditLog, User

def audit(db: Session, action: str, entity_type: str, entity_id: int | str | None = None, user: User | None = None, details: dict | None = None):
    db.add(AuditLog(user_id=user.id if user else None, action=action, entity_type=entity_type, entity_id=str(entity_id) if entity_id is not None else None, details=details or {}))
