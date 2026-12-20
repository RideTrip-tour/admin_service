from typing import Any

from app.clients.base import BaseGatewayClient
from app.config import settings


class LocationClient(BaseGatewayClient):
    LOCATIONS_PATH = "/api/admin/locations/"

    async def get_locations(
        self, params: dict | None = None
    ) -> dict:
        response = await self._request_admin(
            method="GET",
            path=self.LOCATIONS_PATH,
            params=params,
        )
        return response.json()

    async def get_filters(self) -> dict:
        response = await self._request_admin(
            method="GET",
            path=f"{self.LOCATIONS_PATH}filters",
        )
        return response.json()

    async def get_location(self, location_id: int) -> dict:
        response = await self._request_admin(
            method="GET",
            path=f"{self.LOCATIONS_PATH}{location_id}",
        )
        return response.json()

    async def create_location(self, location_data: dict) -> dict:
        response = await self._request_admin(
            method="POST",
            path=self.LOCATIONS_PATH,
            json=location_data,
        )
        return response.json()

    async def update_location(
        self, location_id: int, location_data: dict
    ) -> dict:
        response = await self._request_admin(
            method="PATCH",
            path=f"{self.LOCATIONS_PATH}{location_id}",
            json=location_data,
        )
        return response.json()

    async def delete_location(self, location_id: int) -> None:
        await self._request_admin(
            method="DELETE",
            path=f"{self.LOCATIONS_PATH}{location_id}",
        )
