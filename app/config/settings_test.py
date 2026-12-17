# trace: DES-010, DES-009
"""試験用の Django 設定（pytest-django が読む）。

試験フックを自身で有効にする。MC_ENVIRONMENT=production が明示された環境では読込みを拒否する。
DB の接続情報は環境変数から読み、pytest-django が利用中DBとは別の試験用データベースを作成・破棄する。
"""

import os
import secrets

from config.settings_base import build
from core.envconfig import load

_environ = dict(os.environ)
if not (_environ.get("DJANGO_SECRET_KEY") or "").strip():
    # 試験プロセスだけで使う使い捨ての鍵（リポジトリに値を持たない）
    _environ["DJANGO_SECRET_KEY"] = secrets.token_urlsafe(50)
_environ.setdefault("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver")
_environ.setdefault("MC_SECURE_COOKIES", "false")

globals().update(build(load(_environ, force_test=True)))

DEBUG = False
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
