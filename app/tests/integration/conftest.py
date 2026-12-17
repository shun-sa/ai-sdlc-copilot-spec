# trace: DES-010
"""結合試験の共通 fixture（DES-010）。業務の期待値は各試験が要件から持つ。

結合試験専用の使い捨て試験用DB（test_<DB名>_integration）を使い、単体試験・利用中DBと共有しない。
"""

from __future__ import annotations

import io
import json
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

JST = ZoneInfo("Asia/Tokyo")
BASE_TIME = datetime(2027, 4, 15, 10, 0, 0, tzinfo=JST)


@pytest.fixture(scope="session")
def django_db_modify_db_settings(django_db_modify_db_settings_parallel_suffix):
    from pytest_django.fixtures import _set_suffix_to_test_databases

    _set_suffix_to_test_databases("integration")


@pytest.fixture
def clock(sdlc_test_support):
    """アプリの検証用時計（core.clock の getter／setter）を ClockController で操作する。"""

    from core import clock as app_clock

    controller = sdlc_test_support.ClockController(app_clock.get_now, app_clock.set_now)
    controller.set(BASE_TIME)
    yield controller
    app_clock.reset()


@pytest.fixture(autouse=True)
def _reset_test_hooks():
    yield
    from django.conf import settings

    if settings.configured:
        from core import clock as app_clock
        from core import testhooks

        testhooks.reset()
        app_clock.reset()


@pytest.fixture
def catalog_data(db):
    from _helpers import build_catalog

    return build_catalog()


@pytest.fixture
def buyer(db):
    from _helpers import make_user

    return make_user("buyer1@example.com", name="購入 一郎")


@pytest.fixture
def other_buyer(db):
    from _helpers import make_user

    return make_user("buyer2@example.com", name="購入 二郎")


@pytest.fixture
def admin(db):
    from _helpers import make_user

    return make_user("admin1@example.com", role="admin", name="管理 一郎")


class LogCapture:
    """アプリのログ（JSON Lines、許可リスト方式）を出力どおりの文字列で収集する。"""

    def __init__(self):
        from core.logging import JsonLinesFormatter

        self.stream = io.StringIO()
        self.handler = logging.StreamHandler(self.stream)
        self.handler.setFormatter(JsonLinesFormatter())
        self.handler.setLevel(logging.DEBUG)

    def text(self) -> str:
        self.handler.flush()
        return self.stream.getvalue()

    def records(self) -> list[dict]:
        return [json.loads(line) for line in self.text().splitlines() if line.strip()]


@pytest.fixture
def app_logs():
    capture = LogCapture()
    loggers = [logging.getLogger(name) for name in ("minicommerce", "django", "django.request", "django.security")]
    for item in loggers:
        item.addHandler(capture.handler)
    yield capture
    for item in loggers:
        item.removeHandler(capture.handler)


@pytest.fixture
def close_connections():
    """並列試験の各スレッドの DB 接続を閉じる（使い捨て試験用DBの破棄を妨げない）。"""

    from django.db import connections

    def wrap(operation):
        def run():
            try:
                return operation()
            finally:
                connections.close_all()
        return run
    return wrap
