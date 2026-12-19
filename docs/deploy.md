# Deploy to production

How to put Finanpy in production (PRD US30, RNF20–RNF27, section 8.5) and keep it running: server, DNS, production `.env`, e-mail, first start, scheduled jobs, data migration from SQLite, backups and restore.

## Production stack

| Piece | What it is |
|---|---|
| `web` | The project's Docker image (`Dockerfile`): `gunicorn core.wsgi` with `WEB_CONCURRENCY` workers (default 3). On start it runs `migrate` and `createcachetable`. Static files (compiled CSS and Inter fonts) are served by whitenoise, hashed and compressed. Healthcheck on `/health/`. Runs as the non-root `finanpy` user. |
| `db` | `postgres:17`, data in the `postgres_data` volume, healthcheck with `pg_isready`. Not published outside the Compose network. |
| `caddy` | `caddy:2` reverse proxy with automatic HTTPS (Let's Encrypt), ports 80/443, certificates in the `caddy_data` volume. Configured by the `Caddyfile` (`DOMAIN` → `web:8000`). |

Everything is described in `docker-compose.prod.yml` and configured by the `.env` file on the server (never versioned).

## 1. Server

- A Linux server (e.g., Ubuntu 24.04 LTS) with at least 1 vCPU, 1 GB of RAM (2 GB is more comfortable for the image build) and 20 GB of disk.
- Docker Engine with the Compose plugin: follow [docs.docker.com/engine/install](https://docs.docker.com/engine/install/). Check with `docker compose version`.
- A non-root user in the `docker` group to run the deploy (e.g., `deploy`), SSH by key only.
- Firewall: allow only 22 (SSH), 80 and 443 (TCP) and 443/UDP (HTTP/3). For example, with `ufw`: `ufw allow OpenSSH`, `ufw allow 80/tcp`, `ufw allow 443`, `ufw enable`.
- Limit the size of the container logs (Docker keeps them forever by default) in `/etc/docker/daemon.json`, then `sudo systemctl restart docker`:

  ```json
  { "log-driver": "json-file", "log-opts": { "max-size": "10m", "max-file": "5" } }
  ```

## 2. DNS

At the domain's DNS provider, create an `A` record (and `AAAA`, if the server has IPv6) for the chosen name, e.g. `finanpy.example.com`, pointing to the server's IP. Wait until `dig +short finanpy.example.com` returns the server's IP **before the first start**: Caddy needs it to get the certificate.

## 3. Code and production `.env`

```bash
sudo mkdir -p /opt/finanpy && sudo chown deploy: /opt/finanpy
git clone <repository URL> /opt/finanpy
cd /opt/finanpy
cp .env.example .env
chmod 600 .env
```

Edit `.env` (all variables are documented in `.env.example` and in PRD section 8.5). Production values:

| Variable | Value |
|---|---|
| `SECRET_KEY` | A new key: `python3 -c "import secrets; print(secrets.token_urlsafe(50))"`. The development key (and the `.env.example` placeholder) is refused with `DEBUG=False`: the system does not start (`ImproperlyConfigured`). |
| `DEBUG` | `False` (the `docker-compose.prod.yml` forces it anyway). |
| `ALLOWED_HOSTS` | The domain, e.g. `finanpy.example.com`. The first item is also the `Host` used by the image healthcheck, so do not use `*`. |
| `CSRF_TRUSTED_ORIGINS` | `https://finanpy.example.com` |
| `SITE_URL` | `https://finanpy.example.com` (links in e-mails sent outside a request, such as the review requests). |
| `ADMIN_URL` | A path of its own, hard to guess, e.g. `gestao-7f3k2/`. The admin no longer answers on `admin/`. |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | e.g. `finanpy`, `finanpy` and a long random password (`python3 -c "import secrets; print(secrets.token_urlsafe(32))"`). `POSTGRES_HOST`/`POSTGRES_PORT` are fixed to `db`/`5432` by the Compose file. |
| `EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` (required: Django 6.1's `check --deploy` refuses the console backend). |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | The SMTP provider's data (section 4). |
| `DEFAULT_FROM_EMAIL` | e.g. `Finanpy <nao-responda@finanpy.example.com>`, an address of the authenticated domain. It is also the sender of the error e-mails. |
| `CONTACT_EMAIL` | The contact address shown in the privacy policy, public footer and e-mails. |
| `ADMINS` | Who gets an e-mail on each error 500: `Name:email,Name:email`. |
| `LOG_LEVEL` | `INFO` (or `WARNING` for less output). |
| `WEB_CONCURRENCY` | gunicorn workers; `3` suits 1–2 vCPUs (rule of thumb: 2 × CPUs + 1). |
| `BEHIND_PROXY` | `True` (the Compose file forces it: the client IP comes from Caddy's `X-Forwarded-For`, so the login lockout and rate limits see the real IP). |
| `DOMAIN` | `finanpy.example.com` (used by Caddy for the certificate). |
| `SQLITE_PATH` | Leave empty (PostgreSQL is used whenever `POSTGRES_DB` is set). |

## 4. E-mail (SMTP, SPF, DKIM, DMARC)

Use a transactional e-mail provider (e.g., Amazon SES, Brevo, Mailgun, Postmark, Resend) or the SMTP of the domain's mailbox. Port `587` with `EMAIL_USE_TLS=True` is the usual setup.

Authenticate the sender's domain so the e-mails (confirmation, welcome, password reset, alerts) do not go to spam. The exact values come from the provider's panel; the records look like this:

| Record | Type | Example |
|---|---|---|
| SPF | `TXT` on the domain | `v=spf1 include:<provider's SPF domain> ~all` (only one SPF record per domain: merge the `include:`s if there is already one) |
| DKIM | `TXT` or `CNAME` on `<selector>._domainkey` | The public key or the `CNAME` given by the provider |
| DMARC | `TXT` on `_dmarc` | Start with `v=DMARC1; p=none; rua=mailto:dmarc@finanpy.example.com`; after a few weeks of clean reports, move to `p=quarantine` |

Check the records with the provider's verification and by sending a test to [mail-tester.com](https://www.mail-tester.com/) (score 9+), after the system is up (step 5): sign up with a real address, or run `docker compose -f docker-compose.prod.yml exec web python manage.py sendtestemail you@example.com`.

## 5. First start

```bash
cd /opt/finanpy
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps        # web and db "healthy", caddy "running"
docker compose -f docker-compose.prod.yml logs -f   # Ctrl+C to leave
```

The `web` container applies the migrations and creates the cache table before starting gunicorn. Caddy gets the certificate on the first HTTPS request (a few seconds).

Check the deploy configuration inside the container (it must show no issues):

```bash
docker compose -f docker-compose.prod.yml exec web python manage.py check --deploy
```

Create the administrator account (used for the review moderation in the admin, on `ADMIN_URL`):

```bash
docker compose -f docker-compose.prod.yml exec web python manage.py createsuperuser
```

> If you are migrating data from SQLite (section 7), do it **before** `createsuperuser`, on the empty database.

### Validation checklist (task 20.7.2)

- `http://finanpy.example.com` redirects to `https://`; the certificate is valid; `curl -sI https://finanpy.example.com` shows `Strict-Transport-Security` and `Content-Security-Policy`.
- `https://finanpy.example.com/health/` returns `{"status": "ok"}`.
- `https://finanpy.example.com/robots.txt` allows only `/`, `/terms/` and `/privacy/`.
- Sign up with a real address: the confirmation e-mail arrives, the link works and the welcome e-mail arrives.
- Password reset with a real address: the e-mail arrives and the link works.
- Login lockout: 5 wrong passwords for the same e-mail lock it for 15 minutes; the logs show the real client IP, not Caddy's.
- The first-access tutorial and the mobile sidebar work with the CSP active (no CSP errors in the browser console).
- The admin answers on `ADMIN_URL` and `/admin/` returns 404.
- An external uptime monitor (e.g., UptimeRobot, Better Stack, Healthchecks.io) polls `https://finanpy.example.com/health/` every 1–5 minutes and alerts by e-mail.
- An error 500 reaches the `ADMINS` by e-mail (for example, briefly stop the database with `docker compose -f docker-compose.prod.yml stop db`, open a page that reads data, then `start db`; `/health/` itself answers 503 without e-mailing).

## 6. Scheduled jobs (cron)

Create the backup script `/opt/finanpy/backup.sh` (section 8) and add to the `deploy` user's crontab (`crontab -e`):

```cron
# Daily database backup at 03:30, kept for 7 days and copied off the server.
30 3 * * * /opt/finanpy/backup.sh >> /home/deploy/finanpy-backup.log 2>&1
# Daily review request e-mails (PRD RF70) at 10:00.
0 10 * * * cd /opt/finanpy && docker compose -f docker-compose.prod.yml exec -T web python manage.py send_review_requests >> /home/deploy/finanpy-reviews.log 2>&1
```

`send_review_requests --dry-run` lists who would get the e-mail without sending it. Each user receives it only once; a failed send is retried on the next run.

## 7. Migrating data from SQLite

To bring the data of an existing SQLite database (e.g., the development `db.sqlite3` or the `finanpy_data` Docker volume) into the new PostgreSQL:

1. On the machine with the SQLite database, with the same code version as production, export the data (on Windows, first `$env:PYTHONUTF8=1` in PowerShell so the file is written in UTF-8):

   ```bash
   python manage.py dumpdata --natural-foreign --natural-primary \
     --exclude contenttypes --exclude auth.permission \
     --exclude admin.logentry --exclude sessions \
     --indent 2 -o finanpy-data.json
   ```

   Content types and permissions are recreated by `migrate`; sessions are not needed (everyone logs in again). The rate-limit cache is not exported (it is not a model).

2. Record the balances and counts before the move (the reference for step 5):

   ```bash
   python manage.py shell -c "from accounts.models import Account; [print(a.pk, a.user_id, a.currency, a.balance) for a in Account.objects.order_by('pk')]" > balances-before.txt
   python manage.py shell -c "from django.apps import apps; [print(m._meta.label, m.objects.count()) for m in apps.get_models()]" > counts-before.txt
   ```

3. Copy `finanpy-data.json` to the server and into the `web` container, on the **empty** database (first start done, no `createsuperuser` yet):

   ```bash
   scp finanpy-data.json deploy@finanpy.example.com:/opt/finanpy/
   cd /opt/finanpy
   docker compose -f docker-compose.prod.yml cp finanpy-data.json web:/app/data/finanpy-data.json
   ```

4. Load it (Django resets the PostgreSQL sequences at the end; the profile signal ignores loaded users, so profiles come from the file):

   ```bash
   docker compose -f docker-compose.prod.yml exec web python manage.py loaddata /app/data/finanpy-data.json
   ```

5. Check the balances and counts against step 2 (`diff` must show nothing):

   ```bash
   docker compose -f docker-compose.prod.yml exec -T web python manage.py shell -c "from accounts.models import Account; [print(a.pk, a.user_id, a.currency, a.balance) for a in Account.objects.order_by('pk')]" > balances-after.txt
   docker compose -f docker-compose.prod.yml exec -T web python manage.py shell -c "from django.apps import apps; [print(m._meta.label, m.objects.count()) for m in apps.get_models()]" > counts-after.txt
   diff balances-before.txt balances-after.txt
   diff counts-before.txt counts-after.txt
   ```

   (`auth.Permission` and `contenttypes.ContentType` counts may differ: they are recreated by `migrate`.) Then log in with a real user and compare the dashboard.

6. Delete the exported files (they hold personal data): `docker compose -f docker-compose.prod.yml exec web rm /app/data/finanpy-data.json` and `rm finanpy-data.json` on both machines.

## 8. Backups (PRD RNF27)

Daily `pg_dump` (custom format), kept for 7 days on the server and copied off the server.

`/opt/finanpy/backup.sh` (`chmod 700`):

```sh
#!/bin/sh
# Finanpy - daily PostgreSQL backup (docs/deploy.md).
set -eu
cd /opt/finanpy
mkdir -p backups
file="backups/finanpy-$(date +%Y-%m-%d).dump"
# pg_dump runs inside the db container, which has POSTGRES_USER/POSTGRES_DB.
docker compose -f docker-compose.prod.yml exec -T db \
  sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom' > "$file.tmp"
mv "$file.tmp" "$file"
# Keep 7 days on the server.
find backups -name 'finanpy-*.dump' -mtime +6 -delete
# Copy off the server (configure the destination once; see below).
rclone copy backups offsite:finanpy-backups --max-age 25h
```

Off-site copy: use any storage outside the server (object storage such as Backblaze B2, Amazon S3 or Cloudflare R2, or another machine). The example uses [rclone](https://rclone.org/) with a remote named `offsite` (`rclone config`); set a 7-day retention (lifecycle rule) on the bucket, or replace the line with an `rsync` to another server. The `backups/` folder is ignored by Docker (`.dockerignore`); keep it out of git as well (do not commit it).

Run it once by hand and check that the file is not empty: `./backup.sh && ls -lh backups/`.

## 9. Restore

### Test restore in a separate environment (monthly, task 20.7.3)

On another machine (or the same one, with another Compose project name so nothing touches production), with a copy of the repository, a `.env` with the same `POSTGRES_*` values and a backup file:

```bash
cd /path/to/finanpy-restore-test
docker compose -p finanpy-restore -f docker-compose.prod.yml up -d db
docker compose -p finanpy-restore -f docker-compose.prod.yml exec -T db \
  sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' < finanpy-2026-12-19.dump
docker compose -p finanpy-restore -f docker-compose.prod.yml up -d web
docker compose -p finanpy-restore -f docker-compose.prod.yml exec web python manage.py shell -c "from django.apps import apps; [print(m._meta.label, m.objects.count()) for m in apps.get_models()]"
docker compose -p finanpy-restore -f docker-compose.prod.yml exec web python manage.py shell -c "from accounts.models import Account; [print(a.pk, a.user_id, a.currency, a.balance) for a in Account.objects.order_by('pk')]"
```

Compare the counts and balances with production (same commands with the production project). `caddy` is not started, so no certificate is requested. Clean up with `docker compose -p finanpy-restore -f docker-compose.prod.yml down -v`.

### Restore in production

Only after an incident, with a known-good backup:

```bash
cd /opt/finanpy
docker compose -f docker-compose.prod.yml stop web
docker compose -f docker-compose.prod.yml exec -T db \
  sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' < backups/finanpy-2026-12-19.dump
docker compose -f docker-compose.prod.yml start web
```

## 10. Updates

```bash
cd /opt/finanpy
./backup.sh                                          # backup before every update
git pull
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

The new `web` container applies the pending migrations before starting. Merge to `main` only with the CI green (`.github/workflows/ci.yml`: lint, migrations, tests with coverage on PostgreSQL, `check --deploy`, compiled CSS and `.mo` up to date, image build).

## Notes

- HSTS: production sends `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`. The `preload` directive only allows a later submission to [hstspreload.org](https://hstspreload.org/); nothing is submitted automatically. Only submit the domain if every subdomain serves HTTPS.
- CSP: only resources of the site itself are allowed; inline `<script>`/`<style>` need `nonce="{{ csp_nonce }}"`. A new template with inline code without the nonce stops working in every environment (the policy is also active in development).
- `/health/` answers 503 when the database is down: Docker marks `web` as unhealthy and the external monitor alerts. These 503s are logged as warnings and do not e-mail the `ADMINS`.
