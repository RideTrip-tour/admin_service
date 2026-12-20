from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from starlette.responses import JSONResponse

from app import main


def request_for(path: str, references):
    return SimpleNamespace(
        url=SimpleNamespace(path=path),
        state=SimpleNamespace(references_client=references),
    )


@pytest.mark.asyncio
async def test_reference_middleware_loads_location_choices_and_other_paths():
    references = SimpleNamespace(
        get_style_choices=AsyncMock(return_value=[("wood", "Wood")]),
        get_level_choices=AsyncMock(return_value=[("beginner", "Beginner")]),
        get_level_id_choices=AsyncMock(return_value=[(4, "Advanced")]),
    )
    request = request_for("/admin/locations/create", references)
    sentinel = object()

    async def call_next(_received):
        return sentinel

    assert await main.reference_choices_middleware(request, call_next) is sentinel
    assert request.state.reference_choices == {
        "styles": [("wood", "Wood")],
        "levels": [("beginner", "Beginner")],
        "level_ids": [],
    }
    references.get_style_choices.assert_awaited_once()
    references.get_level_choices.assert_awaited_once()

    profile_request = request_for("/admin/profiles/3/edit", references)
    await main.reference_choices_middleware(profile_request, call_next)
    assert profile_request.state.reference_choices == {
        "styles": [],
        "levels": [],
        "level_ids": [(4, "Advanced")],
    }

    other_request = request_for("/health", references)
    await main.reference_choices_middleware(other_request, call_next)
    assert other_request.state.reference_choices == {
        "styles": [],
        "levels": [],
        "level_ids": [],
    }


@pytest.mark.asyncio
async def test_reference_middleware_logs_http_errors_and_continues(caplog):
    references = SimpleNamespace(
        get_style_choices=AsyncMock(side_effect=httpx.ConnectError("offline")),
        get_level_choices=AsyncMock(return_value=[]),
        get_level_id_choices=AsyncMock(side_effect=httpx.ConnectError("offline")),
    )
    request = request_for("/admin/locations", references)
    response = JSONResponse({"continued": True})

    async def call_next(_request):
        return response

    assert await main.reference_choices_middleware(request, call_next) is response
    assert isinstance(request.state.reference_choices["styles"], httpx.ConnectError)
    assert request.state.reference_choices["levels"] == []
    assert "Could not load reference" not in caplog.text

    profile_request = request_for("/admin/profiles", references)
    await main.reference_choices_middleware(profile_request, call_next)
    assert profile_request.state.reference_choices["level_ids"] == []
    assert "Could not load reference" in caplog.text

