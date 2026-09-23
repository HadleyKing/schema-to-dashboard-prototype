# Extending the Template

Add project-specific behavior in a Django app rather than in `accounts` or
`config`. This keeps future template updates separable from domain changes.

## Add a Server App

From the repository root:

```bash
cd server
.venv/bin/python manage.py startapp records
```

Use the following module boundaries when they are useful:

- `models.py` defines persistence and database constraints.
- `services.py` performs writes and coordinates business rules.
- `selectors.py` contains reusable read queries.
- `serializers.py` validates API input and shapes output.
- `apis.py` handles HTTP behavior.
- `urls.py` exposes the app beneath `/api/`.
- `tests/` verifies models, services, and API behavior.

Register the app in `server/config/settings.py` and include its URLs from
`server/config/urls.py`. Create and review migrations before applying them:

```bash
.venv/bin/python manage.py makemigrations
.venv/bin/python manage.py migrate
.venv/bin/python manage.py test
```

## Add Client Features

Group project-specific pages, components, services, and state by feature when
possible. Keep the shared Axios client in `client/src/services/api.js` so all
authenticated requests use the same token handling.

After each vertical slice, verify both applications:

```bash
(cd server && .venv/bin/python manage.py test)
npm --prefix client run lint
npm --prefix client run build
```
