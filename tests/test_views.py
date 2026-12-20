from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from starlette.exceptions import HTTPException

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.utils.make_field import make_field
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


def request_with(**clients):
    return SimpleNamespace(state=SimpleNamespace(**clients))


def bare_view(view_type):
    return object.__new__(view_type)


def mock_methods(**methods):
    return SimpleNamespace(
        **{name: AsyncMock(return_value=value) for name, value in methods.items()}
    )


@pytest.mark.asyncio
async def test_auth_view_search_pagination_and_crud():
    users = [{"id": n, "email": f"{n}@example.test"} for n in range(5)]
    client = mock_methods(
        get_users=users,
        get_user={"id": 3},
        create_user={"id": 5},
        update_user={"id": 3},
        delete_user=None,
    )
    request = request_with(auth_client=client)
    view = bare_view(AuthView)
    assert AuthView._query_params(None) == {}
    assert AuthView._query_params("  12  ") == {"id": 12}
    assert AuthView._query_params("  a@example.test  ") == {"email": "a@example.test"}
    assert await view.find_all(request, skip=-3, limit=200, query="8") == users[:5]
    assert client.get_users.await_args.args == ({"id": 8},)
    assert await view.find_all(request, skip=2, limit=2) == users[2:4]
    assert await view.count(request, "name") == 5
    assert await view.find_by_pk(request, "3") == {"id": 3}
    assert await view.find_by_pks(request, [1, "2"]) == [{"id": 3}, {"id": 3}]
    assert await view.get_pk_value(request, {"id": 3}) == 3
    assert await view.create(
        request, {"email": "x", "password": "secret", "ignored": 2}
    ) == {"id": 5}
    assert client.create_user.await_args.args == ({"email": "x", "password": "secret"},)
    await view.edit(
        request, "3", {"email": "new", "password": "ignored", "is_active": False}
    )
    assert client.update_user.await_args.args == (
        3,
        {"email": "new", "is_active": False},
    )
    assert await view.delete(request, ["1", 2]) == 2
    assert client.delete_user.await_args_list[0].args == (1,)
    assert client.delete_user.await_args_list[1].args == (2,)


@pytest.mark.asyncio
async def test_location_view_listing_crud_and_pk_methods():
    page = {"items": [{"id": 1}], "total": 14}
    client = mock_methods(
        get_locations=page,
        get_location={"id": 1},
        create_location={"id": 2},
        update_location={"id": 1},
        delete_location=None,
    )
    request = request_with(location_client=client)
    view = bare_view(LocationView)
    assert await view.find_all(request) == page["items"]
    assert client.get_locations.await_args.args == ({"limit": 20, "offset": 0},)
    assert await view.find_all(request, skip=-2, limit=500, q="lake") == page["items"]
    assert client.get_locations.await_args.args == (
        {"limit": 100, "offset": 0, "search": "lake"},
    )
    assert await view.find_all(request, limit=0, q="") == page["items"]
    assert client.get_locations.await_args.args == ({"limit": 1, "offset": 0},)
    assert await view.count(request, "beach") == 14
    assert client.get_locations.await_args.args == (
        {"limit": 1, "offset": 0, "search": "beach"},
    )
    assert await view.find_by_pk(request, "1") == {"id": 1}
    assert await view.find_by_pks(request, [1, "2"]) == [{"id": 1}, {"id": 1}]
    assert await view.get_pk_value(request, {"id": 1}) == 1
    assert await view.create(request, {"name": "Lake"}) == {"id": 2}
    assert await view.edit(request, "1", {"name": "New"}) == {"id": 1}
    assert client.update_location.await_args.args == (1, {"name": "New"})
    assert await view.delete(request, [1, "2"]) == 2


@pytest.mark.asyncio
async def test_profile_view_numeric_search_create_edit_and_delete():
    profile = {"id": 6, "user_id": 4}
    client = mock_methods(
        find_profile=profile,
        get_profile=profile,
        create_profile=profile,
        update_profile=profile,
        delete_profile=None,
    )
    request = request_with(profile_client=client)
    view = bare_view(ProfileView)
    assert ProfileView._profile_data({"first_name": "A", "role": "ignored"}) == {
        "first_name": "A"
    }
    assert await view._search_profile(request, "  4 ") == profile
    assert client.find_profile.await_args.args == (4,)
    assert await view._search_profile(request, "abc") is None
    assert await view._search_profile(request, None) is None
    assert await view.find_all(request, query="4") == [profile]
    assert await view.find_all(request, skip=1, query="4") == []
    assert await view.find_all(request, limit=0, query="4") == []
    assert await view.count(request, query="n/a") == 0
    assert await view.count(request, query="4") == 1
    assert await view.find_by_pk(request, "6") == profile
    assert await view.find_by_pks(request, [6, "7"]) == [profile, profile]
    assert await view.get_pk_value(request, profile) == 6
    data = {"user_id": 4, "first_name": "A", "role": "admin"}
    assert await view.create(request, data) == profile
    assert client.create_profile.await_args.args == ({"user_id": 4, "first_name": "A"},)
    await view.edit(request, "6", {"last_name": "B", "role": "ignored"})
    assert client.update_profile.await_args.args == (6, {"last_name": "B"})
    assert await view.delete(request, [6, "7"]) == 2


