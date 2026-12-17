# trace: DES-010
"""単体試験の共通 fixture（DES-010）。業務の期待値は各試験が要件から持つ。"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

JST = ZoneInfo("Asia/Tokyo")
BASE_TIME = datetime(2027, 4, 15, 10, 0, 0, tzinfo=JST)


@pytest.fixture(scope="session")
def django_db_modify_db_settings(django_db_modify_db_settings_parallel_suffix):
    """単体試験専用の使い捨て試験用DB（test_<DB名>_unit）を使い、結合試験・利用中DBと共有しない。"""

    from pytest_django.fixtures import _set_suffix_to_test_databases

    _set_suffix_to_test_databases("unit")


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
    """試験フック（決済模擬の障害モード・障害注入点・時計）を試験ごとに解除する。"""

    yield
    from django.conf import settings

    if settings.configured:
        from core import clock as app_clock
        from core import testhooks

        testhooks.reset()
        app_clock.reset()


@pytest.fixture
def buyer(db):
    from _helpers import make_user

    return make_user("buyer1@example.com", role="buyer", name="購入 一郎")


@pytest.fixture
def other_buyer(db):
    from _helpers import make_user

    return make_user("buyer2@example.com", role="buyer", name="購入 二郎")


@pytest.fixture
def admin(db):
    from _helpers import make_user

    return make_user("admin1@example.com", role="admin", name="管理 一郎")


@pytest.fixture
def catalog_data(db):
    """仕入先2・分類（3階層）・公開商品・非公開商品・在庫単位の最小構成。"""

    from _helpers import build_catalog

    return build_catalog()
