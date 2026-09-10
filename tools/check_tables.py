#!/usr/bin/env python3
"""Validate table-first model and data TSVs."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path


MODEL_COLUMNS = (
    "required",
    "column",
    "data_type",
    "references",
    "description",
    "example_value",
    "enumerations",
    "multi_value_delimiter",
    "required_when",
    "notes",
)
SUPPORTED_TYPES = {"string", "integer", "float", "boolean", "date", "enumeration"}
CONDITION_OPERATORS = {"equals": 3, "not_equals": 3, "contains": 3, "not_empty": 2}
IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass
class Resource:
    name: str
    fields: dict[str, dict[str, str]]
    rows: list[dict[str, str]]


class TableCheckError(Exception):
    """A user-correctable table validation error."""


def _read_tsv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if not reader.fieldnames:
            raise TableCheckError(f"{path}: missing header row")
        headers = [header.strip() for header in reader.fieldnames]
        if len(headers) != len(set(headers)):
            raise TableCheckError(f"{path}: duplicate header names")
        rows = []
        for line_number, row in enumerate(reader, start=2):
            if None in row:
                raise TableCheckError(f"{path}:{line_number}: too many values")
            rows.append({key.strip(): (value or "").strip() for key, value in row.items()})
    return headers, rows


def _resource_name(path: Path, suffix: str) -> str:
    name = path.name[: -len(suffix)]
    if suffix == "_data.tsv" and name.endswith("s"):
        name = name[:-1]
    return name


def _parse_condition(value: str, resource: str, field: str) -> tuple[str, str, str | None] | None:
    if not value:
        return None
    parts = value.split("|")
    operator = parts[1] if len(parts) > 1 else ""
    expected_parts = CONDITION_OPERATORS.get(operator)
    if expected_parts is None or len(parts) != expected_parts or not parts[0] or (len(parts) == 3 and not parts[2]):
        raise TableCheckError(
            f"{resource}.{field}: required_when must be field|operator|value "
            f"or field|not_empty"
        )
    return parts[0], operator, parts[2] if len(parts) == 3 else None


def _validate_models(directory: Path) -> dict[str, dict[str, dict[str, str]]]:
    model_paths = sorted(directory.glob("*_model.tsv"))
    if not model_paths:
        raise TableCheckError(f"{directory}: no *_model.tsv files found")

    models = {}
    for path in model_paths:
        resource = _resource_name(path, "_model.tsv")
        headers, rows = _read_tsv(path)
        normalized = [header.lower() for header in headers]
        if normalized != list(MODEL_COLUMNS):
            raise TableCheckError(
                f"{path}: expected columns {', '.join(MODEL_COLUMNS)}"
            )
        fields = {}
        for line_number, row in enumerate(rows, start=2):
            field = row["column"]
            if not field or not IDENTIFIER_PATTERN.fullmatch(field):
                raise TableCheckError(f"{path}:{line_number}: invalid column name {field!r}")
            if field in fields:
                raise TableCheckError(f"{path}:{line_number}: duplicate column {field}")
            if row["required"] not in {"", "yes"}:
                raise TableCheckError(f"{path}:{line_number}: required must be blank or yes")
            if row["required"] and row["required_when"]:
                raise TableCheckError(f"{path}:{line_number}: required and required_when cannot both be set")
            if row["data_type"] not in SUPPORTED_TYPES:
                raise TableCheckError(f"{path}:{line_number}: unsupported data_type {row['data_type']!r}")
            if row["data_type"] == "enumeration" and not row["enumerations"]:
                raise TableCheckError(f"{path}:{line_number}: enumeration requires enumerations")
            if row["multi_value_delimiter"] and len(row["multi_value_delimiter"]) != 1:
                raise TableCheckError(f"{path}:{line_number}: delimiter must be one character")
            if row["multi_value_delimiter"] and row["multi_value_delimiter"] in field:
                raise TableCheckError(f"{path}:{line_number}: delimiter appears in column name")
            _parse_condition(row["required_when"], resource, field)
            fields[field] = row
        if "identifier" not in fields:
            raise TableCheckError(f"{path}: model must define identifier")
        models[resource] = fields
    return models


def _validate_data(directory: Path, models: dict[str, dict[str, dict[str, str]]]) -> dict[str, Resource]:
    resources = {}
    for path in sorted(directory.glob("*_data.tsv")):
        resource = _resource_name(path, "_data.tsv")
        if resource not in models:
            raise TableCheckError(f"{path}: no matching {resource}_model.tsv")
        headers, rows = _read_tsv(path)
        fields = models[resource]
        if headers != list(fields):
            raise TableCheckError(
                f"{path}: data headers must exactly match model fields "
                f"({', '.join(fields)})"
            )
        identifiers = set()
        for line_number, row in enumerate(rows, start=2):
            identifier = row["identifier"]
            if not identifier:
                raise TableCheckError(f"{path}:{line_number}: identifier is required")
            if identifier in identifiers:
                raise TableCheckError(f"{path}:{line_number}: duplicate identifier {identifier}")
            identifiers.add(identifier)
            for field, definition in fields.items():
                value = row[field]
                values = value.split(definition["multi_value_delimiter"]) if definition["multi_value_delimiter"] and value else ([value] if value else [])
                if definition["required"] == "yes" and not value:
                    raise TableCheckError(f"{path}:{line_number}: {field} is required")
                if len(values) != len(set(values)):
                    raise TableCheckError(f"{path}:{line_number}: {field} contains duplicate values")
                if definition["data_type"] == "enumeration":
                    allowed = {item.strip() for item in definition["enumerations"].split(",")}
                    invalid = [item for item in values if item not in allowed]
                    if invalid:
                        raise TableCheckError(f"{path}:{line_number}: {field} has invalid value(s): {', '.join(invalid)}")
                for item in values:
                    if not item:
                        continue
                    try:
                        if definition["data_type"] == "integer":
                            int(item)
                        elif definition["data_type"] == "float":
                            float(item)
                        elif definition["data_type"] == "boolean" and item not in {"true", "false"}:
                            raise ValueError
                        elif definition["data_type"] == "date":
                            date.fromisoformat(item)
                    except ValueError:
                        raise TableCheckError(f"{path}:{line_number}: invalid {definition['data_type']} value for {field}: {item!r}")
                condition = _parse_condition(definition["required_when"], resource, field)
                if condition and _condition_matches(row, condition) and not value:
                    raise TableCheckError(f"{path}:{line_number}: {field} is required by {definition['required_when']}")
            resources.setdefault(resource, Resource(resource, fields, [])).rows.append(row)
    if set(resources) != set(models):
        missing = sorted(set(models) - set(resources))
        raise TableCheckError(f"missing data tables: {', '.join(missing)}")
    return resources


def _condition_matches(row: dict[str, str], condition: tuple[str, str, str | None]) -> bool:
    field, operator, expected = condition
    actual = row.get(field, "")
    if operator == "equals":
        return actual == expected
    if operator == "not_equals":
        return actual != expected
    if operator == "contains":
        return expected in actual
    return bool(actual)


def _validate_references(resources: dict[str, Resource]) -> None:
    for resource in resources.values():
        for field, definition in resource.fields.items():
            reference = definition["references"]
            if not reference:
                continue
            try:
                target_resource, target_field = reference.split(".", 1)
                target = resources[target_resource]
                assert target_field in target.fields
            except (ValueError, KeyError, AssertionError):
                raise TableCheckError(f"{resource.name}.{field}: unknown reference {reference!r}")
            target_values = {row[target_field]: row for row in target.rows}
            for row in resource.rows:
                values = row[field].split(definition["multi_value_delimiter"]) if definition["multi_value_delimiter"] and row[field] else ([row[field]] if row[field] else [])
                for value in values:
                    if value not in target_values:
                        raise TableCheckError(f"{resource.name}.{row['identifier']}.{field}: unresolved reference {value!r}")
                    target_row = target_values[value]
                    if "rose_identifier" in resource.fields and "rose_identifier" in target.fields and row.get("rose_identifier") != target_row.get("rose_identifier"):
                        raise TableCheckError(f"{resource.name}.{row['identifier']}.{field}: reference {value!r} belongs to another rose")


def check_directory(directory: Path) -> None:
    models = _validate_models(directory)
    resources = _validate_data(directory, models)
    _validate_references(resources)


def check_directory_report(directory: Path) -> dict:
    """Return a stable machine-readable result for one directory."""
    try:
        check_directory(directory)
    except TableCheckError as error:
        return {
            "status": "error",
            "directory": str(directory),
            "errors": [{"message": str(error)}],
        }
    return {"status": "ok", "directory": str(directory), "errors": []}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check table-first model and data TSVs")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--format", choices={"text", "json"}, default="text")
    args = parser.parse_args(argv)
    report = check_directory_report(args.directory)
    if args.format == "json":
        print(json.dumps(report, indent=2))
    elif report["status"] == "ok":
        print(f"OK: checked {args.directory}")
    else:
        print(f"ERROR: {report['errors'][0]['message']}", file=sys.stderr)
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