@pytest.mark.asyncio
async def test_reference_view_list_count_lookup_and_not_found():
    client = mock_methods(
        get_styles={"items": [{"id": 2, "name": "Modern"}], "total": 9}
    )
    request = request_with(references_client=client)
    view = bare_view(StyleView)
    assert view._list_params() == {"limit": 20, "offset": 0}
    assert view._list_params(-4, 0, "ab") == {"limit": 1, "offset": 0}
    assert view._list_params(5, 500, "abc") == {
        "limit": 100,
        "offset": 5,
        "name": "abc",
    }
    assert await view.find_all(request) == [{"id": 2, "name": "Modern"}]
    assert client.get_styles.await_args.args == ({"limit": 20, "offset": 0},)
    assert await view.count(request, "xy") == 9
    assert client.get_styles.await_args.args == ({"limit": 1, "offset": 0},)
    assert await view.find_by_pk(request, "2") == {"id": 2, "name": "Modern"}
    assert await view.find_by_pks(request, [2, 3]) == [
        {"id": 2, "name": "Modern"},
        {"id": 2, "name": "Modern"},
    ]
    assert await view.get_pk_value(request, {"id": 2}) == 2

    client.get_styles.return_value = {"items": [], "total": 0}
    with pytest.raises(HTTPException) as error:
        await view.find_by_pk(request, 404)
    assert error.value.status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize(
    (
        "view_type",
        "method",
        "create_method",
        "update_method",
        "delete_method",
        "data",
        "edit_data",
        "expected_update",
    ),
    [
        (
            StyleView,
            "get_styles",
            "create_style",
            "update_style",
            "delete_style",
            {"name": "S"},
            {"name": "T"},
            "T",
        ),
        (
            LevelView,
            "get_levels",
            "create_level",
            "update_level",
            "delete_level",
            {"name": "L"},
            {"name": "M"},
            "M",
        ),
        (
            CountryView,
            "get_countries",
            "create_country",
            "update_country",
            "delete_country",
            {"name": "C"},
            {"name": "D"},
            "D",
        ),
        (
            RegionView,
            "get_regions",
            "create_region",
            "update_region",
            "delete_region",
            {"name": "R", "country_id": 2, "border": {}},
            {"name": "Renamed", "country_id": 8},
            {"name": "Renamed"},
        ),
        (
            CityView,
            "get_admin_cities",
            "create_city",
            "update_city",
            "delete_city",
            {"name": "City", "region_id": 3, "latitude": 1.0},
            {"name": "Renamed", "region_id": 9},
            {"name": "Renamed"},
        ),
    ],
)
async def test_reference_resource_views(
    view_type,
    method,
    create_method,
    update_method,
    delete_method,
    data,
    edit_data,
    expected_update,
):
    methods = {
        method: {"items": [{"id": 1, "name": "Original"}], "total": 1},
        create_method: {"id": 2},
        update_method: {"id": 1},
        delete_method: None,
    }
    client = mock_methods(**methods)
    request = request_with(references_client=client)
    view = bare_view(view_type)
    assert await view.create(request, data) == {"id": 2}
    assert getattr(client, create_method).await_args.args[0] == (
        data if view_type in (RegionView, CityView) else data["name"]
    )
    assert await view.edit(request, "1", edit_data) == {"id": 1}
    assert getattr(client, update_method).await_args.args == (1, expected_update)
    assert await view.delete(request, [1, "2"]) == 2
    delete_mock = getattr(client, delete_method)
    assert delete_mock.await_args_list[0].args == (1,)
    assert delete_mock.await_args_list[1].args == (2,)


@pytest.mark.asyncio
async def test_make_field_default_getter():
    field = make_field(type(StyleView.fields[0]), "name", label="Name")
    request = object()
    assert field.getter(request, {"name": "value"}) == "value"
    assert field.getter(request, {}) is None
