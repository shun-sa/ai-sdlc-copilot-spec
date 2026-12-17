# trace: DES-001, DES-002, DES-009
"""Django 設定の組立て（環境変数の解釈結果から設定値を作る）。

config.settings（製品）と config.settings_test（試験）が同じ組立てを使い、差は試験フックと試験用の値だけにする。
"""

from __future__ import annotations

from pathlib import Path

from core.envconfig import EnvConfig

BASE_DIR = Path(__file__).resolve().parent.parent


def build(env: EnvConfig) -> dict:
    """EnvConfig から Django 設定の辞書を作る。"""

    settings = {
        "BASE_DIR": BASE_DIR,
        "MC_ENVIRONMENT": env.environment,
        "MC_TEST_HOOKS_ENABLED": env.test_hooks_enabled,
        "SECRET_KEY": env.secret_key,
        "DEBUG": env.debug,
        "ALLOWED_HOSTS": env.allowed_hosts,
        "INSTALLED_APPS": [
            "django.contrib.auth",
            "django.contrib.contenttypes",
            "django.contrib.sessions",
            "django.contrib.messages",
            "django.contrib.staticfiles",
            "rest_framework",
            "core",
            "accounts",
            "pricing",
            "catalog",
            "cart",
            "orders",
            "payments",
            "operations",
            "web",
            "api",
        ],
        "MIDDLEWARE": [
            "core.middleware.RequestContextMiddleware",
            "django.middleware.security.SecurityMiddleware",
            "whitenoise.middleware.WhiteNoiseMiddleware",
            "web.middleware.LoginStateSessionMiddleware",
            "django.middleware.common.CommonMiddleware",
            "django.middleware.csrf.CsrfViewMiddleware",
            "django.contrib.auth.middleware.AuthenticationMiddleware",
            "web.middleware.SessionIdleTimeoutMiddleware",
            "django.contrib.messages.middleware.MessageMiddleware",
            "django.middleware.clickjacking.XFrameOptionsMiddleware",
            "web.middleware.WebExceptionMiddleware",
        ],
        "ROOT_URLCONF": "config.urls",
        "WSGI_APPLICATION": "config.wsgi.application",
        "TEMPLATES": [
            {
                "BACKEND": "django.template.backends.django.DjangoTemplates",
                "DIRS": [],
                "APP_DIRS": True,
                "OPTIONS": {
                    "context_processors": [
                        "django.template.context_processors.request",
                        "django.contrib.messages.context_processors.messages",
                        "web.context_processors.common",
                    ],
                },
            }
        ],
        "DATABASES": {
            "default": {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": env.db_name,
                "USER": env.db_user,
                "PASSWORD": env.db_password,
                "HOST": env.db_host,
                "PORT": env.db_port,
                "ATOMIC_REQUESTS": False,
                "CONN_MAX_AGE": 0,
                "OPTIONS": {"client_encoding": "UTF8"},
            }
        },
        "DEFAULT_AUTO_FIELD": "django.db.models.BigAutoField",
        "AUTH_USER_MODEL": "accounts.User",
        "AUTHENTICATION_BACKENDS": ["django.contrib.auth.backends.ModelBackend"],
        "PASSWORD_HASHERS": ["django.contrib.auth.hashers.PBKDF2PasswordHasher"],
        "AUTH_PASSWORD_VALIDATORS": [],
        "LANGUAGE_CODE": "ja",
        "TIME_ZONE": "Asia/Tokyo",
        "USE_I18N": True,
        "USE_TZ": True,
        "STATIC_URL": "/static/",
        "STATIC_ROOT": BASE_DIR / "staticfiles",
        "STORAGES": {
            "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
        },
        # 画面セッション（DB保存、HttpOnly・SameSite=Lax、Secure は環境変数。無操作30分は web の middleware で判定）
        "SESSION_ENGINE": "django.contrib.sessions.backends.db",
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": env.secure_cookies,
        "SESSION_COOKIE_AGE": 86400,
        "SESSION_SAVE_EVERY_REQUEST": False,
        "CSRF_COOKIE_SECURE": env.secure_cookies,
        "CSRF_COOKIE_HTTPONLY": True,
        "CSRF_COOKIE_SAMESITE": "Lax",
        "CSRF_FAILURE_VIEW": "web.views.csrf_failure",
        "MESSAGE_STORAGE": "django.contrib.messages.storage.session.SessionStorage",
        "LOGIN_URL": "/login/",
        # セキュリティヘッダー（CSP・Cache-Control は core.middleware で付与）
        "X_FRAME_OPTIONS": "DENY",
        "SECURE_CONTENT_TYPE_NOSNIFF": True,
        "SECURE_REFERRER_POLICY": "same-origin",
        "SECURE_CROSS_ORIGIN_OPENER_POLICY": "same-origin",
        "DATA_UPLOAD_MAX_MEMORY_SIZE": 1024 * 1024,
        "REST_FRAMEWORK": {
            "DEFAULT_AUTHENTICATION_CLASSES": ["api.authentication.BearerTokenAuthentication"],
            "DEFAULT_PERMISSION_CLASSES": ["api.permissions.OperationPermission"],
            "DEFAULT_RENDERER_CLASSES": ["api.renderers.Utf8JSONRenderer"],
            "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
            "DEFAULT_CONTENT_NEGOTIATION_CLASS": "api.negotiation.JsonOnlyNegotiation",
            "EXCEPTION_HANDLER": "api.exception_handler.handle",
            "DEFAULT_PAGINATION_CLASS": None,
            "UNAUTHENTICATED_USER": "django.contrib.auth.models.AnonymousUser",
        },
        "PAYMENT_GATEWAY_CLASS": env.payment_gateway_class,
        "PAYMENT_TIMEOUT_SECONDS": 10,
        "API_TOKEN_TTL_HOURS": 24,
        "SESSION_IDLE_TIMEOUT_SECONDS": 30 * 60,
        "SUBMISSION_WAIT_SECONDS": 15,
        "LOGGING": {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {"json": {"()": "core.logging.JsonLinesFormatter"}},
            "handlers": {"stdout": {"class": "logging.StreamHandler", "formatter": "json", "stream": "ext://sys.stdout"}},
            "root": {"handlers": ["stdout"], "level": "INFO"},
            "loggers": {
                "django": {"handlers": ["stdout"], "level": "WARNING", "propagate": False},
                "django.request": {"handlers": ["stdout"], "level": "ERROR", "propagate": False},
                "django.security": {"handlers": ["stdout"], "level": "ERROR", "propagate": False},
                "django.db.backends": {"handlers": ["stdout"], "level": "WARNING", "propagate": False},
            },
        },
    }
    if env.is_production:
        settings.update(
            {
                "SECURE_SSL_REDIRECT": True,
                "SECURE_HSTS_SECONDS": 31536000,
                "SECURE_HSTS_INCLUDE_SUBDOMAINS": True,
            }
        )
    return settings
