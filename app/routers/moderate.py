from fastapi import APIRouter, Request

from app.models.schemas.request import ModerateRequest
from app.models.schemas.response import ModerateResponse
from app.modules.moderation import Moderator
from app.routers.deps.base import log_router

router = log_router(APIRouter(tags=["moderation"]))


@router.post("/moderate", response_model=ModerateResponse)
async def moderate(payload: ModerateRequest, request: Request) -> ModerateResponse:
    """Return a binary moderation decision for one comment."""
    moderator: Moderator = request.app.state.moderator
    return await moderator.moderate(payload.text)
