"""Best-effort masking; only synthetic/deidentified inputs are supported."""
from .redact import redact


def clean(value):
    if isinstance(value, str):
        return redact(value)[0]
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items()}
    if isinstance(value, list):
        return [clean(item) for item in value]
    return value
