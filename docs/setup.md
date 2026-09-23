# Project Creation Notes

## Current Repository Quick Start

The detailed project-creation notes below record how the template was assembled.
They preserve design history but contain examples superseded by the current
code. Use this section to run the repository in its current form.

### Install Dependencies

From the repository root:

```bash
python3 -m venv server/.venv
server/.venv/bin/python -m pip install --upgrade pip
server/.venv/bin/python -m pip install -r server/requirements.txt
cp client/.env.example client/.env
npm --prefix client install
```

### Choose a Database

For SQLite development, do not create `server/.secrets`. Django will create
`server/db.sqlite3` when migrations run.

For PostgreSQL on Linux, create the application role and database first:

```bash
sudo -u postgres createuser --pwprompt dashboard_app
sudo -u postgres createdb --owner=dashboard_app dashboard_app
cp server/.secrets.example server/.secrets
```

Set `DB_PASSWORD` in `server/.secrets` to the password entered during
`createuser`. Confirm the account can connect before running Django:

```bash
psql --host=localhost --username=dashboard_app --dbname=dashboard_app
```

### Initialize and Run

```bash
cd server
.venv/bin/python manage.py migrate
.venv/bin/python manage.py import_rose_garden --replace
.venv/bin/python manage.py export_rose_garden
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver
```

In another terminal:

```bash
npm --prefix client run dev
```

Current development URLs:

```text
React frontend:  http://localhost:5173/
Django API:      http://localhost:8000/api/
Django admin:    http://localhost:8000/api/admin/
Swagger:         http://localhost:8000/api/swagger/
ReDoc:           http://localhost:8000/api/redoc/
```

## Desired Template Repository Structure
```shell
project-template/
├── README.md
├── server/
│   ├── config/
│   ├── accounts/
│   ├── [APPS]/
│   ├── utilities/
│   ├── manage.py
│   ├── requirements.txt
│   ├── .env
│   └── .gitignore
└── client/
    ├── public/
    ├── src/
    ├── package.json
    ├── vite.config.js
    ├── .env
    └── .gitignore
```

## 1. Configure PostgreSQL (Linux)
To configure in PostgreSQL execute the following commands (or their equivilent on your implementation). Access the PostgreSQL interactive terminal (psql) as the admin or default `postgres` user:
```
sudo -u postgres psql  
```

Create a user and password for the project.  **Make sure to replace all bracketed items with your desired credentials**:
```
CREATE USER [DATABASE USER] WITH PASSWORD '[DATABASE PASSWORD]';
```

Create the database and asign to the postgres user:
```
CREATE DATABASE [DATABASE NAME];
ALTER DATABASE [DATABASE NAME] OWNER TO [DATABASE USER];
```

Grant Permissions to a Database: Grant database privileges using the PostgreSQL GRANT statement, then exit.
```
GRANT ALL PRIVILEGES ON DATABASE [DATABASE NAME] TO [DATABASE USER];

\q
```

*You may need to open port 5432 on your local postgresql instance's firewall, if the firewall is enabled.*

## 2. Connect Backend: Django + DRF + PostgreSQL
### Create Django backend
```mkdir project-template
cd project-template

mkdir server
cd server

python3 -m venv env
source env/bin/activate
pip install --upgrade pip
```
### Install other required packages
```
pip install django djangorestframework psycopg2-binary django-cors-headers drf-yasg python-dotenv
```
*Optional later*:
```
pip install gunicorn whitenoise
```
Create a `requirements.txt`:
```
pip freeze > requirements.txt
```

### Start Django project and apps
```
django-admin startproject config .
python manage.py startapp accounts
python manage.py startapp [INSTALLED_APP]
mkdir -p utilities/json_schemas/0.1
```
Expected backend tree:
```
server/
├── accounts/
│   ├── apis.py
│   ├── apps.py
│   ├── selectors.py
│   ├── services.py
│   └── urls.py
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── [INSTALLED_APP]/
│   ├── admin.py
│   ├── apis.py
│   ├── apps.py
│   ├── models.py
│   ├── selectors.py
│   ├── services.py
│   └── urls.py
├── utilities/
│   ├── schema_maker.py
│   ├── schema2model.py
│   └── json_schemas/
├── manage.py
└── requirements.txt
```
## 3. Backend settings
### Using Django's Built-in Utility
Django already includes a helper function to generate a valid SECRET_KEY:
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### `server/.secrets` file
Create a `.secrets` file for Django:
```
touch .secrets
```

Use the output from the `get_random_secret_key` command above for the `SECRET_KEY`, and the database information 
```
[DJANGO_SETTINGS]
INSTALLED_APPS=[project-named-module]
SECRET_KEY=dev-secret-key
DEBUG=True

[DATABASE]
DB_NAME=[DATABASE NAME]
DB_USER=[DATABASE USER]
DB_PASSWORD=[DATABASE PASSWORD]
DB_HOST=localhost
DB_PORT=5432

[SERVER]
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:5173
SERVER_VERSION=BETA
DASHBOARD_URL=http://localhost:3000
SCHEMA_VERSION=v1.11
```

