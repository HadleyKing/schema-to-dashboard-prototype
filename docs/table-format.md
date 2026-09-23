# Schema-to-Dashboard Prototype

This repository explores a table-first workflow for creating a data-backed dashboard. Subject matter experts define models and records in spreadsheets or TSV files. A compiler can translate those tables into JSON Schema, validation rules, application configuration, forms, related-record controls, and reproducible exports.

The tables are the source of modification. Users should not need to edit generated JSON, Python, database migrations, or React components when changing a model.

## Table Pairs

Each resource has two tables:

- `<name>_model.tsv` defines fields and validation behavior.
- `<name>_data.tsv` contains records matching that model.

The [rose garden example](examples/rose-garden/) contains three related resources:

- `rose`: a plant in the garden;
- `amendment`: a planned or completed action that enhances a rose; and
- `disease`: a disease observation that may reference several amendments used for treatment or follow-up.

The example is synthetic and intended only to exercise the schema workflow.

## Model Table

A model table contains one row per field.

| Column | Meaning |
| --- | --- |
| `required` | Use `yes` only for fields that are always required. Leave blank otherwise. |
| `column` | Stable machine-readable field name using `snake_case`. |
| `data_type` | Item type: `string`, `integer`, `float`, `boolean`, `date`, or `enumeration`. |
| `references` | Optional target in `model.column` form, such as `rose.identifier`. |
| `description` | Human-readable definition displayed in documentation and forms. |
| `example_value` | One realistic value in the serialized table format. |
| `enumerations` | Comma-separated allowed values for an `enumeration`. |
| `multi_value_delimiter` | When populated, the field is an array serialized with this delimiter. Use the pipe character by default. |
| `required_when` | Optional condition that makes the field required. |
| `notes` | Additional guidance that is not part of the field definition. |

### Required Fields

An unconditional field uses `yes`:

```text
yes | identifier | string
```

Blank `required` means optional unless `required_when` is populated. Do not populate both `required` and `required_when` on the same row.

### Conditional Requirements

Use `required_when` to describe a condition in a single cell.

Binary condition:

```text
field|operator|value
```

Unary condition:

```text
field|operator
```

For example, `resolved_date` becomes required only when `state` is `resolved`:

| required | column | data_type | required_when |
| --- | --- | --- | --- |
| _(blank)_ | `resolved_date` | `date` | See condition below. |

```text
state|equals|resolved
```

Initial operators are `equals`, `not_equals`, `contains`, and `not_empty`. Field names and condition values cannot contain `|` in the initial format.

### References

A reference points to an identifier in another model:

| column | data_type | references |
| --- | --- | --- |
| `rose_identifier` | `string` | `rose.identifier` |

The compiler should verify that the target model and field exist. Record validation should verify that each referenced identifier exists.

### Multiple Values

The presence of `multi_value_delimiter` determines cardinality:

- blank delimiter: one scalar value;
- populated delimiter: an array of values;
- populated delimiter plus `references`: an array of references.

For example, a disease can reference multiple amendments without requiring users to create a join table:

| column | data_type | references | example_value | multi_value_delimiter |
| --- | --- | --- | --- | --- |
| `amendment_identifiers` | `string` | `amendment.identifier` | Two amendment IDs | pipe character |

The data table stores the relationship in one cell:

```text
AMD-001|AMD-002
```

The compiler should interpret this as an array of unique string references. For the initial prototype, individual values cannot contain the selected delimiter.

## Data Table

Data headers must exactly match model `column` values. Recommended conventions:

- Serialize identifiers as strings even when they contain only digits.
- Use ISO dates in `YYYY-MM-DD` format.
- Use lowercase `true` and `false` for booleans.
- Use enumeration values exactly as written in the model.
- Leave optional values empty rather than using sentinel text such as `N/A`.
- Ensure references resolve to existing records.
- For multi-value fields, split values with the declared delimiter and do not add spaces around it.

## Cross-Record Rules

Some rules require more than field-level JSON Schema validation. The example expects the application to verify that:

- every amendment and disease references an existing rose;
- every disease amendment reference resolves to an existing amendment;
- amendments linked to a disease belong to the same rose;
- duplicate values are rejected in multi-reference fields;
- `completed_date` is present when an amendment has `completed=true`; and
- `resolved_date` is present when a disease has `state=resolved`.

## Example Files

The source workbook and deterministic TSV exports are under [`examples/rose-garden/`](examples/rose-garden/). The data intentionally includes completed and planned amendments, resolved and active diseases, an untreated suspected disease, and multiple amendments linked to one disease.

## Checking Tables

Run the checker before compiling or loading an application:

```bash
python tools/check_tables.py examples/rose-garden
python tools/check_tables.py examples/rose-garden --format json
python tools/compile_schemas.py examples/rose-garden --output generated-schemas
python -m unittest discover -s tests -v
```

The checker validates model definitions, data headers, primitive values, enums,
conditional requirements, duplicate identifiers, references, and same-rose
relationship integrity. JSON output has stable `status`, `directory`, and
`errors` fields for later workflow integration. It reports the first actionable
error at this stage. The checker is intentionally standard-library-only.

The compiler validates model definitions and writes one Draft 2020-12 JSON
Schema per resource. References are retained as `x-reference` annotations for
the relationship-aware application layer; cross-record and same-rose rules
remain outside JSON Schema.
