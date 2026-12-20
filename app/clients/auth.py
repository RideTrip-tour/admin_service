from typing import Any

from starlette.exceptions import HTTPException

from app.clients.base import BaseGatewayClient
from app.config import settings


class AuthClient(BaseGatewayClient):

    def __init__(self):
        super().__init__(
            base_url=settings.auth
        )

    USERS_PATH = "/api/admin/users/"

    async def get_users(
        self, params: dict | None = None
    ) -> list[dict]:
        response = await self._request_admin(
            method="GET",
            path=self.USERS_PATH,
            params=params,
        )
        return response.json()

    async def get_user(self, user_id: int) -> dict:
        users = await self.get_users({"id": user_id})
        if not users:
            raise HTTPException(status_code=404, detail="User not found")
        return users[0]

    async def create_user(self, user_data: dict) -> dict:
        response = await self._request_admin(
            method="POST",
            path=self.USERS_PATH,
            json=user_data,
        )
        return response.json()

    async def update_user(
        self, user_id: int, user_data: dict
    ) -> dict:
        response = await self._request_admin(
            method="PATCH",
            path=f"{self.USERS_PATH}{user_id}",
            json=user_data,
        )
        return response.json()

    async def delete_user(self, user_id: int) -> None:
        await self._request_admin(
            method="DELETE",
            path=f"{self.USERS_PATH}{user_id}",
        )
