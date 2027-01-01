"""Private, account-scoped buyer preferences."""
from uuid import UUID

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base


class BuyerPreference(Base):
    __tablename__ = "buyer_preferences"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    constraints: Mapped[dict] = mapped_column(JSON, nullable=False)
