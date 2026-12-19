# Development environment

## Prerequisites

- Python 3 installed (the project uses Python 3.14).
- Git.

## Installation

```bash
# clone the repository
git clone <repository-url> finanpy
cd finanpy

# create the virtual environment
python -m venv .venv

# activate (Windows PowerShell)
.venv\Scripts\Activate.ps1

# activate (Linux/macOS)
source .venv/bin/activate

# install dependencies
pip install -r requirements.txt
```

On Linux/macOS, use `python3` instead of `python` if `python` is not available.

## Running

```bash
# apply migrations
python manage.py migrate

# create an admin user (optional)
python manage.py createsuperuser

# start the development server
python manage.py runserver
```

The application is available at `http://127.0.0.1:8000/` and the admin at `http://127.0.0.1:8000/admin/`.

## Docker (optional)

Day-to-day development stays on `.venv` + `runserver`. Docker (Sprint 10) runs the system without a local Python, for another machine, a demo or as the base for a deploy. It needs Docker Desktop running.

| Command | What it does |
|---|---|
| `docker compose up --build` | Build the image and start at `http://localhost:8000/` |
| `docker compose up -d` / `down` | Start in the background / stop (the database is kept) |
| `docker compose down -v` | Stop and delete the database volume |
| `docker compose exec web python manage.py createsuperuser` | Run a management command in the container |
| `docker compose exec -e SQLITE_PATH= web python manage.py test` | Run the tests in the container (Python 3.14 of the image) |

- `Dockerfile`: `python:3.14-slim`, `pip install -r requirements.txt` (pip reads the UTF-16 file by its BOM), `collectstatic` into `STATIC_ROOT` (`staticfiles/`, ignored by git), then `migrate` + `runserver 0.0.0.0:8000` on start.
- `docker-compose.yml`: service `web`, port 8000, the SQLite database in the named volume `finanpy_data` mounted at `/app/data` (`SQLITE_PATH=/app/data/db.sqlite3`). It is a separate database from the local `db.sqlite3`.
- The code is copied into the image (no bind mount): rebuild with `--build` after changes.
- Settings read `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` and `SQLITE_PATH` from the environment (`os.environ`, no python-dotenv). Compose fills them from `.env` (see `.env.example`) or its defaults; locally, the defaults in `core/settings.py` already suit development.
- E-mail (Sprint 17) reads `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` and `SITE_URL` from the environment and builds `MAILERS['default']` (Django 6.1). In development the backend defaults to the **console**, so `runserver` prints the e-mails (including verification links) instead of sending them; a real SMTP/MAILERS setup is only needed in production.
- Rate limiting cache (Sprint 18, RNF28): `CACHES` is a `DatabaseCache` on the `finanpy_cache` table. The `core.0001` migration creates it automatically (it calls `createcachetable`), so tests, new environments and deploys are ready out of the box; if it ever needs to be created manually, run `python manage.py createcachetable finanpy_cache`. Behind Caddy in production, set `BEHIND_PROXY=1` so the rate limits and login lockout see the client's real IP.
- Review requests (Sprint 19): the admin moderates reviews with the "Aprovar"/"Rejeitar" actions (both record `moderated_at`). To invite reviews, schedule `python manage.py send_review_requests` (e.g., a daily cron in production; `--dry-run` previews who would get the e-mail). It e-mails each eligible user once, in the profile language, and never sends to users who chose "Não perguntar mais".
- `.dockerignore` keeps `.venv`, `.env`, `db.sqlite3`, `.git`, caches and `agents/` out of the image.

## Tests

```bash
python manage.py test                                   # all tests
python manage.py test accounts                          # one app
python manage.py test accounts.tests.SomeTest.test_x    # single test
```

### Coverage

`coverage` is a development tool and is not listed in `requirements.txt`. The configuration is in `.coveragerc` at the project root (branch coverage; `.venv`, migrations, `manage.py`, `core/asgi.py` and `core/wsgi.py` are omitted). The minimum coverage defined in the PRD is 80%.

```bash
pip install coverage
coverage run manage.py test
coverage report -m
```

## Translations (gettext)

Portuguese is the source language of every text; English (`en-gb`) is a translation in `locale/en_GB/LC_MESSAGES/django.po`, compiled to `django.mo`. Both files are versioned. `makemessages` and `compilemessages` need the GNU gettext tools, a development tool that is not listed in `requirements.txt`:

- Windows: install the "gettext-iconv-windows" package (by mlocati; it goes to `C:\Program Files\gettext-iconv\bin`) and open a new terminal so `msgfmt` is on the `PATH`.
- Linux: `sudo apt install gettext`. macOS: `brew install gettext`.

```bash
python manage.py makemessages -l en_GB --ignore=.venv   # extract the marked texts into the .po
python manage.py compilemessages --ignore=.venv         # compile the .po into the .mo
```

After changing or adding a text, run `makemessages`, translate the new `msgid` entries in the `.po` and run `compilemessages`. Commit both the `.po` and the `.mo` (the `.gitignore` ignores `*.mo` except under `locale/`). Without the `.mo`, the English pages show the Portuguese texts.

## Lint (PEP 8)

`ruff` is a development tool and is not listed in `requirements.txt`. The configuration is in `ruff.toml` at the project root (line length 79, rules `E`, `W`, `F`, `I` and `Q` with single quotes).

```bash
pip install ruff
ruff check .
```

## Useful commands

| Command | Purpose |
|---|---|
| `python manage.py makemigrations <app>` | Generate migrations for an app |
| `python manage.py migrate` | Apply migrations |
| `python manage.py createsuperuser` | Create an admin user |
| `python manage.py test` | Run the automated tests |
| `coverage run manage.py test` | Run the tests and measure coverage |
| `coverage report -m` | Show the coverage report with the missing lines |
| `ruff check .` | Check PEP 8, imports and quotes |
| `python manage.py makemessages -l en_GB --ignore=.venv` | Update the English translation file |
| `python manage.py compilemessages --ignore=.venv` | Compile the translations |
| `pip freeze > requirements.txt` | Update the dependency list, then remove `ruff` and `coverage` from it (they are dev tools; the Docker image installs this file) |

## Files ignored by git

The `.gitignore` already ignores, among others: `.venv/`, `__pycache__/`, `*.pyc`, `db.sqlite3`, `.env`, `.coverage`, `htmlcov/` and `staticfiles/`.
