import time
from collections.abc import Awaitable, Callable
from functools import wraps
from typing import Any

from fastapi import APIRouter

from app.modules.logger import LOGGER


def log_router(router: APIRouter) -> APIRouter:
    """Log the execution time of the router's async endpoints."""

    add_api_route = router.add_api_route

    def logged_api_route(
        path: str,
        endpoint: Callable[..., Awaitable[Any]],
        *args: Any,
        **kwargs: Any,
    ) -> None:
        @wraps(endpoint)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            try:
                return await endpoint(*args, **kwargs)
            finally:
                LOGGER.debug(
                    f"{endpoint.__name__} response time: "
                    f"{time.perf_counter() - start:.3f}s"
                )

        add_api_route(path, wrapper, *args, **kwargs)

    router.add_api_route = logged_api_route
    return router
