# trace: DES-010
"""実ブラウザ（Playwright for Python。ホストの Chrome・Edge を channel 指定で起動）と live_server の fixture。

ブラウザを使わない結合試験の収集・実行ではこの conftest は読み込まれず、ブラウザを起動しない（DES-010）。
live_server 以外への要求は遮断して記録し、外部への要求0件を各試験で判定する（NFR-EN-05）。
"""

from __future__ import annotations

import pytest

CHANNELS = ("chrome", "msedge")
VIEWPORT = {"width": 1280, "height": 720}


@pytest.fixture(scope="session")
def playwright_runtime():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as runtime:
        yield runtime


@pytest.fixture(scope="session", params=CHANNELS)
def browser(request, playwright_runtime):
    instance = playwright_runtime.chromium.launch(channel=request.param, headless=True)
    instance.mc_channel = request.param
    yield instance
    instance.close()


class Pages:
    """利用者ごとに分けたブラウザコンテキストとページ。外部への要求を記録する。"""

    def __init__(self, browser, live_server, support):
        self.browser, self.base, self.support = browser, live_server.url, support
        self.managers, self.external = [], []

    def new(self):
        manager = self.support.browser_context(self.browser, viewport=VIEWPORT, device_scale_factor=1,
                                               locale="ja-JP", timezone_id="Asia/Tokyo")
        context = manager.__enter__()
        self.managers.append(manager)

        def route(request_route):
            url = request_route.request.url
            if url.startswith(self.base) or url.startswith("data:") or url == "about:blank":
                request_route.continue_()
            else:
                self.external.append(url)
                request_route.abort()

        context.route("**/*", route)
        page = context.new_page()
        page.set_default_timeout(20000)
        page.mc_base = self.base
        return page

    def close(self):
        for manager in reversed(self.managers):
            manager.__exit__(None, None, None)


@pytest.fixture
def pages(browser, live_server, sdlc_test_support):
    holder = Pages(browser, live_server, sdlc_test_support)
    yield holder
    holder.close()
