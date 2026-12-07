from pydantic import BaseModel, ConfigDict, Field, field_validator


class ModerateRequest(BaseModel):
    """Input comment for binary toxicity moderation."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(
        ...,
        strict=True,
        min_length=1,
        max_length=4096,
        description="Comment text to moderate",
    )

    @field_validator("text")
    @classmethod
    def validate_text(cls, text: str) -> str:
        """Reject comments that contain only whitespace."""
        if not text.strip():
            raise ValueError("Text must contain a non-whitespace character")
        return text
