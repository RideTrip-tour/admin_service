from __future__ import annotations

import time
from typing import Any

from clients.base import BaseGatewayClient
from app.config import settings

class ReferencesClient(BaseGatewayClient):
    """Proxy for locations-service reference list and admin endpoints."""

    REFERENCES_PATH = "/api/admin/locations/references"
    PUBLIC_REFERENCES_PATH = "/api/locations/references"
    PAGE_SIZE = 100
    CACHE_TTL_SECONDS = 60

    def __init__(self) -> None:
        super().__init__(
            base_url=settings.locations
        )
        self._choices_cache: dict[str, tuple[float, list[tuple[str, str]]]] = {}

    async def _get_list(
        self, path: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        response = await self._request_admin(method="GET", path=path, params=params)
        return response.json()

    async def _post(self, path: str, data: dict[str, Any]) -> dict[str, Any]:
        response = await self._request_admin(method="POST", path=path, json=data)
        return response.json()

    async def _patch(self, path: str, data: dict[str, Any]) -> dict[str, Any]:
        response = await self._request_admin(method="PATCH", path=path, json=data)
        return response.json()

    async def _delete(self, path: str) -> None:
        await self._request_admin(method="DELETE", path=path)

    async def get_styles(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self._get_list(f"{self.PUBLIC_REFERENCES_PATH}/styles", params)

    async def get_levels(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self._get_list(f"{self.PUBLIC_REFERENCES_PATH}/levels", params)

    async def get_cities(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self._get_list(f"{self.PUBLIC_REFERENCES_PATH}/cities", params)

    async def get_regions(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self._get_list(f"{self.PUBLIC_REFERENCES_PATH}/regions", params)

    async def get_countries(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self._get_list(f"{self.PUBLIC_REFERENCES_PATH}/countries", params)

    async def _get_choices(self, kind: str) -> list[tuple[str, str]]:
        cached = self._choices_cache.get(kind)
        now = time.monotonic()
        if cached is not None and now - cached[0] < self.CACHE_TTL_SECONDS:
            return cached[1]

        list_method = {"styles": self.get_styles, "levels": self.get_levels}[kind]
        choices: list[tuple[str, str]] = []
        offset = 0
        while True:
            page = await list_method({"limit": self.PAGE_SIZE, "offset": offset})
            items = page.get("items", [])
            choices.extend((item["name"], item["name"]) for item in items)
            offset += len(items)
            if len(items) < self.PAGE_SIZE or offset >= page.get("total", offset):
                break

        self._choices_cache[kind] = (now, choices)
        return choices

    async def get_style_choices(self) -> list[tuple[str, str]]:
        return await self._get_choices("styles")

    async def get_level_choices(self) -> list[tuple[str, str]]:
        return await self._get_choices("levels")

    async def create_style(self, name: str) -> dict[str, Any]:
        result = await self._post(f"{self.REFERENCES_PATH}/styles", {"name": name})
        self._choices_cache.pop("styles", None)
        return result

    async def update_style(self, style_id: int, name: str) -> dict[str, Any]:
        result = await self._patch(
            f"{self.REFERENCES_PATH}/styles/{style_id}", {"name": name}
        )
        self._choices_cache.pop("styles", None)
        return result

    async def delete_style(self, style_id: int) -> None:
        await self._delete(f"{self.REFERENCES_PATH}/styles/{style_id}")
        self._choices_cache.pop("styles", None)

    async def create_level(self, name: str) -> dict[str, Any]:
        result = await self._post(f"{self.REFERENCES_PATH}/levels", {"name": name})
        self._choices_cache.pop("levels", None)
        return result

    async def update_level(self, level_id: int, name: str) -> dict[str, Any]:
        result = await self._patch(
            f"{self.REFERENCES_PATH}/levels/{level_id}", {"name": name}
        )
        self._choices_cache.pop("levels", None)
        return result

    async def delete_level(self, level_id: int) -> None:
        await self._delete(f"{self.REFERENCES_PATH}/levels/{level_id}")
        self._choices_cache.pop("levels", None)

    async def create_country(self, name: str) -> dict[str, Any]:
        return await self._post(f"{self.REFERENCES_PATH}/countries", {"name": name})

    async def update_country(self, country_id: int, name: str) -> dict[str, Any]:
        return await self._patch(
            f"{self.REFERENCES_PATH}/countries/{country_id}", {"name": name}
        )

    async def delete_country(self, country_id: int) -> None:
        await self._delete(f"{self.REFERENCES_PATH}/countries/{country_id}")

    async def create_region(self, data: dict[str, Any]) -> dict[str, Any]:
        return await self._post(f"{self.REFERENCES_PATH}/regions", data)

    async def update_region(self, region_id: int, data: dict[str, Any]) -> dict[str, Any]:
        return await self._patch(f"{self.REFERENCES_PATH}/regions/{region_id}", data)

    async def delete_region(self, region_id: int) -> None:
        await self._delete(f"{self.REFERENCES_PATH}/regions/{region_id}")

    async def create_city(self, data: dict[str, Any]) -> dict[str, Any]:
        return await self._post(f"{self.REFERENCES_PATH}/cities", data)

    async def update_city(self, city_id: int, data: dict[str, Any]) -> dict[str, Any]:
        return await self._patch(f"{self.REFERENCES_PATH}/cities/{city_id}", data)

    async def delete_city(self, city_id: int) -> None:
        await self._delete(f"{self.REFERENCES_PATH}/cities/{city_id}")

    async def get_admin_cities(
        self, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        return await self._get_list(f"{self.REFERENCES_PATH}/cities", params)

    async def get_cities_by_country(
        self, country_name: str, city_name: str
    ) -> dict[str, Any]:
        return await self._get_list(
            f"{self.REFERENCES_PATH}/cities_by_country",
            {"country_name": country_name, "city_name": city_name},
        )

    async def get_style_locations(
        self, style_id: int, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        return await self._get_list(
            f"{self.REFERENCES_PATH}/styles/{style_id}/locations", params
        )

    async def get_level_locations(
        self, level_id: int, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        return await self._get_list(
            f"{self.REFERENCES_PATH}/levels/{level_id}/locations", params
        )
