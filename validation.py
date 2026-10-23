"""Shared request parsing and validation helpers."""

import json
from datetime import datetime, timezone
from uuid import uuid4


def parse_request(request, required=()):
    """Parse a JSON request and validate required fields."""
    if not isinstance(request, str):
        raise TypeError("request must be a JSON string")

    try:
        data = json.loads(request)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError(
            "request must contain valid JSON"
        ) from exc

    if not isinstance(data, dict):
        raise ValueError(
            "request JSON must be an object"
        )

    missing_fields = [
        field
        for field in required
        if field not in data
    ]

    if missing_fields:
        raise ValueError(
            "Missing required field(s): "
            + ", ".join(missing_fields)
        )

    return data


def json_result(value):
    """Serialize a Python value as a JSON string."""
    return json.dumps(value, ensure_ascii=False)


def new_id():
    """Generate a unique identifier."""
    return str(uuid4())


def timestamp():
    """Return the current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    )


def required_text(data, key, max_length, allow_empty=False):
    """Validate a text field and enforce its length limit."""
    value = data.get(key)

    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string")

    if not allow_empty and not value.strip():
        raise ValueError(f"{key} cannot be empty")

    if len(value) > max_length:
        raise ValueError(
            f"{key} must be at most {max_length} characters"
        )

    return value.strip()


def require_id(data, key="id"):
    """Validate and return a non-empty string identifier."""
    value = data.get(key)

    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"{key} must be a non-empty string"
        )

    return value.strip()


def find_record(records, record_id, label):
    """Find a record by ID or raise a descriptive error."""
    for record in records:
        if record.get("id") == record_id:
            return record

    raise ValueError(
        f"{label} not found: {record_id}"
    )