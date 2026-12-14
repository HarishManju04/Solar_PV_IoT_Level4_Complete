
"""Django settings for the Solar PV IoT Level 4 project."""

import os
from pathlib import Path

import pymysql
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

# Use PyMySQL as the MySQL-compatible driver
pymysql.install_as_MySQLdb()


# --------------------------------------------------
# BASE CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY",
    "local-development-only-not-for-deployment"
)

DEBUG = os.getenv(
    "DJANGO_DEBUG", "1"
).strip().lower() in ("1", "true", "yes")


ALLOWED_HOSTS = [
    item.strip()
    for item in os.getenv(
        "DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost"
    ).split(",")
    if item.strip()
]


CSRF_TRUSTED_ORIGINS = [
    item.strip()
    for item in os.getenv(
        "CSRF_TRUSTED_ORIGINS", ""
    ).split(",")
    if item.strip()
]


# --------------------------------------------------
# INSTALLED APPLICATIONS
# --------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "dashboard_app",
]


# --------------------------------------------------
# MIDDLEWARE
# --------------------------------------------------

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# --------------------------------------------------
# URL AND TEMPLATE CONFIGURATION
# --------------------------------------------------

ROOT_URLCONF = "solar_pv_site.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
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

WSGI_APPLICATION = "solar_pv_site.wsgi.application"


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

DB_ENGINE = os.getenv(
    "DB_ENGINE", "django_tidb"
).strip()


# SQLite configuration for local testing
if DB_ENGINE in (
    "sqlite3",
    "django.db.backends.sqlite3"
):

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


# TiDB Cloud / MySQL configuration
elif DB_ENGINE in (
    "django_tidb",
    "django.db.backends.mysql"
):

    if DB_ENGINE == "django_tidb":
        DATABASE_ENGINE = "django_tidb"
    else:
        DATABASE_ENGINE = "django.db.backends.mysql"

    DB_HOST = os.getenv("DB_HOST", "").strip()
    DB_USER = os.getenv("DB_USER", "").strip()
    DB_PASSWORD = os.getenv("DB_PASSWORD", "").strip()
    DB_NAME = os.getenv("DB_NAME", "solar_pv_iot").strip()
    DB_PORT = os.getenv("DB_PORT", "4000").strip()

    # Validate database settings
    if not DB_HOST:
        raise ImproperlyConfigured(
            "DB_HOST is missing from backend/.env"
        )

    if not DB_USER or not DB_PASSWORD:
        raise ImproperlyConfigured(
            "DB_USER or DB_PASSWORD is missing from backend/.env"
        )

    # PyMySQL connection options
    # Do not use ssl_mode with PyMySQL.
    db_options = {
        "charset": "utf8mb4",
        "connect_timeout": int(
            os.getenv("DB_CONNECT_TIMEOUT", "10")
        ),
    }

    # --------------------------------------------------
    # TI DB CLOUD SSL CONFIGURATION
    # --------------------------------------------------

    ca_value = os.getenv("DB_SSL_CA", "").strip()

    if not ca_value:
        raise ImproperlyConfigured(
            "DB_SSL_CA certificate is required for TiDB Cloud."
        )

    ca_file = Path(ca_value)

    if not ca_file.is_absolute():
        ca_file = BASE_DIR / ca_file

    if not ca_file.is_file():
        raise ImproperlyConfigured(
            f"DB_SSL_CA file was not found: {ca_file}"
        )

    # PyMySQL supported SSL arguments
    db_options.update({
        "ssl_ca": str(ca_file),
        "ssl_verify_cert": True,
        "ssl_verify_identity": True,
    })

    # Final database configuration
    DATABASES = {
        "default": {
            "ENGINE": DATABASE_ENGINE,
            "NAME": DB_NAME,
            "USER": DB_USER,
            "PASSWORD": DB_PASSWORD,
            "HOST": DB_HOST,
            "PORT": DB_PORT,
            "OPTIONS": db_options,
            "CONN_MAX_AGE": 60,
        }
    }

else:
    raise ImproperlyConfigured(
        f"Unsupported DB_ENGINE: {DB_ENGINE}"
    )


# --------------------------------------------------
# LANGUAGE AND TIME CONFIGURATION
# --------------------------------------------------

LANGUAGE_CODE = "en-us"

TIME_ZONE = "Asia/Kolkata"

USE_I18N = True

USE_TZ = True


# --------------------------------------------------
# STATIC FILES
# --------------------------------------------------

STATIC_URL = "static/"

STATIC_ROOT = BASE_DIR / "staticfiles"


# --------------------------------------------------
# DEFAULT PRIMARY KEY
# --------------------------------------------------

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --------------------------------------------------
# DEVICE TOKEN AUTHENTICATION
# --------------------------------------------------

REQUIRE_DEVICE_TOKEN = os.getenv(
    "REQUIRE_DEVICE_TOKEN", "1"
).strip().lower() in ("1", "true", "yes")


DEVICE_TOKENS = {}

for item in os.getenv("DEVICE_TOKENS", "").split(","):

    if ":" in item:

        device_id, device_token = item.split(":", 1)

        device_id = device_id.strip()
        device_token = device_token.strip()

        if device_id and device_token:
            DEVICE_TOKENS[device_id] = device_token


if REQUIRE_DEVICE_TOKEN and not all(
    key in DEVICE_TOKENS
    for key in (
        "PV_NODE_01",
        "PV_NODE_02",
        "PV_NODE_03",
    )
):
    raise ImproperlyConfigured(
        "REQUIRE_DEVICE_TOKEN=1 but one or more "
        "PV_NODE tokens are missing from backend/.env"
    )


# --------------------------------------------------
# SECURITY CONFIGURATION
# --------------------------------------------------

SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https"
)

SECURE_SSL_REDIRECT = os.getenv(
    "SECURE_SSL_REDIRECT",
    "0" if DEBUG else "1"
).strip().lower() in ("1", "true", "yes")


SESSION_COOKIE_SECURE = not DEBUG

CSRF_COOKIE_SECURE = not DEBUG

SECURE_CONTENT_TYPE_NOSNIFF = True

X_FRAME_OPTIONS = "DENY"

SECURE_HSTS_SECONDS = int(
    os.getenv(
        "SECURE_HSTS_SECONDS",
        "0" if DEBUG else "31536000"
    )
)
