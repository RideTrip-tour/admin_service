from contextlib import asynccontextmanager
from typing import AsyncIterator

from internal_middleware import (
    build_request_id_middleware,
    build_user_context_middleware,
)
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette_admin import BaseAdmin

from app.config import settings
from app.views.locations import LocationView
from clients.locations import LocationClient


@asynccontextmanager
async def lifespan(app: Starlette) -> AsyncIterator[dict[str, LocationClient]]:
    """Create and close the shared gateway client with the application."""
    location_client = LocationClient()
    try:
        yield {"location_client": location_client}
    finally:
        await location_client.close()


async def healthcheck(_request):
    return JSONResponse({"status": "ok"})


if settings.local_disable_user_context_middleware and not settings.debug:
    raise RuntimeError(
        "LOCAL_DISABLE_USER_CONTEXT_MIDDLEWARE requires DEBUG=true and is only "
        "intended for local UI preview"
    )

middleware = [
    Middleware(
        BaseHTTPMiddleware,
        dispatch=build_request_id_middleware(),
    ),
]
if not settings.local_disable_user_context_middleware:
    middleware.append(
        Middleware(
            BaseHTTPMiddleware,
            dispatch=build_user_context_middleware(),
        )
    )

app = Starlette(
    debug=settings.debug,
    routes=[Route("/health", healthcheck, methods=["GET"])],
    middleware=middleware,
    lifespan=lifespan,
)

admin = BaseAdmin(
    title="Админ-панель",
    base_url="/admin",
    secret_key=settings.jwt_secret,
    debug=settings.debug,
)
admin.add_view(LocationView)
admin.mount_to(app)