### Update `config/settings.py`

To use the `.secrets` file you should replace the `settings.py` file in the `config` directory with this:
``` python
#!/usr/bin/env python
# config/manage.py

"""
Django settings for config project.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/topics/settings/

For the full list of settings and their values, see
https://docs.djangoproject.com/en/5.2/ref/settings/
"""

import os
import sys
import configparser
from django.core.management.utils import get_random_secret_key

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Reading and populating secrets and instance specific information
secrets = configparser.ConfigParser()

# Try reading `.secrets`, fallback to environment variables
secrets_file_path = os.path.join(BASE_DIR, ".secrets")

# Handle missing DJANGO_SETTINGS settings gracefully
if os.path.exists(secrets_file_path):
    secrets.read(secrets_file_path)
    SECRET_KEY = secrets.get("DJANGO_SETTINGS", "SECRET_KEY", fallback=None)
else:
    # Handle missing SECRET_KEY in CI (GitHub Actions)
    SECRET_KEY = (
        secrets.get("DJANGO_SETTINGS", "SECRET_KEY", fallback=None)
        or os.getenv("SECRET_KEY")
        or get_random_secret_key()  # Fallback to a random key in CI
    )
DEBUG = secrets.getboolean("DJANGO_SETTINGS", "DEBUG", fallback=None)
APPS  = secrets.get("DJANGO_SETTINGS", "INSTALLED_APPS", fallback=None)

# Handle missing SERVER settings gracefully
CORS_ALLOWED_ORIGINS = secrets.get("SERVER", "CORS_ALLOWED_ORIGINS", fallback="http://localhost:3000").split(",")
DEBUG = secrets.getboolean("SERVER", "DEBUG", fallback=True)
ALLOWED_HOSTS = secrets.get("SERVER", "ALLOWED_HOSTS", fallback="localhost").split(",")
VERSION = secrets.get("SERVER", "SERVER_VERSION", fallback="BETA")
PUBLIC_HOSTNAME = secrets.get("SERVER", "DASHBOARD_URL", fallback="http://localhost:3000/")
SCHEMA_VERSION = secrets.get("SERVER", "SCHEMA_VERSION", fallback="v1.11")
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "").split(",")

# Handle missing DATABASE settings gracefully
ENGINE=secrets.get("DATABASE", "ENGINE", fallback="django.db.backends.postgresql")
NAME=secrets.get("DATABASE", "DB_NAME", fallback="dashboard_app")
USER=secrets.get("DATABASE", "DB_USER", fallback="postgres")
PASSWORD=secrets.get("DATABASE", "DB_PASSWORD", fallback="postgres")
HOST=secrets.get("DATABASE", "DB_HOST", fallback="localhost") # Or your PostgreSQL server
PORT=secrets.get("DATABASE", "DB_PORT", fallback="5432") # Default PostgreSQL port

DATABASES = {
    'default': {
        'ENGINE': ENGINE,
        'NAME': NAME,
        'USER': USER,
        'PASSWORD': PASSWORD,
        'HOST': HOST,
        'PORT': PORT
    }
}

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "rest_framework",
    "corsheaders",
    "drf_yasg",

    "accounts.apps.AccountsConfig",
]

if APPS != None:
    INSTALLED_APPS.extend(APPS.split(','))

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [os.path.join(BASE_DIR, "templates")],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
}

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SWAGGER_SETTINGS = {
    "SECURITY_DEFINITIONS": {
        "Bearer": {"type": "apiKey", "name": "Authorization", "in": "header"}
    },
    "DEEP_LINKING": True,
}
```

### Miograte the DB and create a superuser
Only do an initial migration becasue there are no models yet... 
```
python manage.py migrate
python manage.py createsuperuser
```

Example superuser setup below. Replace these values with those for your superuser.
```
$: python manage.py createsuperuser
Username (leave blank to use [current username]): USERNAME
Email address: USERNAME@USER_DOMAIN.TLD
Password: ******
Password (again): ******
Superuser created successfully.
```

## 4. Backend URL wiring
create the top level URL file. This is where Swagger is defined, as well as the base URL structure for the project. 

``` python
#!/usr/bin/env python
# config/urls.py

from django.contrib import admin
from django.urls import path, include, re_path
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

schema_view = get_schema_view(
    openapi.Info(
        title="Template API",
        default_version="v1",
        description="Django REST API template",
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("[INSTALLED_APPS].urls")),
    path("swagger/", schema_view.with_ui("swagger", cache_timeout=0), name="schema-swagger-ui"),
    path("redoc/", schema_view.with_ui("redoc", cache_timeout=0), name="schema-redoc"),
    re_path(r"^swagger(?P<format>\.json|\.yaml)$", schema_view.without_ui(cache_timeout=0)),
]
```
## 5. App conventions
### accounts/

