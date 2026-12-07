from pydantic import BaseModel, Field

from app.models.enum import ModerationCategory, ModerationDecision


class ModerateResponse(BaseModel):
    """Moderation decision and calibrated probability of the chosen class."""

    decision: ModerationDecision
    categories: list[ModerationCategory]
    confidence: float = Field(
        ..., ge=0, le=1, description="Calibrated probability of the predicted class"
    )
