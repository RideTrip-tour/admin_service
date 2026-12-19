from collections.abc import Sequence
from typing import Any

from starlette.requests import Request
from starlette_admin import (
    BaseModelView,
    BooleanField,
    DateTimeField,
    EnumField,
    FloatField,
    IntegerField,
    TagsField,
    StringField,
    TextAreaField,
)

from clients.locations import LocationClient
from starlette_admin.validators import number_range


def _field(field_type: type, name: str, **kwargs: Any):
    kwargs.setdefault("getter", lambda _request, obj: obj.get(name))
    return field_type(name, **kwargs)


class LocationView(BaseModelView):

    key = "locations"
    name = "Локации"
    menu_label = "Локации"
    icon = "fa fa-map-marker-alt"
    pk_attr = "id"
    display_name = "локация"
    searchable_fields = ("name", "city", "region", "country", "description")
    sortable_fields: Sequence[str] = ("name",)
    inline_editable_fields = ("name", "is_active")
    fields_default_sort = [("created_at", True),]
    page_size = 20
    page_size_options = (10, 20, 50, 100)

    fields = [
        _field(IntegerField, "id", label="ID", read_only=True),
        _field(StringField, "name", label="Название", required=True),
        _field(StringField, "city", label="Город", read_only=True,
               exclude_from_create=True, exclude_from_edit=True),
        _field(IntegerField, "city_id", label="ID города", required=True, min=1),
        _field(StringField, "region", label="Регион", read_only=True,
               exclude_from_create=True, exclude_from_edit=True),
        _field(StringField, "country", label="Страна", read_only=True,
               exclude_from_create=True, exclude_from_edit=True),
        _field(TextAreaField, "description", label="Описание"),
        _field(
            FloatField,
            "latitude",
            label="Широта",
            required=True,
            # input_type="number",
            validators=[number_range(min=-90, max=90)],
        ),
        _field(
            FloatField,
            "longitude",
            label="Долгота",
            required=True,
            # input_type="number",
            validators=[number_range(min=-180, max=180)],
        ),
        _field(TagsField, "activity_ids", label="ID активностей", default=[]),
        _field(
            EnumField,
            "styles",
            label="Стили",
            multiple=True,
            choices_loader=lambda request: request.state.reference_choices.get(
                "styles", []
            ),
            default=[],
        ),
        _field(
            EnumField,
            "levels",
            label="Уровни",
            multiple=True,
            choices_loader=lambda request: request.state.reference_choices.get(
                "levels", []
            ),
            default=[],
        ),
        _field(BooleanField, "is_active", label="Активна", default=True),
        _field(StringField, "distance_to_city_km", label="Расстояние до города, км",
               read_only=True, exclude_from_create=True, exclude_from_edit=True),
        _field(StringField, "created_at", label="Создана", read_only=True,
               exclude_from_create=True, exclude_from_edit=True),
        _field(StringField, "updated_at", label="Обновлена", read_only=True,
               exclude_from_create=True, exclude_from_edit=True),
    ]

    @staticmethod
    def _client(request: Request) -> LocationClient:
        return request.state.location_client

    async def find_all(
        self,
        request: Request,
        skip: int = 0,
        limit: int = 100,
        q: str | None = None,
        sorts=None,
        filters=None,
    ) -> Sequence[dict[str, Any]]:
        params: dict[str, Any] = {
            "limit": min(max(limit, 1), 100),
            "offset": max(skip, 0),
        }
        if q:
            params["search"] = q
        return await self._client(request).get_locations(params)

    async def count(
        self, request: Request, q: str | None = None, filters=None
    ) -> int:
        """Count matching rows by walking the API's paginated list endpoint."""
        client = self._client(request)
        params: dict[str, Any] = {"limit": 100, "offset": 0}
        if q:
            params["search"] = q

        total = 0
        while True:
            items = await client.get_locations(params)
            total += len(items)
            if len(items) < 100:
                return total
            params["offset"] += len(items)

    async def find_by_pk(self, request: Request, pk: Any) -> dict[str, Any]:
        return await self._client(request).get_location(int(pk))

    async def find_by_pks(
        self, request: Request, pks: list[Any]
    ) -> Sequence[dict[str, Any]]:
        return [
            await self._client(request).get_location(int(pk))
            for pk in pks
        ]

    async def get_pk_value(self, request: Request, obj: dict[str, Any]) -> Any:
        return obj["id"]

    # async def repr(self, obj: dict[str, Any], request: Request) -> str:
    #     return str(obj.get("name") or f"Локация {obj.get('id', '')}")

    async def create(self, request: Request, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client(request).create_location(data)

    async def edit(
        self, request: Request, pk: Any, data: dict[str, Any]
    ) -> dict[str, Any]:
        return await self._client(request).update_location(int(pk), data)

    async def delete(self, request: Request, pks: list[Any]) -> int:
        client = self._client(request)
        for pk in pks:
            await client.delete_location(int(pk))
        return len(pks)
