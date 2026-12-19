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

Day-to-day development stays on `.venv` + `runserver`. Docker (Sprint 10) runs the system without a local Python, for another machine or a demo. It needs Docker Desktop running. Production uses the same image with `docker-compose.prod.yml` (gunicorn + PostgreSQL + Caddy, Sprint 20): see [deploy.md](deploy.md).

| Command | What it does |
|---|---|
| `docker compose up --build` | Build the image and start at `http://localhost:8000/` |
| `docker compose up -d` / `down` | Start in the background / stop (the database is kept) |
| `docker compose down -v` | Stop and delete the database volume |
| `docker compose exec web python manage.py createsuperuser` | Run a management command in the container |
| `docker compose exec -e SQLITE_PATH= web python manage.py test` | Run the tests in the container (Python 3.14 of the image) |

- `Dockerfile` (Sprint 20): `python:3.14-slim`, `pip install -r requirements.txt`, `collectstatic` into `STATIC_ROOT` (`staticfiles/`, ignored by git; hashed and compressed by whitenoise), a non-root `finanpy` user and a `HEALTHCHECK` on `/health/`. Its `CMD` runs `migrate` + `createcachetable` + `gunicorn` (`WEB_CONCURRENCY` workers, default 3).
- `docker-compose.yml` (development): service `web`, port 8000, overrides the command with `migrate` + `runserver`, forces `DEBUG=True` and keeps the SQLite database in the named volume `finanpy_data` mounted at `/app/data` (`SQLITE_PATH=/app/data/db.sqlite3`). It is a separate database from the local `db.sqlite3`.
- The image runs as the non-root `finanpy` user. A `finanpy_data` volume created before Sprint 20 holds a database owned by root; if the container cannot write to it, fix the owner once with `docker compose run --rm --user root web chown -R finanpy:finanpy /app/data` (or start over with `docker compose down -v`).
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

`coverage` is a development tool and is not listed in `requirements.txt`. The configuration is in `.coveragerc` at the project root (branch coverage; `.venv`, migrations, `manage.py`, `core/asgi.py` and `core/wsgi.py` are omitted). The minimum coverage defined in the PRD is 80%: `fail_under = 80` makes `coverage report` fail below it (the CI uses it).

The tests run with `core.test_runner.FinanpyTestRunner` (`TEST_RUNNER`), which swaps whitenoise's manifest storage for the plain `StaticFilesStorage`: the manifest only exists after `collectstatic`, which the tests do not run.

## CSS (Tailwind standalone CLI)

The CSS is compiled, not loaded from a CDN (PRD RNF23). The source is `static/src/app.css` (color tokens, `@font-face` of the Inter fonts in `static/fonts/`, and the design system classes); the output `static/css/app.css` is **versioned**, like the `.mo` files, so the system runs without the CLI. `base.html` loads it with `{% static 'css/app.css' %}`. `collectstatic` skips `static/src/` (`core.staticfiles.FinanpyStaticFilesConfig`).

The compiler is the Tailwind **standalone CLI**, a single binary (no Node, not in `requirements.txt`). Download it from the official release page, [github.com/tailwindlabs/tailwindcss/releases](https://github.com/tailwindlabs/tailwindcss/releases), using the version pinned in `.github/workflows/ci.yml` (`TAILWIND_VERSION`, today `v4.3.5`), and keep it **outside the repository**:

- Windows: `tailwindcss-windows-x64.exe`
- Linux: `tailwindcss-linux-x64` (`chmod +x`); macOS: `tailwindcss-macos-arm64` or `-x64`

From the project root:

```bash
tailwindcss -i static/src/app.css -o static/css/app.css --minify            # compile once
tailwindcss -i static/src/app.css -o static/css/app.css --watch             # recompile on save (development)
```

The CLI reads the classes from `templates/` and from the apps' Python code (widget classes in `core/forms.py`, `reviews/forms.py`), as listed in the `@source` lines of `static/src/app.css`; it never scans `.venv` or the docs. Recompile and commit `static/css/app.css` whenever a template gains a new class or `static/src/app.css` changes: the CI compiles it again with the same version and fails if the versioned file differs. A class missing from the compiled CSS simply has no effect, so check new screens in both light and dark modes after compiling.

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
| `pip freeze` | List the installed versions to update `requirements.txt` by hand (UTF-8, one `package==version` per line). Do not add `ruff` or `coverage` (dev tools; the Docker image installs this file). In Windows PowerShell 5, `pip freeze > requirements.txt` writes UTF-16: avoid it or use `pip freeze \| Out-File -Encoding utf8 requirements.txt` |
| `tailwindcss -i static/src/app.css -o static/css/app.css --minify` | Recompile the CSS (see "CSS" above) |
| `python manage.py collectstatic --noinput` | Collect the static files into `staticfiles/` (as the Docker image does) |

## Files ignored by git

The `.gitignore` already ignores, among others: `.venv/`, `__pycache__/`, `*.pyc`, `db.sqlite3`, `.env`, `.coverage`, `htmlcov/` and `staticfiles/`.
