from typing import Any


def make_field(field_type: type, name: str, **kwargs: Any):
    """Create a Starlette-admin field."""
    kwargs.setdefault("getter", lambda _request, obj: obj.get(name))
    return field_type(name, **kwargs)
