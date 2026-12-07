import json
from typing import Any


def validate_json_schema(content: str, schema: dict[str, Any]) -> tuple[bool, list[str]]:
    """Validate JSON output against a lightweight JSON schema (required keys and types)."""
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        return False, [f"Invalid JSON: {exc.msg}"]

    if not isinstance(data, dict):
        return False, ["Expected JSON object at root"]

    errors: list[str] = []
    for key in schema.get("required", []):
        if key not in data:
            errors.append(f"Missing required key: '{key}'")

    properties = schema.get("properties", {})
    type_map = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}
    for key, spec in properties.items():
        if key in data and "type" in spec:
            expected_type = type_map.get(spec["type"])
            if expected_type and not isinstance(data[key], expected_type):
                errors.append(f"Key '{key}' expected type '{spec['type']}'")

    return len(errors) == 0, errors
