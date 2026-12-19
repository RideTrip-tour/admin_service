from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from starlette.requests import Request
from starlette_admin import (
    BaseModelView,
    BooleanField,
    IntegerField,
    PasswordField,
    StringField,
)

from clients.auth import AuthClient


def _field(field_type: type, name: str, **kwargs: Any):
    kwargs.setdefault("getter", lambda _request, obj: obj.get(name))
    return field_type(name, **kwargs)


class AuthView(BaseModelView):
    """Admin proxy for auth-service users; no auth-service models are imported."""

    key = "users"
    name = "Аккаунты"
    menu_label = "Аккаунты"
    icon = "fa-regular fa-user"
    pk_attr = "id"
    display_name = "аккаунт"
    searchable_fields = ("id", "email")
    sortable_fields: Sequence[str] = ()
    fields_default_sort = ()
    page_size = 20
    page_size_options = (10, 20, 50, 100)

    fields = [
        _field(IntegerField, "id", label="ID", read_only=True),
        _field(StringField, "email", label="Email", required=True, maxlength=255),
        _field(
            PasswordField,
            "password",
            label="Пароль",
            required=True,
            minlength=8,
            maxlength=100,
            exclude_from_list=True,
            exclude_from_detail=True,
            exclude_from_edit=True,
            exclude_from_export=True,
        ),
        _field(BooleanField, "is_active", label="Активен", default=True),
        _field(BooleanField, "is_superuser", label="Суперпользователь", default=False),
        _field(BooleanField, "is_verified", label="Email подтверждён", default=False),
    ]

    @staticmethod
    def _client(request: Request) -> AuthClient:
        return request.state.auth_client

    @staticmethod
    def _query_params(q: str | None = None) -> dict[str, Any]:
        if not q:
            return {}
        query = q.strip()
        if query.isdecimal():
            return {"id": int(query)}
        return {"email": query}

    async def find_all(
        self,
        request: Request,
        skip: int = 0,
        limit: int = 100,
        q: str | None = None,
        sorts=None,
        filters=None,
    ) -> Sequence[dict[str, Any]]:
        users = await self._client(request).get_users(self._query_params(q))
        start = max(skip, 0)
        return users[start : start + min(max(limit, 1), 100)]

    async def count(
        self, request: Request, q: str | None = None, filters=None
    ) -> int:
        return len(await self._client(request).get_users(self._query_params(q)))

    async def find_by_pk(self, request: Request, pk: Any) -> dict[str, Any]:
        return await self._client(request).get_user(int(pk))

    async def find_by_pks(
        self, request: Request, pks: list[Any]
    ) -> Sequence[dict[str, Any]]:
        users = []
        for pk in pks:
            users.append(await self.find_by_pk(request, pk))
        return users

    async def get_pk_value(self, request: Request, obj: dict[str, Any]) -> Any:
        return obj["id"]

    async def create(self, request: Request, data: dict[str, Any]) -> dict[str, Any]:
        payload = {
            key: data[key]
            for key in (
                "email",
                "password",
                "is_active",
                "is_superuser",
                "is_verified",
            )
            if key in data
        }
        return await self._client(request).create_user(payload)

    async def edit(
        self, request: Request, pk: Any, data: dict[str, Any]
    ) -> dict[str, Any]:
        payload = {
            key: data[key]
            for key in ("email", "is_active", "is_superuser", "is_verified")
            if key in data
        }
        return await self._client(request).update_user(int(pk), payload)

    async def delete(self, request: Request, pks: list[Any]) -> int:
        for pk in pks:
            await self._client(request).delete_user(int(pk))
        return len(pks)
