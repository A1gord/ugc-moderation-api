from enum import Enum


class EnumBase(str, Enum):
    @classmethod
    def list(cls):
        return [c.value for c in cls]

    def __str__(self) -> str:
        return self.value


class ModerationDecision(EnumBase):
    """Publication decisions supported by the moderation API."""

    ALLOW = "ALLOW"
    BLOCK = "BLOCK"


class ModerationCategory(EnumBase):
    """Categories returned by the moderation model."""

    TOXICITY = "toxicity"
