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


class ProfileView(BaseModelView):

    key = "profiles"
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