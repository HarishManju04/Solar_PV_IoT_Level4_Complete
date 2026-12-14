# Cloud deployment – TiDB database and public Django API

## Important distinction

TiDB Cloud is the database. Pico W devices cannot POST telemetry directly to the database; they POST JSON to Django, and Django writes the rows to TiDB. For Wokwi nodes to reach Django from outside your PC, Django must be deployed to a public HTTPS web host. This ZIP prepares the backend (`Dockerfile`, `Procfile`, deployment requirements), but does not create a hosting account or a live public API URL.

## Deploy backend

1. Create a private Git repository or deploy the `backend` folder with a Docker-capable Python web host. Do not commit `backend/.env`; `.gitignore` excludes it.
2. Build using `backend/Dockerfile`, or install `requirements-deploy.txt` and start with `gunicorn solar_pv_site.wsgi:application --bind 0.0.0.0:$PORT`. Run `python manage.py migrate --noinput` once during deployment/release.
3. Set environment variables in the hosting provider: `DJANGO_SECRET_KEY` (new random production secret), `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS=your-service-hostname`, `CSRF_TRUSTED_ORIGINS=https://your-service-hostname`, `SECURE_SSL_REDIRECT=1`, `DB_ENGINE=django_tidb`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT=4000`, `DB_SSL_CA=certs/isrgrootx1.pem`, `DB_SSL_MODE=VERIFY_IDENTITY`, `REQUIRE_DEVICE_TOKEN=1`, and `DEVICE_TOKENS` (three unique tokens).
4. Add the deployed service outbound IP to the TiDB Cloud IP access list. Prefer a dedicated database account with only the permissions needed by this application.
5. Confirm `https://your-service-hostname/api/v1/health/` reports `database: connected`.
6. In each Wokwi `config.py`, change `CLOUD_API_URL` to `https://your-service-hostname/api/v1/telemetry/`. Ensure `DEVICE_TOKEN` matches its device's token in the service's `DEVICE_TOKENS` value.
7. Run each Wokwi simulation and check `/api/v1/devices/`.

## Security

Never put TiDB credentials or Django production secrets in Wokwi firmware, GitHub, or screenshots. Only the per-device API token belongs in the Wokwi project. Use HTTPS, token authentication, TLS verification for TiDB, a restricted TiDB user, and restrictive IP access rules. The provided Wokwi MicroPython HTTPS helper is intended for this educational prototype and should be replaced with a certificate-validating client for production deployment.
