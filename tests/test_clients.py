from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest
from internal_middleware.context import request_id_var
from starlette.exceptions import HTTPException

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.clients.auth import AuthClient
from app.clients.base import BaseGatewayClient
from app.clients.locations import LocationClient
from app.clients.profile import ProfileClient
from app.clients.references import ReferencesClient


class Response:
    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


def bare_client(client_type):
    return object.__new__(client_type)


def install_request(client, response=None):
    request = AsyncMock(return_value=response or Response({"ok": True}))
    client._request_admin = request
    return request


@pytest.mark.asyncio
async def test_base_gateway_context_and_admin_request(monkeypatch):
    client = bare_client(BaseGatewayClient)
    client._build_user_context = lambda claims: f"context:{claims}"
    token = request_id_var.set("trace-123")
    try:
        assert client._get_request_id() == "trace-123"
    finally:
        request_id_var.reset(token)
    assert client._get_request_id()
    assert client._get_user_context() == "context:None"

    request = AsyncMock(return_value="response")
    client.request = request
    result = await client._request_admin(
        "PATCH", "/resource/4", params={"limit": 2}, json={"name": "x"}
    )
    assert result == "response"
    args = request.await_args.kwargs
    assert args["method"] == "PATCH"
    assert args["path"] == "/resource/4"
    assert args["request_id"]
    assert args["user_context"] == "context:None"
    assert args["params"] == {"limit": 2}
    assert args["json"] == {"name": "x"}


@pytest.mark.asyncio
async def test_auth_client_get_user_found_and_missing():
    client = bare_client(AuthClient)
    request = install_request(client, Response([{"id": 7}]))
    assert await client.get_users({"id": 7}) == [{"id": 7}]
    assert request.await_args.kwargs == {
        "method": "GET",
        "path": AuthClient.USERS_PATH,
        "params": {"id": 7},
    }
    assert await client.get_user(7) == {"id": 7}

    client._request_admin = AsyncMock(return_value=Response([]))
    with pytest.raises(HTTPException) as error:
        await client.get_user(404)
    assert error.value.status_code == 404


@pytest.mark.asyncio
async def test_auth_client_mutations():
    client = bare_client(AuthClient)
    request = install_request(client, Response({"id": 3}))
    assert await client.create_user({"email": "a@example.test"}) == {"id": 3}
    assert request.await_args.kwargs["method"] == "POST"
    assert request.await_args.kwargs["json"] == {"email": "a@example.test"}
    assert await client.update_user(3, {"is_active": False}) == {"id": 3}
    assert request.await_args.kwargs["path"] == f"{client.USERS_PATH}3"
    assert request.await_args.kwargs["method"] == "PATCH"
    assert await client.delete_user(3) is None
    assert request.await_args.kwargs["method"] == "DELETE"


@pytest.mark.asyncio
async def test_location_client_endpoints():
    client = bare_client(LocationClient)
    request = install_request(client, Response({"items": []}))
    assert await client.get_locations({"limit": 5}) == {"items": []}
    assert request.await_args.kwargs["path"] == client.LOCATIONS_PATH
    assert request.await_args.kwargs["params"] == {"limit": 5}
    assert await client.get_filters() == {"items": []}
    assert request.await_args.kwargs["path"] == f"{client.LOCATIONS_PATH}filters"
    assert await client.get_location(8) == {"items": []}
    assert request.await_args.kwargs["path"] == f"{client.LOCATIONS_PATH}8"
    assert await client.create_location({"name": "Lake"}) == {"items": []}
    assert request.await_args.kwargs["method"] == "POST"
    assert await client.update_location(8, {"name": "Sea"}) == {"items": []}
    assert request.await_args.kwargs["method"] == "PATCH"
    assert await client.delete_location(8) is None
    assert request.await_args.kwargs["method"] == "DELETE"


@pytest.mark.asyncio
async def test_profile_client_endpoints_and_find_fallbacks():
    client = bare_client(ProfileClient)
    request = install_request(client, Response({"id": 2}))
    assert await client.get_profile(2) == {"id": 2}
    assert request.await_args.kwargs["path"] == f"{client.PROFILES_PATH}2"
    assert await client.get_profile_by_user_id(9) == {"id": 2}
    assert request.await_args.kwargs["path"] == f"{client.PROFILES_PATH}by-user/9"
    assert await client.create_profile({"user_id": 9}) == {"id": 2}
    assert request.await_args.kwargs["method"] == "POST"
    assert await client.update_profile(2, {"first_name": "A"}) == {"id": 2}
    assert request.await_args.kwargs["method"] == "PATCH"
    assert await client.delete_profile(2) is None
    assert request.await_args.kwargs["method"] == "DELETE"

    missing = httpx.Response(404, request=httpx.Request("GET", "http://test"))
    client.get_profile = AsyncMock(
        side_effect=httpx.HTTPStatusError(
            "missing", request=missing.request, response=missing
        )
    )
    client.get_profile_by_user_id = AsyncMock(return_value={"id": 4})
    assert await client.find_profile(4) == {"id": 4}
    client.get_profile_by_user_id.assert_awaited_once_with(4)

    client.get_profile = AsyncMock(
        side_effect=httpx.HTTPStatusError(
            "missing", request=missing.request, response=missing
        )
    )
    client.get_profile_by_user_id = AsyncMock(
        side_effect=httpx.HTTPStatusError(
            "missing", request=missing.request, response=missing
        )
    )
    assert await client.find_profile(4) is None


