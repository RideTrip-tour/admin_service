from typing import Any

from clients.base import BaseGatewayClient


class AuthClient(BaseGatewayClient):
    async def delete_user(self, user_id: int):
        await self._request_admin(
            method="DELETE",
            path=f"api/admin/users/{user_id}"
        )

    async def update_user(
        self, user_id: int, user_data
    ):
        response = await self._request_admin(
            method="PATCH",
            path=f"/api/admin/users/{user_id}"
        )
        return response.json()

    async def create_user(
        self, user_data
    ):
        response = await self._request_admin(
            method="POST",
            path="/api/admin/users/",
            json=user_data
        )
        return response.json()

    async def get_users(self, params):
        response = await self._request_admin(
            method="GET",
            path="/api/admin/users/",
            params=params,
        )
        return response.json()
