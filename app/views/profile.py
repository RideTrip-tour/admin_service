from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from starlette.requests import Request
from starlette_admin import (
    BaseModelView,
    DateField,
    DateTimeField,
    EnumField,
    IntegerField,
    StringField,
    TagsField,
    TextAreaField,
)

from app.views.utils import make_field
from app.clients.profile import ProfileClient


PROFILE_FIELDS = (
    "first_name",
    "last_name",
    "phone_number",
    "birth_date",
    "about_me",
    "activities",
    "country_id",
    "city_id",
    "citizenship",
    "gender",
    "skill",
)


class ProfileView(BaseModelView):
    """Admin proxy for profiles-service profiles, without importing its models."""

    key = "profiles"
    name = "Профили"
    menu_label = "Профили"
    icon = "fa-regular fa-id-card"
    pk_attr = "id"
    display_name = "профиль"
    # profiles-service exposes no collection endpoint: search numeric IDs only.
    searchable_fields = ("id", "user_id")
    sortable_fields: Sequence[str] = ()
    fields_default_sort = ()
    page_size = 20
    page_size_options = (10, 20, 50, 100)

    fields = [
        make_field(IntegerField, "id", label="ID профиля", read_only=True),
        make_field(
            IntegerField,
            "user_id",
            label="ID пользователя",
            required=True,
            min=1,
            exclude_from_edit=True,
        ),
        make_field(StringField, "first_name", label="Имя", maxlength=100),
        make_field(StringField, "last_name", label="Фамилия", maxlength=100),
        make_field(StringField, "phone_number", label="Телефон", maxlength=20),
        make_field(DateField, "birth_date", label="Дата рождения"),
        make_field(TextAreaField, "about_me", label="О себе", maxlength=2000),
        make_field(TagsField, "activities", label="Активности", default=[]),
        make_field(IntegerField, "country_id", label="ID страны", min=1),
        make_field(IntegerField, "city_id", label="ID города", min=1),
        make_field(StringField, "citizenship", label="Гражданство", maxlength=100),
        make_field(
            EnumField,
            "gender",
            label="Пол",
            choices=[
                ("Мужской", "Мужской"),
                ("Женский", "Женский"),
                ("Не указывать", "Не указывать"),
            ],
            default="Не указывать",
        ),
        make_field(
            EnumField,
            "skill",
            label="Уровень",
            coerce=int,
            choices_loader=lambda request: request.state.reference_choices.get(
                "level_ids", []
            ),
        ),
        make_field(
            StringField,
            "role",
            label="Роль",
            read_only=True,
            exclude_from_create=True,
            exclude_from_edit=True,
        ),
        make_field(
            DateTimeField,
            "created_at",
            label="Создан",
            read_only=True,
            exclude_from_create=True,
            exclude_from_edit=True,
        ),
        make_field(
            DateTimeField,
            "updated_at",
            label="Обновлён",
            read_only=True,
            exclude_from_create=True,
            exclude_from_edit=True,
        ),
    ]

    @staticmethod
    def _client(request: Request) -> ProfileClient:
        return request.state.profile_client

    @staticmethod
    def _profile_data(data: dict[str, Any]) -> dict[str, Any]:
        return {key: data[key] for key in PROFILE_FIELDS if key in data}

    async def _search_profile(
        self, request: Request, query: str | None
    ) -> dict[str, Any] | None:
        value = (query or "").strip()
        if not value.isdecimal():
            return None
        return await self._client(request).find_profile(int(value))

    async def find_all(
        self,
        request: Request,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        sorts=None,
        filters=None,
    ) -> Sequence[dict[str, Any]]:
        if skip > 0 or limit < 1:
            return []
        profile = await self._search_profile(request, q)
        return [profile] if profile else []

    async def count(
        self, request: Request, q: str | None = None, filters=None
    ) -> int:
        profile = await self._search_profile(request, q)
        return int(profile is not None)

    async def find_by_pk(self, request: Request, pk: Any) -> dict[str, Any]:
        return await self._client(request).get_profile(int(pk))

    async def find_by_pks(
        self, request: Request, pks: list[Any]
    ) -> Sequence[dict[str, Any]]:
        return [await self.find_by_pk(request, pk) for pk in pks]

    async def get_pk_value(self, request: Request, obj: dict[str, Any]) -> Any:
        return obj["id"]

    async def create(self, request: Request, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client(request).create_profile(
            {"user_id": data["user_id"], **self._profile_data(data)}
        )

    async def edit(
        self, request: Request, pk: Any, data: dict[str, Any]
    ) -> dict[str, Any]:
        return await self._client(request).update_profile(
            int(pk), self._profile_data(data)
        )

    async def delete(self, request: Request, pks: list[Any]) -> int:
        for pk in pks:
            await self._client(request).delete_profile(int(pk))
        return len(pks)
