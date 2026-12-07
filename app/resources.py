from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass

import httpx

from app.modules.moderation import Moderator
from config import settings


@dataclass(frozen=True, slots=True)
class ApplicationResources:
    """Resources owned by one FastAPI application process."""

    moderator: Moderator


class _ApplicationResourcesContainer:
    """Store the resources currently bound to the application."""

    def __init__(self) -> None:
        self._resources: ApplicationResources | None = None

    def get(self) -> ApplicationResources:
        """Return the currently bound resources."""
        if self._resources is None:
            raise RuntimeError("Application resources are not initialized")
        return self._resources

    @contextmanager
    def bind(self, resources: ApplicationResources) -> Iterator[None]:
        """Bind resources for the duration of a context."""
        if self._resources is not None:
            raise RuntimeError("Application resources are already initialized")
        self._resources = resources
        try:
            yield
        finally:
            self._resources = None


_resources_container = _ApplicationResourcesContainer()


def get_application_resources() -> ApplicationResources:
    """Return resources owned by the running application."""
    return _resources_container.get()


def get_moderator() -> Moderator:
    """Return the model owned by the running application."""
    return get_application_resources().moderator


@contextmanager
def bind_application_resources(resources: ApplicationResources) -> Iterator[None]:
    """Bind application resources for the duration of a context."""
    with _resources_container.bind(resources):
        yield


@asynccontextmanager
async def create_application_resources() -> AsyncIterator[ApplicationResources]:
    """Initialize and bind application-wide resources."""
    async with httpx.AsyncClient(
        base_url=settings.TRITON_SERVER_URL, timeout=10.0
    ) as client:
        moderator = Moderator(settings.MODEL_ARTIFACTS_DIR, client)
        if not await moderator.is_ready():
            raise RuntimeError("Triton model is not ready")
        resources = ApplicationResources(moderator=moderator)
        with bind_application_resources(resources):
            yield resources
