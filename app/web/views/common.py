# trace: CMP-001, CMP-015
"""画面ビューの共通処理：二重送信ガード付きの更新処理、入力エラーの整形、ページ移動（UI-13）。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import urlencode

from django.contrib import messages
from django.http import HttpResponse, HttpResponseRedirect

from core.errors import AuthenticationRequired, ValidationError
from core.pagination import Page
from web import submission_guard

from .errors import render_error

LEVELS = {
    "success": messages.SUCCESS,
    "info": messages.INFO,
    "warning": messages.WARNING,
    "error": messages.ERROR,
}
SEARCH_ERROR = "検索条件に誤りがあります。条件を指定し直してください。"


# trace: CMP-015
@dataclass
class Outcome:
    """更新操作の結果（応答と、重複要求を誘導する遷移先・メッセージ）。"""

    response: HttpResponse
    result_url: str
    level: str | None = None
    message: str | None = None


# trace: CMP-001
def redirect_with(request, url: str, level: str | None = None, message: str | None = None) -> Outcome:
    """Post/Redirect/Get。メッセージはセッションのフラッシュメッセージで表示する。"""

    if message:
        messages.add_message(request, LEVELS[level or "info"], message)
    return Outcome(HttpResponseRedirect(url), url, level, message)


# trace: CMP-001
def rerender(response: HttpResponse, url: str, message: str | None = None) -> Outcome:
    """入力エラー・業務エラーで同じ画面を再表示する（重複要求は元画面へ誘導する）。"""

    return Outcome(response, url, "error" if message else None, message)


# trace: CMP-015
def guarded(request, handler: Callable[[], Outcome], origin_url: str) -> HttpResponse:
    """送信トークンで1回だけ業務処理を実行する。処理中の重複要求は先行要求の結果画面へ誘導する。"""

    token = request.POST.get("submission_token")
    try:
        previous = submission_guard.begin(request, token)
    except submission_guard.InvalidToken:
        return render_error(request, "permission", 403)
    except submission_guard.Vanished:
        raise AuthenticationRequired() from None
    except submission_guard.WaitTimeout:
        return render_error(request, "system", 500)
    if previous is not None:
        if previous.message:
            messages.add_message(request, LEVELS.get(previous.message_level or "info", messages.INFO),
                                 previous.message)
        return HttpResponseRedirect(previous.result_url)
    try:
        outcome = handler()
    except Exception:
        submission_guard.complete(token, origin_url, None, None)
        raise
    submission_guard.complete(token, outcome.result_url, outcome.level, outcome.message)
    return outcome.response


# trace: CMP-001
def field_errors(error: ValidationError) -> dict[str, str]:
    return {item.field: item.reason for item in error.details}


# trace: CMP-001
def pager(page: Page, path: str, params: dict) -> dict | None:
    """前後・前後2ページ以内・先頭・最終ページへの移動リンク（総ページ数2以上のとき）。"""

    if page.total_pages < 2:
        return None
    base = {key: value for key, value in params.items() if value not in (None, "", [])}

    def link(number: int) -> str:
        query = dict(base)
        query["page"] = number
        return f"{path}?{urlencode(query, doseq=True)}"

    current = page.page
    numbers = [
        {"number": number, "url": link(number), "current": number == current}
        for number in range(max(1, current - 2), min(page.total_pages, current + 2) + 1)
    ]
    return {
        "current": current,
        "total_pages": page.total_pages,
        "first": link(1) if current > 1 else None,
        "prev": link(current - 1) if current > 1 else None,
        "next": link(current + 1) if current < page.total_pages else None,
        "last": link(page.total_pages) if current != page.total_pages else None,
        "numbers": numbers,
    }
