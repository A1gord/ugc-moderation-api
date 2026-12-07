from enum import StrEnum


class ModerationDecision(StrEnum):
    """Publication decisions supported by the moderation API."""

    ALLOW = "ALLOW"
    BLOCK = "BLOCK"


class ModerationCategory(StrEnum):
    """Categories returned by the moderation model."""

    TOXICITY = "toxicity"
