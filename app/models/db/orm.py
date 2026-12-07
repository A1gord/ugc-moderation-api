from datetime import UTC, datetime
from uuid import UUID, uuid4

import ormar
import sqlalchemy
from ormar import DatabaseConnection
from pydantic import field_validator

from app.models.enum import ModerationCategory
from config import settings

base_ormar_config = ormar.OrmarConfig(
    database=DatabaseConnection(
        settings.DATABASE_URL.get_secret_value(),
        pool_pre_ping=True,
        pool_recycle=3000,
        hide_parameters=True,
    ),
    metadata=sqlalchemy.MetaData(),
)


class ModerateRequestDB(ormar.Model):
    """Stored moderation input."""

    ormar_config = base_ormar_config.copy(tablename="moderation_request")

    uuid: UUID = ormar.UUID(as_uuid=True, primary_key=True, default=uuid4)
    text: str = ormar.Text()
    created_at: datetime = ormar.DateTime(
        timezone=True, nullable=False, default=lambda: datetime.now(UTC)
    )


class ModerateResponseDB(ormar.Model):
    """Stored moderation decision linked to its request."""

    ormar_config = base_ormar_config.copy(tablename="moderation_response")

    uuid: UUID = ormar.UUID(as_uuid=True, primary_key=True, default=uuid4)
    decision: str = ormar.String(max_length=5)
    categories: list[ModerationCategory] = ormar.JSON()
    confidence: float = ormar.Float()
    request: ModerateRequestDB = ormar.ForeignKey(
        ModerateRequestDB, nullable=False, unique=True
    )
    created_at: datetime = ormar.DateTime(
        timezone=True, nullable=False, default=lambda: datetime.now(UTC)
    )
