import json
from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.modules.logger import LOGGER
from app.modules.moderation import Moderator
from app.routers.moderate import router as moderate_router
from config import settings


@asynccontextmanager
async def lifespan(fastapi_app: FastAPI) -> AsyncIterator[None]:
    """Manage application-wide inference resources."""
    with ThreadPoolExecutor(max_workers=1) as executor:
        fastapi_app.state.moderator = Moderator(
            settings.MODEL_ARTIFACTS_DIR, settings.INFERENCE_THREADS, executor
        )
        LOGGER.info("Moderation model is ready")
        try:
            yield
        finally:
            del fastapi_app.state.moderator


fastapi_app = FastAPI(title="UGC Moderation API", lifespan=lifespan)
fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

http_routers: tuple[APIRouter, ...] = (moderate_router,)


@fastapi_app.get("/", include_in_schema=False)
async def redirect() -> RedirectResponse:
    """Redirect the root URL to the OpenAPI documentation."""
    return RedirectResponse(url="/docs")


@fastapi_app.get("/check-health", status_code=status.HTTP_204_NO_CONTENT)
async def health_check() -> None:
    """Report whether the moderation service is ready."""
    if getattr(fastapi_app.state, "moderator", None) is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Moderation model is not ready",
        )


@fastapi_app.exception_handler(RequestValidationError)
async def handle_validation_error(_: Request, exc: RequestValidationError) -> Response:
    """Return validation details without echoing the submitted values."""
    detail = [
        {key: error[key] for key in ("type", "loc", "msg")} for error in exc.errors()
    ]
    return Response(
        content=json.dumps({"detail": detail}),
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        media_type="application/json",
    )


for app_router in http_routers:
    fastapi_app.include_router(app_router)
