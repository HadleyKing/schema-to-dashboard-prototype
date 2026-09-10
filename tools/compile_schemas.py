#!/usr/bin/env python3
"""Compile validated model tables into JSON Schema documents."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

try:
    from .check_tables import TableCheckError, _parse_condition, _validate_models
except ImportError:
    from check_tables import TableCheckError, _parse_condition, _validate_models


JSON_TYPES = {
    "string": "string",
    "integer": "integer",
    "float": "number",
    "boolean": "boolean",
    "date": "string",
    "enumeration": "string",
}


def _typed_value(value: str, data_type: str) -> Any:
    if data_type == "integer":
        return int(value)
    if data_type == "float":
        return float(value)
    if data_type == "boolean":
        return value == "true"
    return value


def _property_schema(field: dict[str, str]) -> dict[str, Any]:
    data_type = field["data_type"]
    item_schema: dict[str, Any] = {"type": JSON_TYPES[data_type]}
    if data_type == "date":
        item_schema["format"] = "date"
    if data_type == "enumeration":
        item_schema["enum"] = [item.strip() for item in field["enumerations"].split(",")]
    if field["references"]:
        item_schema["x-reference"] = field["references"]
    description = field["description"]
    if field["notes"]:
        description = f"{description}\n\nNotes: {field['notes']}" if description else f"Notes: {field['notes']}"
    if description:
        item_schema["description"] = description
    if field["example_value"]:
        values = field["example_value"].split(field["multi_value_delimiter"]) if field["multi_value_delimiter"] else [field["example_value"]]
        item_schema["examples"] = [_typed_value(value.strip(), data_type) for value in values]

    delimiter = field["multi_value_delimiter"]
    if not delimiter:
        return item_schema
    return {"type": "array", "items": item_schema, "uniqueItems": True}


def _condition_schema(
    condition: tuple[str, str, str | None], fields: dict[str, dict[str, str]]
) -> dict[str, Any]:
    field, operator, expected = condition
    if field not in fields:
        raise TableCheckError(f"condition references unknown field {field!r}")
    field_schema = _property_schema(fields[field])
    if operator == "equals":
        predicate: dict[str, Any] = {"const": _typed_value(expected or "", fields[field]["data_type"])}
    elif operator == "not_equals":
        predicate = {"not": {"const": _typed_value(expected or "", fields[field]["data_type"])}}
    elif operator == "contains":
        predicate = {"contains": {"const": expected}} if fields[field]["multi_value_delimiter"] else {"pattern": re.escape(expected or "")}
    else:
        predicate = {"minItems": 1} if field_schema.get("type") == "array" else {"minLength": 1}
    condition_schema: dict[str, Any] = {"properties": {field: predicate}}
    if operator in {"equals", "contains", "not_empty"}:
        condition_schema["required"] = [field]
    return condition_schema


def compile_models(directory: Path) -> dict[str, dict[str, Any]]:
    """Return one JSON Schema document per validated model table."""
    models = _validate_models(directory)
    schemas: dict[str, dict[str, Any]] = {}
    for resource, fields in models.items():
        schema: dict[str, Any] = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": f"{resource}.schema.json",
            "title": resource,
            "type": "object",
            "additionalProperties": False,
            "properties": {field: _property_schema(definition) for field, definition in fields.items()},
        }
        required = [field for field, definition in fields.items() if definition["required"] == "yes"]
        if required:
            schema["required"] = required
        conditions = []
        for field, definition in fields.items():
            condition = _parse_condition(definition["required_when"], resource, field)
            if condition:
                conditions.append({"if": _condition_schema(condition, fields), "then": {"required": [field]}})
        if conditions:
            schema["allOf"] = conditions
        schemas[resource] = schema
    return schemas


def write_schemas(schemas: dict[str, dict[str, Any]], output_directory: Path) -> None:
    output_directory.mkdir(parents=True, exist_ok=True)
    for resource, schema in schemas.items():
        (output_directory / f"{resource}.schema.json").write_text(
            json.dumps(schema, indent=2) + "\n", encoding="utf-8"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile model TSVs into JSON Schema")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--output", type=Path, default=Path("generated-schemas"))
    args = parser.parse_args(argv)
    try:
        schemas = compile_models(args.directory)
        write_schemas(schemas, args.output)
    except (OSError, TableCheckError, ValueError) as error:
        parser.error(str(error))
    print(f"Compiled {len(schemas)} schemas to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
