
from pathlib import Path
import os
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent
IS_VERCEL = os.environ.get("VERCEL") == "1"

# --------------------------------------------------
# SECURITY
# --------------------------------------------------

DEBUG = os.environ.get("DJANGO_DEBUG", "True").lower() == "true"

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-krishisetu-development-only-change-before-deployment"
)

if not DEBUG and SECRET_KEY.startswith("django-insecure-"):
    raise ValueError("Set a secure DJANGO_SECRET_KEY environment variable.")

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "DJANGO_ALLOWED_HOSTS",
        "127.0.0.1,localhost"
    ).split(",")
    if host.strip()
]

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "DJANGO_CSRF_TRUSTED_ORIGINS", ""
    ).split(",")
    if origin.strip()
]

GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY", "")

# --------------------------------------------------
# APPLICATIONS
# --------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "ks_market",
]

# --------------------------------------------------
# MIDDLEWARE
# --------------------------------------------------

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "krishi_config.urls"

# --------------------------------------------------
# TEMPLATES
# --------------------------------------------------

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "ks_market.context_processors.google_maps_api_key",
            ],
        },
    },
]

WSGI_APPLICATION = "krishi_config.wsgi.application"
ASGI_APPLICATION = "krishi_config.asgi.application"

# --------------------------------------------------
# DATABASE
# Local development: SQLite
# Production: Neon PostgreSQL
# --------------------------------------------------

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()

if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=0 if IS_VERCEL else 600,
            ssl_require=not DEBUG,
        )
    }
elif not DEBUG:
    raise ValueError(
        "DATABASE_URL is required in production. "
        "Configure your Neon PostgreSQL connection in Vercel."
    )
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# --------------------------------------------------
# PASSWORD VALIDATION
# --------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"
    },
]

# --------------------------------------------------
# LANGUAGE AND TIME
# --------------------------------------------------

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

# --------------------------------------------------
# STATIC FILES
# --------------------------------------------------

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# --------------------------------------------------
# MEDIA AND PRIVATE UPLOADS
# Vercel filesystem is temporary.
# External persistent storage is still required.
# --------------------------------------------------

if IS_VERCEL:
    DEFAULT_MEDIA_ROOT = Path("/tmp/krishisetu/media")
    DEFAULT_PRIVATE_UPLOAD_ROOT = Path("/tmp/krishisetu/private_uploads")
else:
    DEFAULT_MEDIA_ROOT = BASE_DIR / "media"
    DEFAULT_PRIVATE_UPLOAD_ROOT = BASE_DIR / "private_uploads"

MEDIA_URL = "/media/"

MEDIA_ROOT = Path(
    os.environ.get("MEDIA_ROOT", str(DEFAULT_MEDIA_ROOT))
)

PRIVATE_UPLOAD_ROOT = Path(
    os.environ.get(
        "PRIVATE_UPLOAD_ROOT",
        str(DEFAULT_PRIVATE_UPLOAD_ROOT)
    )
)

MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
PRIVATE_UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# DEFAULTS AND LOGIN
# --------------------------------------------------

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "customer_dashboard"
LOGOUT_REDIRECT_URL = "home"

# --------------------------------------------------
# COOKIES AND BROWSER SECURITY
# --------------------------------------------------

SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "DENY"

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

SECURE_SSL_REDIRECT = not DEBUG

if not DEBUG:
    SECURE_HSTS_SECONDS = 3600
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
