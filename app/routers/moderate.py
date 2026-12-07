from fastapi import APIRouter

from app.models.db.orm import ModerateRequestDB, ModerateResponseDB
from app.models.schemas.request import ModerateRequest
from app.models.schemas.response import ModerateResponse
from app.resources import get_moderator
from app.routers.deps.base import log_router

router = log_router(APIRouter(tags=["moderation"]))


@router.post("/moderate", response_model=ModerateResponse)
async def moderate(request: ModerateRequest) -> ModerateResponse:
    """Return a binary moderation decision for one comment."""
    db_request = await ModerateRequestDB(text=request.text).save()
    response = await get_moderator().moderate(request.text)
    await ModerateResponseDB(
        request=db_request, **response.model_dump(mode="json")
    ).save()
    return response
