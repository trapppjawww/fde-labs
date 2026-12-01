"""A tiny JSON Schema subset validator (type, required, properties, items). Provided; not graded.

    errors = validate(instance, schema)   # [] when valid
"""

from __future__ import annotations

import json
from pathlib import Path

_TYPES = {
    "object": dict, "array": list, "string": str, "boolean": bool, "number": (int, float), "integer": int, "null": type(None),
}


def validate(instance, schema: dict, path: str = "$") -> list[str]:
    errors: list[str] = []
    t = schema.get("type")
    if t:
        py = _TYPES[t]
        ok = isinstance(instance, py) and not (t in ("integer", "number") and isinstance(instance, bool))
        if not ok:
            return [f"{path}: expected {t}, got {type(instance).__name__}"]
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}: missing required '{key}'")
        for key, sub in schema.get("properties", {}).items():
            if key in instance:
                errors += validate(instance[key], sub, f"{path}.{key}")
    if isinstance(instance, list) and "items" in schema:
        for i, item in enumerate(instance):
            errors += validate(item, schema["items"], f"{path}[{i}]")
    return errors


def load_schema(name: str) -> dict:
    return json.loads((Path(__file__).resolve().parent / "schemas" / f"{name}.json").read_text())
