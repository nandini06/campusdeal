from datetime import UTC
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.buyer import BuyerPreference
from backend.models.user import User
from contracts.schemas import BuyerConstraints


def get_constraints(db: Session, user_id: UUID) -> BuyerConstraints | None:
    row = db.get(BuyerPreference, user_id)
    return BuyerConstraints.model_validate(row.constraints) if row else None


def save_constraints(db: Session, user_id: UUID, data: BuyerConstraints) -> BuyerConstraints:
    # Serialize first writes and updates even when no preferences row exists yet.
    db.execute(select(User.id).where(User.id == user_id).with_for_update()).scalar_one()
    row = db.get(BuyerPreference, user_id)
    data = data.model_copy(update={"availability": [
        window.model_copy(update={"start": window.start.astimezone(UTC),
                                  "end": window.end.astimezone(UTC)})
        for window in data.availability
    ]})
    payload = data.model_dump(mode="json")
    if row is None:
        db.add(BuyerPreference(user_id=user_id, constraints=payload))
    else:
        row.constraints = payload
    db.commit()
    return data
