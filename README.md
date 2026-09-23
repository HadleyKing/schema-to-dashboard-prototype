# Schema-to-Dashboard Prototype

A working Django and React example derived from
[`project-template`](https://github.com/HadleyKing/project-template). Table-first
rose definitions are validated, imported into related Django models, exposed
through a REST API, and rendered as an interactive dashboard.

## Current Slice

- Six rose records, seven amendments, and four disease observations
- TSV model and record validation before database writes
- JSON Schema compilation from the same model tables
- Related Django models with conditional and cross-record validation
- Readable API endpoints under `/api/`
- Responsive React tables with search, location filtering, and linked summaries
- Deterministic JSON export for static publishing

## Run It

Follow the [current quick start](docs/setup.md#current-repository-quick-start).
The key application commands are:

```bash
cd server
.venv/bin/python manage.py migrate
.venv/bin/python manage.py import_rose_garden --replace
.venv/bin/python manage.py export_rose_garden
.venv/bin/python manage.py runserver
```

In another terminal:

```bash
npm --prefix client install
npm --prefix client run dev
```

## Documentation

- [Build log](docs/build-log.md): each transformation from template to example
- [Table format](docs/table-format.md): model, validation, and relationship contract
- [Setup](docs/setup.md): current quick start plus preserved template creation notes
- [Extending the template](docs/extending.md): generic app boundaries

## Verification

```bash
python3 -m unittest discover -s tests -v
(cd server && .venv/bin/python manage.py check)
(cd server && .venv/bin/python manage.py test)
npm --prefix client run lint
npm --prefix client run build
git diff --check
```
