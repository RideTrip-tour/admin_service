from typing import Any

from clients.base import BaseGatewayClient
from app.config import settings


class LocationClient(BaseGatewayClient):

    def __init__(self):
        super().__init__(
            base_url=settings.locations
        )

    async def get_locations(
        self, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        response = await self._request_admin(
            method="GET",
            path="/api/admin/locations/",
            params=params,
        )
        return response.json()["items"]

    async def get_filters(self) -> dict[str, Any]:
        response = await self._request_admin(
            method="GET",
            path="/api/admin/locations/filters",
        )
        return response.json()

    async def get_location(self, location_id: int) -> dict[str, Any]:
        response = await self._request_admin(
            method="GET",
            path=f"/api/admin/locations/{location_id}",
        )
        return response.json()

    async def create_location(self, location_data: dict[str, Any]) -> dict[str, Any]:
        response = await self._request_admin(
            method="POST",
            path="/api/admin/locations/",
            json=location_data,
        )
        return response.json()

    async def update_location(
        self, location_id: int, location_data: dict[str, Any]
    ) -> dict[str, Any]:
        response = await self._request_admin(
            method="PATCH",
            path=f"/api/admin/locations/{location_id}",
            json=location_data,
        )
        return response.json()

    async def delete_location(self, location_id: int) -> None:
        await self._request_admin(
            method="DELETE",
            path=f"/api/admin/locations/{location_id}",
        )
