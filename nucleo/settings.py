"""Configuración del SGD Acervo — edición Slim Offline.

Principios: cero servicios en la nube, una sola carpeta portable, SQLite embebido,
secretos generados en el propio equipo (nunca en el código fuente).
"""
import json
import os
import secrets

from .rutas import BASE_DIR, INSTANCIA_DIR, preparar_rutas

preparar_rutas()

VERSION = "2.0.0-rc1"
NOMBRE_PRODUCTO = "CiviData Acervo · Slim Offline"


# --- Configuración local del equipo (instancia/config.json) -----------------
def _config_local() -> dict:
    ruta = INSTANCIA_DIR / "config.json"
    if ruta.exists():
        try:
            return json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
    defecto = {
        "host": "0.0.0.0",
        "puerto": 8000,
        "hosts_permitidos": ["*"],
        "hilos": 4,
        "debug": False,
    }
    ruta.write_text(json.dumps(defecto, indent=2, ensure_ascii=False), encoding="utf-8")
    return defecto


CONFIG_LOCAL = _config_local()


def _secret_key() -> str:
    ruta = INSTANCIA_DIR / "secret.key"
    if not ruta.exists():
        ruta.write_text(secrets.token_urlsafe(64), encoding="utf-8")
        try:
            os.chmod(ruta, 0o600)
        except OSError:
            pass
    return ruta.read_text(encoding="utf-8").strip()


SECRET_KEY = _secret_key()
DEBUG = bool(os.environ.get("SGD_DEBUG")) or bool(CONFIG_LOCAL.get("debug", False))
ALLOWED_HOSTS = CONFIG_LOCAL.get("hosts_permitidos", ["*"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "acervo",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "acervo.middleware.InstalacionMiddleware",
]

ROOT_URLCONF = "nucleo.urls"
WSGI_APPLICATION = "nucleo.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "acervo.context_processors.sistema",
            ],
        },
    }
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": INSTANCIA_DIR / "acervo.sqlite3",
        "OPTIONS": {
            # WAL: lecturas concurrentes sin bloquear; bajo consumo de E/S.
            "init_command": (
                "PRAGMA journal_mode=WAL;"
                "PRAGMA synchronous=NORMAL;"
                "PRAGMA foreign_keys=ON;"
                "PRAGMA temp_store=MEMORY;"
            ),
            "timeout": 15,
        },
        # Las pruebas usan un archivo real (como en producción), no una base en memoria.
        "TEST": {"NAME": str(INSTANCIA_DIR / "tmp" / "pruebas.sqlite3")},
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "acervo:ingresar"
LOGIN_REDIRECT_URL = "acervo:inicio"
LOGOUT_REDIRECT_URL = "acervo:inicio"
SESSION_COOKIE_AGE = 8 * 60 * 60
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "SAMEORIGIN"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = INSTANCIA_DIR / "static_publicado"
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = DEBUG
MEDIA_URL = "media/"
MEDIA_ROOT = INSTANCIA_DIR / "media"
DATA_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FIELDS = 5000

SGD_DOCS_DIR = BASE_DIR / "docs"
SGD_RESPALDOS_DIR = INSTANCIA_DIR / "respaldos"
SGD_EXPORTES_DIR = INSTANCIA_DIR / "exportes"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}},
    "handlers": {
        "archivo": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": str(INSTANCIA_DIR / "registros" / "sgd.log"),
            "maxBytes": 2 * 1024 * 1024,
            "backupCount": 5,
            "encoding": "utf-8",
            "formatter": "simple",
        },
        "consola": {"class": "logging.StreamHandler", "formatter": "simple"},
    },
    "loggers": {
        "acervo": {"handlers": ["archivo", "consola"], "level": "INFO"},
        "django": {"handlers": ["archivo"], "level": "WARNING"},
    },
}
