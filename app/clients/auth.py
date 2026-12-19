from typing import Any

from starlette.exceptions import HTTPException

from app.clients.base import BaseGatewayClient
from app.config import settings


class AuthClient(BaseGatewayClient):
    """Proxy for auth-service administrative user operations."""

    def __init__(self):
        super().__init__(
            base_url=settings.auth
        )

    USERS_PATH = "/api/admin/users/"

    async def get_users(
        self, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        response = await self._request_admin(
            method="GET",
            path=self.USERS_PATH,
            params=params,
        )
        return response.json()

    async def get_user(self, user_id: int) -> dict[str, Any]:
        users = await self.get_users({"id": user_id})
        if not users:
            raise HTTPException(status_code=404, detail="User not found")
        return users[0]

    async def create_user(self, user_data: dict[str, Any]) -> dict[str, Any]:
        response = await self._request_admin(
            method="POST",
            path=self.USERS_PATH,
            json=user_data,
        )
        return response.json()

    async def update_user(
        self, user_id: int, user_data: dict[str, Any]
    ) -> dict[str, Any]:
        response = await self._request_admin(
            method="PATCH",
            path=f"/api/admin/users/{user_id}",
            json=user_data,
        )
        return response.json()

    async def delete_user(self, user_id: int) -> None:
        await self._request_admin(
            method="DELETE",
            path=f"/api/admin/users/{user_id}",
        )