Use this for authentication related APIs only.

No models unless absolutely necessary.
```
accounts/
├── apis.py        # login/logout/me
├── selectors.py   # user lookup
├── services.py    # auth actions
└── urls.py        # /api/auth/

```
### INSTALLED_APPS/

Use this for schema-driven domain data.
```
INSTALLED_APP/
├── models.py      # generated or semi-generated models
├── apis.py        # DRF ViewSets
├── selectors.py   # reads
├── services.py    # writes
└── urls.py        # router registration
```

## 6. Frontend: Vite + React + Redux Toolkit

From repo root:
```
npm create vite@latest client -- --template react
cd client
npm install
npm install @reduxjs/toolkit react-redux axios react-router-dom antd
```

## 7. Frontend structure

Use this structure:
```
client/
├── public/
│   ├── avatar.png
│   ├── favicon.png
│   └── springBack.jpg
└── src/
    ├── App.jsx
    ├── App.css
    ├── index.css
    ├── main.jsx
    ├── routes.jsx
    ├── store.js
    ├── components/
    │   ├── Layout.jsx
    │   ├── PrivateRoute.jsx
    │   └── SiteFooter.jsx
    ├── pages/
    │   ├── Home.jsx
    │   ├── Login.jsx
    │   ├── Dashboard.jsx
    │   ├── ProfilePage.jsx
    │   ├── Roses.jsx
    │   └── Uploader.jsx
    ├── services/
    │   ├── api.js
    │   ├── account.service.js
    │   └── rose.service.js
    ├── slices/
    │   ├── accountSlice.js
    │   └── roseSlice.js
    ├── schemas/
    │   └── rose_model.json
    └── utils/
        ├── axiosConfig.js
        ├── schemaAndTables.js
        ├── tableSettings.js
        └── utilityFunctions.js
```

## 8. Frontend environment
```
client/.env
VITE_API_BASE_URL=http://127.0.0.1:8000/api/
```

## 9. Axios setup
`src/services/api.js`

```
import axios from "axios";

const api = axios.create({
    baseURL: import.meta.env.VITE_API_BASE_URL,
    withCredentials: true,
});

export default api;
```

## 10. Redux store
`src/store.js`
```
import { configureStore } from "@reduxjs/toolkit";

import accountReducer from "./slices/accountSlice";
import roseReducer from "./slices/roseSlice";

export const store = configureStore({
    reducer: {
        account: accountReducer,
        roses: roseReducer,
    },
});
```
## 11. Main React entry
`src/main.jsx`
```
import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { Provider } from "react-redux";

import "antd/dist/reset.css";

import App from "./App.jsx";
import { store } from "./store";

import "./index.css";

ReactDOM.createRoot(document.getElementById("root")).render(
    <React.StrictMode>
        <Provider store={store}>
            <BrowserRouter>
                <App />
            </BrowserRouter>
        </Provider>
    </React.StrictMode>
);
```

## 12. Global CSS
`src/index.css`

```
:root {
    --gg-primary: #A8C686;
    --gg-secondary: #7FA36B;

    --gg-pink: #F4B6C2;
    --gg-lavender: #CDB7E9;
    --gg-yellow: #F6D97A;
    --gg-peach: #F7C8A3;

    --gg-bg: #FAF7F2;
    --gg-surface: #FFFDF9;
    --gg-border: #DDE6D5;

    --gg-text: #3F4A3C;
    --gg-text-muted: #7B8574;
}

body {
    margin: 0;
    min-height: 100vh;

    background-image: url("/springBack.jpg");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
    background-color: var(--gg-bg);

    color: var(--gg-text);
}
```

## 13. Development run commands

Backend:
```
cd server
source env/bin/activate
python manage.py runserver
```

Frontend:
```
cd client
npm run dev
```
URLs:
```
Django API:      http://127.0.0.1:8000/api/
Django admin:    http://127.0.0.1:8000/admin/
Swagger:         http://127.0.0.1:8000/swagger/
React frontend:  http://localhost:5173/
```

## 14. Template MVP checklist

Minimum “done” state:
```
[ ] server/ and client/ folders exist
[ ] Django runs with PostgreSQL
[ ] admin login works
[ ] Swagger loads
[ ] accounts app exists
[ ] [INSTALLED_APPS] app exists
[ ] React/Vite runs
[ ] Redux store configured
[ ] Axios configured
[ ] accountSlice exists
[ ] roseSlice exists
[ ] BrowserRouter wired
[ ] Ant Design installed
[ ] global palette in index.css
[ ] frontend can call backend /api/
```

## 15. Generator workflow later

Keep generation separate:
```bash
utilities/schema_maker.py      # spreadsheet → JSON Schema
utilities/schema2model.py      # JSON Schema → Django model
future model2api.py            # Django model → serializer/ViewSet/router
```
Order:
```
schema generation
↓
model generation
↓
makemigrations / migrate
↓
API generation
↓
frontend integration
```
