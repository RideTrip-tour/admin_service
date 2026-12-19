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
from app.views.profile import ProfileView
from app.views.references import (
    CityView,
    CountryView,
    LevelView,
    RegionView,
    StyleView,
)
from app.clients.auth import AuthClient
from app.clients.locations import LocationClient
from app.clients.profile import ProfileClient
from app.clients.references import ReferencesClient

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: Starlette):
    location_client = LocationClient()
    references_client = ReferencesClient()
    auth_client = AuthClient()
    profile_client = ProfileClient()
    try:
        yield {
            "location_client": location_client,
            "references_client": references_client,
            "auth_client": auth_client,
            "profile_client": profile_client,
        }
    finally:
        await location_client.close()
        await references_client.close()
        await auth_client.close()
        await profile_client.close()


async def reference_choices_middleware(request, call_next):
    """Load current reference options for admin forms and detail views."""
    request.state.reference_choices = {"styles": [], "levels": [], "level_ids": []}
    references = request.state.references_client

    try:
        if request.url.path.startswith("/admin/locations"):
            styles, levels = await asyncio.gather(
                references.get_style_choices(),
                references.get_level_choices(),
                return_exceptions=True,
            )
            request.state.reference_choices["styles"] = styles
            request.state.reference_choices["levels"] = levels
        elif request.url.path.startswith("/admin/profiles"):
            request.state.reference_choices["level_ids"] = (
                await references.get_level_id_choices()
            )
    except Exception as exc:
        logger.warning("Could not load reference: %s", exc)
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
    lifespan=lifespan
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
admin.add_view(ProfileView)
admin.mount_to(app)
