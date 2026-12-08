"""The subset of JSON Schema the harness uses, with the standard library only (ADR 0004)."""
import re

TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}
SUPPORTED = {"$schema", "title", "description", "type", "enum", "pattern", "required", "properties",
             "additionalProperties", "items"}


def _is(value, name):
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, TYPES[name])


def _object_errors(value, schema, path):
    properties, extra = schema.get("properties", {}), schema.get("additionalProperties", True)
    errors = [f"{path}: missing {key!r}" for key in schema.get("required", ()) if key not in value]
    for key, item in value.items():
        if key in properties:
            errors += validate(item, properties[key], f"{path}.{key}")
        elif extra is False:
            errors.append(f"{path}: unexpected {key!r}")
        elif isinstance(extra, dict):
            errors += validate(item, extra, f"{path}.{key}")
    return errors


def validate(value, schema, path="$"):
    """List of violations; empty when the value complies."""
    unknown = set(schema) - SUPPORTED
    if unknown:
        raise ValueError(f"unsupported schema keywords: {sorted(unknown)}")
    types = schema.get("type")
    types = [types] if isinstance(types, str) else types
    if types and not any(_is(value, name) for name in types):
        return [f"{path}: expected {' or '.join(types)}"]
    errors = []
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: not one of {schema['enum']}")
    if "pattern" in schema and isinstance(value, str) and not re.search(schema["pattern"], value):
        errors.append(f"{path}: does not match {schema['pattern']}")
    if isinstance(value, dict):
        errors += _object_errors(value, schema, path)
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            errors += validate(item, schema["items"], f"{path}[{index}]")
    return errors


def _type_name(value):
    if _is(value, "number"):
        return "number"
    return next(name for name, kind in TYPES.items() if isinstance(value, kind))


def merge(first, second):
    """The loosest structure that accepts what either of the two accepts."""
    if first.get("type") != second.get("type") or "type" not in first:
        return {}
    if first["type"] == "array":
        if "items" in first and "items" in second:
            return {"type": "array", "items": merge(first["items"], second["items"])}
        return {"type": "array", **({"items": first["items"]} if "items" in first else
                                    {"items": second["items"]} if "items" in second else {})}
    if first["type"] != "object":
        return first
    a, b = first["properties"], second["properties"]
    properties = {key: merge(a[key], b[key]) if key in a and key in b else a.get(key, b.get(key))
                  for key in sorted(set(a) | set(b))}
    return {"type": "object", "properties": properties, "additionalProperties": False,
            "required": sorted(set(first["required"]) & set(second["required"]))}


def infer(value):
    """Structure of an example: names and types, never values. A null example accepts anything."""
    if value is None:
        return {}
    kind = _type_name(value)
    if kind == "object":
        return {"type": kind, "properties": {k: infer(v) for k, v in sorted(value.items())},
                "required": sorted(value), "additionalProperties": False}
    if kind == "array" and value:
        items = infer(value[0])
        for item in value[1:]:
            items = merge(items, infer(item))
        return {"type": kind, "items": items}
    return {"type": kind}
