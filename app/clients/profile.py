from typing import Any

import httpx

from app.config import settings
from app.clients.base import BaseGatewayClient


class ProfileClient(BaseGatewayClient):
    PROFILES_PATH = "/api/admin/profile/"

    async def get_profile(self, profile_id: int) -> dict:
        response = await self._request_admin(
            method="GET",
            path=f"{self.PROFILES_PATH}{profile_id}",
        )
        return response.json()

    async def get_profile_by_user_id(self, user_id: int) -> dict:
        response = await self._request_admin(
            method="GET",
            path=f"{self.PROFILES_PATH}by-user/{user_id}",
        )
        return response.json()

    async def find_profile(self, identifier: int) -> dict | None:
        try:
            return await self.get_profile(identifier)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 404:
                raise

        try:
            return await self.get_profile_by_user_id(identifier)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return None
            raise

    async def create_profile(self, profile_data: dict) -> dict:
        response = await self._request_admin(
            method="POST",
            path=self.PROFILES_PATH,
            json=profile_data,
        )
        return response.json()

    async def update_profile(
        self, profile_id: int, profile_data: dict
    ) -> dict:
        response = await self._request_admin(
            method="PATCH",
            path=f"{self.PROFILES_PATH}{profile_id}",
            json=profile_data,
        )
        return response.json()

    async def delete_profile(self, profile_id: int) -> None:
        await self._request_admin(
            method="DELETE",
            path=f"{self.PROFILES_PATH}{profile_id}",
        )

