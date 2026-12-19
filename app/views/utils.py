from typing import Any


def make_field(field_type: type, name: str, **kwargs: Any):
    """Create a Starlette-Admin field for dictionary-backed API records."""
    kwargs.setdefault("getter", lambda _request, obj: obj.get(name))
    return field_type(name, **kwargs)
