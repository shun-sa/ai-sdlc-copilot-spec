# trace: CMP-013
"""環境変数の解釈と、安全側の既定値・禁止組合せでの起動拒否（DES-009 Maintainability）。

Django の設定読込み（config.settings）から1回だけ呼ばれる。モデル・Django アプリを import しない。
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from django.core.exceptions import ImproperlyConfigured

ENVIRONMENTS = ("production", "verification", "test")
_TRUE = ("true", "1", "yes", "on")
_FALSE = ("false", "0", "no", "off")


@dataclass(frozen=True)
class EnvConfig:
    environment: str
    secret_key: str
    debug: bool
    allowed_hosts: list[str]
    test_hooks_enabled: bool
    secure_cookies: bool
    db_name: str
    db_user: str
    db_password: str
    db_host: str
    db_port: str
    payment_gateway_class: str

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


def _text(environ: Mapping[str, str], name: str) -> str:
    return (environ.get(name) or "").strip()


def _flag(environ: Mapping[str, str], name: str, default: bool) -> bool:
    raw = _text(environ, name).lower()
    if not raw:
        return default
    if raw in _TRUE:
        return True
    if raw in _FALSE:
        return False
    raise ImproperlyConfigured(f"{name} must be true or false.")


def _required(environ: Mapping[str, str], name: str) -> str:
    value = _text(environ, name)
    if not value:
        raise ImproperlyConfigured(f"{name} is required.")
    return value


def load(environ: Mapping[str, str], *, force_test: bool = False) -> EnvConfig:
    """環境変数から設定を作る。未設定は安全側の既定値、禁止組合せは ImproperlyConfigured。"""

    environment = _text(environ, "MC_ENVIRONMENT").lower() or "production"
    if environment not in ENVIRONMENTS:
        raise ImproperlyConfigured("MC_ENVIRONMENT must be one of production, verification, test.")
    if force_test:
        if environment == "production" and _text(environ, "MC_ENVIRONMENT"):
            raise ImproperlyConfigured("config.settings_test cannot be used when MC_ENVIRONMENT=production.")
        environment = "test"

    debug = _flag(environ, "DJANGO_DEBUG", False)
    test_hooks = True if force_test else _flag(environ, "MC_TEST_HOOKS_ENABLED", False)
    secure_cookies = _flag(environ, "MC_SECURE_COOKIES", True)

    if environment == "production":
        if debug:
            raise ImproperlyConfigured("DJANGO_DEBUG=true is not allowed in production.")
        if test_hooks:
            raise ImproperlyConfigured("MC_TEST_HOOKS_ENABLED=true is not allowed in production.")
        if not secure_cookies:
            raise ImproperlyConfigured("MC_SECURE_COOKIES=false is not allowed in production.")

    hosts = [host.strip() for host in _text(environ, "DJANGO_ALLOWED_HOSTS").split(",") if host.strip()]

    return EnvConfig(
        environment=environment,
        secret_key=_required(environ, "DJANGO_SECRET_KEY"),
        debug=debug,
        allowed_hosts=hosts,
        test_hooks_enabled=test_hooks,
        secure_cookies=secure_cookies,
        db_name=_text(environ, "POSTGRES_DB") or "minicommerce",
        db_user=_text(environ, "POSTGRES_USER") or "minicommerce",
        db_password=_required(environ, "POSTGRES_PASSWORD"),
        db_host=_text(environ, "DB_HOST") or "localhost",
        db_port=_text(environ, "DB_PORT") or "5432",
        payment_gateway_class=_text(environ, "PAYMENT_GATEWAY_CLASS") or "payments.mock.MockPaymentGateway",
    )
