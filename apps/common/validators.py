"""Input sanitization helpers (reject HTML/script tags, trim whitespace)."""
import re
from functools import wraps

_HTML = re.compile(r"<[^>]*>", re.I)


def sanitize_string(value) -> str:
    if value is None:
        return ""
    text = str(value).strip().replace("\x00", "")
    if _HTML.search(text):
        raise ValueError("Invalid characters")
    return text


def assert_allowed_keys(initial_data: dict | None, allowed: set[str], *, errors_key: str | None = None):
    if initial_data is None:
        initial_data = {}
    extra = set(initial_data.keys()) - allowed
    if extra:
        detail = sorted(extra)
        if errors_key:
            raise KeyError(errors_key + ":" + "|".join(detail))
        raise ValueError(detail)


def strict_keys(allowed_keys: set[str]):
    """DRF Serializer helper: validates no unknown keys."""

    def _wrap(validate_attrs):
        @wraps(validate_attrs)
        def wrapped(self, attrs):  # type: ignore[no-untyped-def]
            incoming = getattr(self, "initial_data", None)
            assert_allowed_keys(incoming, allowed_keys)
            return validate_attrs(self, attrs)

        return wrapped

    return _wrap
