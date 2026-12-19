from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette_admin import (
    BaseModelView,
    FloatField,
    IntegerField,
    JSONField,
    StringField,
)

from app.clients.references import ReferencesClient

from app.views.utils import make_field


class ReferenceView(BaseModelView):
    """Base proxy view for a single locations-service reference collection."""

    pk_attr = "id"
    searchable_fields = ("name",)
    # Upstream reference list endpoints do not expose a sort parameter.
    sortable_fields: Sequence[str] = ()
    fields_default_sort = ()
    inline_editable_fields = ("name",)
    page_size = 20
    page_size_options = (10, 20, 50, 100)

    list_method: str

    @staticmethod
    def _client(request: Request) -> ReferencesClient:
        return request.state.references_client

    def _list_params(
        self, skip: int = 0, limit: int = 20, q: str | None = None
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "limit": min(max(limit, 1), 100),
            "offset": max(skip, 0),
        }
        # locations-service validates reference-name searches as >= 3 chars.
        if q and len(q) >= 3:
            params["name"] = q
        return params

    async def find_all(
        self,
        request: Request,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        sorts=None,
        filters=None,
    ) -> Sequence[dict[str, Any]]:
        params = self._list_params(skip, limit, q)
        page = await getattr(self._client(request), self.list_method)(params)
        return page["items"]

    async def count(
        self, request: Request, q: str | None = None, filters=None
    ) -> int:
        page = await getattr(self._client(request), self.list_method)(
            self._list_params(limit=1, q=q)
        )
        return page["total"]

    async def find_by_pk(self, request: Request, pk: Any) -> dict[str, Any]:
        page = await getattr(self._client(request), self.list_method)(
            {"id": int(pk), "limit": 1, "offset": 0}
        )
        items = page["items"]
        if not items:
            raise HTTPException(status_code=404, detail="Reference not found")
        return items[0]

    async def find_by_pks(
        self, request: Request, pks: list[Any]
    ) -> Sequence[dict[str, Any]]:
        return [await self.find_by_pk(request, pk) for pk in pks]

    async def get_pk_value(self, request: Request, obj: dict[str, Any]) -> Any:
        return obj["id"]


class StyleView(ReferenceView):
    key = "styles"
    name = "Стили"
    menu_label = "Стили"
    icon = "fa-solid fa-palette"
    display_name = "стиль"
    list_method = "get_styles"
    fields = [
        make_field(IntegerField, "id", label="ID", read_only=True),
        make_field(StringField, "name", label="Название", required=True),
    ]

    async def create(self, request: Request, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client(request).create_style(data["name"])

    async def edit(
        self, request: Request, pk: Any, data: dict[str, Any]
    ) -> dict[str, Any]:
        return await self._client(request).update_style(int(pk), data["name"])

    async def delete(self, request: Request, pks: list[Any]) -> int:
        for pk in pks:
            await self._client(request).delete_style(int(pk))
        return len(pks)


class LevelView(ReferenceView):
    key = "levels"
    name = "Уровни"
    menu_label = "Уровни"
    icon = "fa-solid fa-layer-group"
    display_name = "уровень"
    list_method = "get_levels"
    fields = [
        make_field(IntegerField, "id", label="ID", read_only=True),
        make_field(StringField, "name", label="Название", required=True),
    ]

    async def create(self, request: Request, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client(request).create_level(data["name"])

    async def edit(
        self, request: Request, pk: Any, data: dict[str, Any]
    ) -> dict[str, Any]:
        return await self._client(request).update_level(int(pk), data["name"])

    async def delete(self, request: Request, pks: list[Any]) -> int:
        for pk in pks:
            await self._client(request).delete_level(int(pk))
        return len(pks)


class CountryView(ReferenceView):
    key = "countries"
    name = "Страны"
    menu_label = "Страны"
    icon = "fa-solid fa-globe"
    display_name = "страну"
    list_method = "get_countries"
    fields = [
        make_field(IntegerField, "id", label="ID", read_only=True),
        make_field(StringField, "name", label="Название", required=True),
    ]

    async def create(self, request: Request, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client(request).create_country(data["name"])

    async def edit(
        self, request: Request, pk: Any, data: dict[str, Any]
    ) -> dict[str, Any]:
        return await self._client(request).update_country(int(pk), data["name"])

    async def delete(self, request: Request, pks: list[Any]) -> int:
        for pk in pks:
            await self._client(request).delete_country(int(pk))
        return len(pks)


class RegionView(ReferenceView):
    key = "regions"
    name = "Регионы"
    menu_label = "Регионы"
    icon = "fa-solid fa-map"
    display_name = "регион"
    list_method = "get_regions"
    fields = [
        make_field(IntegerField, "id", label="ID", read_only=True),
        make_field(StringField, "name", label="Название", required=True),
        make_field(
            IntegerField,
            "country_id",
            label="ID страны",
            min=1,
            required=True,
            exclude_from_edit=True,
            exclude_from_list=True,
            exclude_from_detail=True,
        ),
        make_field(
            JSONField,
            "border",
            label="Граница (GeoJSON FeatureCollection)",
            required=True,
            exclude_from_edit=True,
            exclude_from_list=True,
            exclude_from_detail=True,
        ),
    ]

    async def create(self, request: Request, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client(request).create_region(data)

    async def edit(
        self, request: Request, pk: Any, data: dict[str, Any]
    ) -> dict[str, Any]:
        # Region list responses do not contain country_id; allow safe rename only.
        return await self._client(request).update_region(int(pk), {"name": data["name"]})

    async def delete(self, request: Request, pks: list[Any]) -> int:
        for pk in pks:
            await self._client(request).delete_region(int(pk))
        return len(pks)


class CityView(ReferenceView):
    key = "cities"
    name = "Города"
    menu_label = "Города"
    icon = "fa-solid fa-city"
    display_name = "город"
    list_method = "get_admin_cities"
    fields = [
        make_field(IntegerField, "id", label="ID", read_only=True),
        make_field(StringField, "name", label="Название", required=True),
        make_field(
            IntegerField,
            "region_id",
            label="ID региона",
            min=1,
            required=True,
            exclude_from_edit=True,
            exclude_from_list=True,
            exclude_from_detail=True,
        ),
        make_field(
            FloatField,
            "latitude",
            label="Широта",
            required=True,
            # input_type="number",
            exclude_from_edit=True,
        ),
        make_field(
            FloatField,
            "longitude",
            label="Долгота",
            required=True,
            # input_type="number",
            exclude_from_edit=True,
        ),
    ]

    async def create(self, request: Request, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client(request).create_city(data)

    async def edit(
        self, request: Request, pk: Any, data: dict[str, Any]
    ) -> dict[str, Any]:
        # Current city list contract exposes coordinates but not region_id.
        return await self._client(request).update_city(
            int(pk), {"name": data["name"]}
        )

    async def delete(self, request: Request, pks: list[Any]) -> int:
        for pk in pks:
            await self._client(request).delete_city(int(pk))
        return len(pks)
