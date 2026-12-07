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