@pytest.mark.asyncio
async def test_profile_client_propagates_non_404_errors():
    client = bare_client(ProfileClient)
    response = httpx.Response(500, request=httpx.Request("GET", "http://test"))
    error = httpx.HTTPStatusError("server", request=response.request, response=response)
    client.get_profile = AsyncMock(side_effect=error)
    with pytest.raises(httpx.HTTPStatusError):
        await client.find_profile(1)

    missing = httpx.Response(404, request=response.request)
    client.get_profile = AsyncMock(
        side_effect=httpx.HTTPStatusError(
            "missing", request=missing.request, response=missing
        )
    )
    client.get_profile_by_user_id = AsyncMock(side_effect=error)
    with pytest.raises(httpx.HTTPStatusError):
        await client.find_profile(1)


@pytest.mark.asyncio
async def test_reference_read_endpoints():
    client = bare_client(ReferencesClient)
    request = install_request(client, Response({"items": []}))
    for method, suffix in (
        ("get_styles", "/styles"),
        ("get_levels", "/levels"),
        ("get_cities", "/cities"),
        ("get_regions", "/regions"),
        ("get_countries", "/countries"),
        ("get_admin_cities", "/cities"),
    ):
        assert await getattr(client, method)({"limit": 3}) == {"items": []}
        assert (
            request.await_args.kwargs["path"]
            == f"{client.PUBLIC_REFERENCES_PATH}{suffix}"
            if method
            in {
                "get_styles",
                "get_levels",
                "get_cities",
                "get_regions",
                "get_countries",
            }
            else f"{client.REFERENCES_PATH}{suffix}"
        )
        assert request.await_args.kwargs["params"] == {"limit": 3}

    await client.get_cities_by_country("Canada", "Ottawa")
    assert (
        request.await_args.kwargs["path"]
        == f"{client.REFERENCES_PATH}/cities_by_country"
    )
    assert request.await_args.kwargs["params"] == {
        "country_name": "Canada",
        "city_name": "Ottawa",
    }
    await client.get_style_locations(3, {"limit": 2})
    assert (
        request.await_args.kwargs["path"]
        == f"{client.REFERENCES_PATH}/styles/3/locations"
    )
    await client.get_level_locations(4)
    assert (
        request.await_args.kwargs["path"]
        == f"{client.REFERENCES_PATH}/levels/4/locations"
    )
    assert request.await_args.kwargs["params"] is None


@pytest.mark.asyncio
async def test_reference_mutations_route_payloads():
    client = bare_client(ReferencesClient)
    request = install_request(client, Response({"id": 1}))
    for kind in ("style", "level", "country"):
        create = getattr(client, f"create_{kind}")
        update = getattr(client, f"update_{kind}")
        delete = getattr(client, f"delete_{kind}")
        assert await create("Name") == {"id": 1}
        assert request.await_args.kwargs["method"] == "POST"
        assert request.await_args.kwargs["json"] == {"name": "Name"}
        assert await update(6, "Renamed") == {"id": 1}
        assert request.await_args.kwargs["method"] == "PATCH"
        assert request.await_args.kwargs["json"] == {"name": "Renamed"}
        assert await delete(6) is None
        assert request.await_args.kwargs["method"] == "DELETE"
        plural = {"country": "countries"}.get(kind, f"{kind}s")
        assert request.await_args.kwargs["path"].endswith(f"/{plural}/6")

    for kind in ("region", "city"):
        create = getattr(client, f"create_{kind}")
        update = getattr(client, f"update_{kind}")
        delete = getattr(client, f"delete_{kind}")
        body = {"name": "Name", "parent_id": 2}
        assert await create(body) == {"id": 1}
        assert request.await_args.kwargs["json"] == body
        assert await update(6, body) == {"id": 1}
        assert request.await_args.kwargs["method"] == "PATCH"
        assert request.await_args.kwargs["json"] == body
        assert await delete(6) is None
        assert request.await_args.kwargs["method"] == "DELETE"


@pytest.mark.asyncio
async def test_reference_choice_pagination_and_empty_page():
    client = bare_client(ReferencesClient)
    first = [{"id": n, "name": f"name-{n}"} for n in range(100)]
    client.get_styles = AsyncMock(
        side_effect=[
            {"items": first, "total": 102},
            {
                "items": [{"id": 100, "name": "last"}, {"id": 101, "name": "end"}],
                "total": 102,
            },
        ]
    )
    choices = await client.get_style_choices()
    assert len(choices) == 102
    assert client.get_styles.await_args_list[1].args[0] == {"limit": 100, "offset": 100}

    client.get_levels = AsyncMock(
        return_value={"items": [{"id": 4, "name": "Pro"}], "total": 1}
    )
    assert await client.get_level_choices() == [("Pro", "Pro")]
    assert await client.get_level_id_choices() == [(4, "Pro")]

    client.get_levels = AsyncMock(return_value={})
    assert await client._get_choices("levels") == []
    assert client.get_levels.await_count == 1

    with pytest.raises(KeyError):
        await client._get_choices("unknown")
