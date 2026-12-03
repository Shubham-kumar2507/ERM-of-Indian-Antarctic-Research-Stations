# Deploying the web application to Vercel

Vercel runs AntarcticaMS's Django web application as a serverless ASGI
function. It does **not** run the complete Docker Compose stack. Keep Antarctic
station deployments on persistent infrastructure; Vercel is suitable for the
HQ web interface and a demo.

## What you need

- A GitHub account with access to
  [this repository](https://github.com/Shubham-kumar2507/ERM-of-Indian-Antarctic-Research-Stations).
- A Vercel account.
- Vercel Postgres (Neon) with a pooled PostgreSQL connection URL.

The current Django models use standard PostgreSQL columns, so the Vercel web
function does not need the native GDAL/PostGIS libraries. TimescaleDB-specific
telemetry setup is not included in this serverless deployment; use a database
provider that explicitly offers the required extension and run
`init_timescaledb` only when that extension is available.

## 1. Create production services

1. Add Vercel Postgres to the project and use its pooled connection URL,
   `POSTGRES_URL`. The settings also accept `DATABASE_URL`,
   `POSTGRES_URL_NON_POOLING`, and `DATABASE_URL_UNPOOLED`.
2. Redis is optional. Without `REDIS_URL`, Vercel uses in-memory cache and
   Channels layers, which are local to a function instance and are not shared
   across instances.
3. If you need dataset, report, or photo uploads, provision S3-compatible object
   storage separately. Vercel's function filesystem is temporary; don't rely
   on local `MEDIA_ROOT` to retain uploaded files.
4. Save the database URL securely. Do not paste credentials into GitHub issues,
   source files, or this repository.

## 2. Import the GitHub project into Vercel

1. In Vercel, select **Add New → Project**.
2. Import `Shubham-kumar2507/ERM-of-Indian-Antarctic-Research-Stations`.
3. Leave the root directory as `.` and let Vercel detect Python/Django.
4. Use the `main` branch for production. The root `requirements.txt` installs
   the pinned-range dependencies from `requirements/base.txt`. Vercel installs
   its runtime dependencies from `pyproject.toml`; that list omits Redis client
   extras because the Vercel deployment uses in-memory backends.

The ASGI entrypoint is configured in `pyproject.toml`. Vercel detects Django's
`manage.py` and collects static assets during its build.

## 3. Add Vercel environment variables

Open **Project → Settings → Environment Variables**. Add these for Production;
add Preview values too if you want preview deployments to use separate secrets
and a separate database.

| Variable | Value |
|---|---|
| `DJANGO_SETTINGS_MODULE` | `config.settings.hq` |
| `STATION_MODE` | `hq` |
| `DJANGO_DEBUG` | `False` |
| `DJANGO_SECRET_KEY` | A new random secret; do not reuse the example value |
| `FIELD_ENCRYPTION_KEY` | A separate random secret; retain it securely to decrypt stored sensitive values |
| `POSTGRES_URL` | Vercel Postgres pooled connection URL (or use `DATABASE_URL`) |
| `REDIS_URL` | Optional Redis-protocol URL; omit it to use per-instance memory backends |

Generate each secret locally in PowerShell; run the command twice and use a
different result for each variable:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Vercel supplies deployment hostnames to Django's allowed-host and CSRF-origin
settings. If using a custom domain, also set:

- `DJANGO_ALLOWED_HOSTS` to the custom hostname, without `https://`.
- `DJANGO_CSRF_TRUSTED_ORIGINS` to the full origin, for example
  `https://antarctica.example.org`.

Do not set `DJANGO_ALLOWED_HOSTS=*` in production. After saving variables,
redeploy so the function receives them.

## 4. Deploy and migrate the database

1. Select **Deploy** in Vercel and wait for the build to finish.
2. On your computer, install the development requirements and Vercel CLI:

   ```powershell
   python -m pip install -r requirements/dev.txt
   npm install --global vercel
   vercel login
   vercel link
   ```

3. Apply Django migrations to the production database:

   ```powershell
   python scripts/manage_vercel.py
   ```

   The helper selects HQ/serverless settings, loads `.env.local`, and runs
   `migrate --noinput` by default. Vercel Secret values are write-only:
   `vercel env pull` and `vercel env run` cannot recover values that the CLI
   reports as unavailable. Put the exact Production values for
   `DJANGO_SECRET_KEY`, `FIELD_ENCRYPTION_KEY`, and `POSTGRES_URL` (or
   `DATABASE_URL`) in the ignored `.env.local` file before running the command.
   If a value is no longer available, rotate it in Vercel and update the local
   file too. Do not rotate `FIELD_ENCRYPTION_KEY` if production already has
   encrypted data unless you have a plan to re-encrypt that data.
4. In Vercel, redeploy the latest `main` commit if needed.
5. Open the deployment URL and verify `/api/health/` reports healthy database
   and cache checks.

If a deployment URL returns Vercel's `NOT_FOUND` page, inspect that deployment's
Build Logs and confirm Vercel produced a Django Function for the configured
ASGI entrypoint. Also confirm the project root is `.` and that no Build Command
or Output Directory override is forcing a static/empty deployment. The
deployment must contain a function before Django routes can respond.

Do not run `seed_demo` against production; it creates synthetic demo records
and credentials. Create the first account using Vercel's project environment
locally and Django's `createsuperuser` command, then assign it the HQ Admin
role through the Django shell:

```powershell
python scripts/manage_vercel.py createsuperuser
python scripts/manage_vercel.py shell
```

In the shell, use the username you created:

```python
from django.contrib.auth import get_user_model
from apps.accounts.models import AccountProfile, Role

user = get_user_model().objects.get(username="YOUR_USERNAME")
AccountProfile.objects.update_or_create(
    user=user,
    defaults={"role": Role.HQ_ADMIN, "station": None},
)
```

Log in at `/accounts/login/`, enroll HQ two-factor authentication, and change
the initial password to a unique strong password.

## 5. Verify the deployment

- `/` loads the HQ interface.
- `/api/health/` reports database and cache as healthy.
- `/accounts/login/` accepts the new HQ account and requires TOTP verification.
- `/static/` assets load without requests to third-party CDNs.

## Runtime limitations

- Vercel functions are request-driven and ephemeral. They are not a place to
  run the always-on MQTT listener, Celery worker/beat, or a station's offline
  Django instance. Run these on a persistent host with access to the same
  database and Redis; use the existing Docker Compose setup as the starting
  point.
- Django `FileField`/`ImageField` uploads currently use local filesystem
  storage. Configure an S3-compatible storage backend before relying on
  uploaded files in production.
- The Vercel database connection uses standard PostgreSQL and short-lived
  connections. TimescaleDB hypertable creation and other provider-specific
  extensions need a compatible external database and separate verification.
- Without Redis, caches and Channels are in-memory and not shared across
  function instances. Celery workers and beat are not run by this deployment.
- A Vercel deployment is an online HQ web app, not an offline-capable Antarctic
  station installation.
