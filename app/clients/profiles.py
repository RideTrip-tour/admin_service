from typing import Any

from app.clients.base import BaseGatewayClient


class ProfileClient(BaseGatewayClient):

    async def create_profile(
        self, profile_data
    ):
        response = await self._request_admin(
            method="POST",
            path="/api/admin/profile",
            json=profile_data
        )
        return response.json()

    async def get_profile_by_id(
        self, profile_id: int
    ):
        respose = await self._request_admin(
            method="GET",
            path=f"/api/admin/profile/{profile_id}",
        )
        return respose.json()

    async def get_profile_by_user_id(
        self, user_id: int
    ):
        response = await self._request_admin(
            method="GET",
            path=f"/api/admin/profile/by-user/{user_id}",
        )
        return response.json()

    async def update_profile_by_id(
        self, profile_id: int, profile_data
    ):
        response = await self._request_admin(
            method="PATCH",
            path=f"/api/admin/profile/{profile_id}"
        )
        return response.json()

    async def update_profile_by_user_id(
        self, user_id: int, profile_data
    ):
        response = await self._request_admin(
            method="PATCH",
            path=f"/api/admin/profile/by-user/{user_id}"
        )
        return response.json()

    async def delete_profile_by_id(self, profile_id: int):
        await self._request_admin(
            method="DELETE",
            path=f"/api/admin/profile/{profile_id}",
        )

    async def delete_profile_by_user_id(self, user_id: int):
        await self._request_admin(
            method="DELETE",
            path=f"/api/admin/profile/by-user/{user_id}",
        )
