import asyncio
import logging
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
from app.views.auth import AuthView
from app.views.locations import LocationView
from app.views.references import (
    CityView,
    CountryView,
    LevelView,
    RegionView,
    StyleView,
)
from clients.auth import AuthClient
from clients.locations import LocationClient
from clients.references import ReferencesClient

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: Starlette) -> AsyncIterator[dict[str, object]]:
    """Create and close shared gateway clients with the application."""
    location_client = LocationClient()
    references_client = ReferencesClient()
    auth_client = AuthClient()
    try:
        yield {
            "location_client": location_client,
            "references_client": references_client,
            "auth_client": auth_client,
        }
    finally:
        await location_client.close()
        await references_client.close()
        await auth_client.close()


async def reference_choices_middleware(request, call_next):
    """Load select options for the location admin form, using client-side TTL cache."""
    request.state.reference_choices = {"styles": [], "levels": []}
    if request.url.path == "/admin/locations" or request.url.path.startswith(
        "/admin/locations/"
    ):
        references = request.state.references_client
        styles, levels = await asyncio.gather(
            references.get_style_choices(),
            references.get_level_choices(),
            return_exceptions=True,
        )
        if isinstance(styles, Exception):
            logger.warning("Could not load style choices: %s", styles)
        else:
            request.state.reference_choices["styles"] = styles
        if isinstance(levels, Exception):
            logger.warning("Could not load level choices: %s", levels)
        else:
            request.state.reference_choices["levels"] = levels
    return await call_next(request)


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
    Middleware(
        BaseHTTPMiddleware,
        dispatch=reference_choices_middleware,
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
admin.add_view(StyleView)
admin.add_view(LevelView)
admin.add_view(CountryView)
admin.add_view(RegionView)
admin.add_view(CityView)
admin.add_view(AuthView)
admin.mount_to(app)
