# trace: CMP-001, IF-028
"""SCR-901（エラー）の表示と、handler403・handler404・handler500・CSRF 検証失敗の応答。

/api 配下の未定義パス・システムエラーは IF-001 の共通エラー形式（JSON）で返す。内部情報は含めない。
"""

from __future__ import annotations

import json

from django.contrib.auth import logout
from django.http import HttpResponse
from django.shortcuts import render

from core import errors

KINDS = {
    "not_found": (
        "お探しのページ・データが見つかりません",
        "指定されたページまたはデータは存在しないか、表示できません。一覧から選び直してください。",
    ),
    "permission": ("この画面・操作を利用する権限がありません", "権限のある利用者でログインしてください。"),
    "system": (
        "システムエラーが発生しました",
        "時間をおいて再度操作してください。解消しない場合は当社までお問い合わせください。",
    ),
}


# trace: IF-028
def render_error(request, kind: str, status: int) -> HttpResponse:
    heading, message = KINDS[kind]
    context = {"error_heading": heading, "error_message": message, "page_title": "エラー"}
    try:
        return render(request, "web/error.html", context, status=status)
    except errors.AuthenticationRequired:
        logout(request)
        return render(request, "web/error.html", context, status=status)


# trace: IF-028
def _api_error(code: str, message: str, status: int) -> HttpResponse:
    body = {"error": {"code": code, "message": message, "details": [], "context": {}}}
    return HttpResponse(
        json.dumps(body, ensure_ascii=False), status=status, content_type="application/json; charset=utf-8"
    )


# trace: IF-028
def _is_api(request) -> bool:
    return request.path == "/api" or request.path.startswith("/api/")


# trace: IF-028
def handler403(request, exception=None):
    if _is_api(request):
        return _api_error("PERMISSION_DENIED", errors.MSG_PERMISSION_DENIED, 403)
    return render_error(request, "permission", 403)


# trace: IF-028
def handler404(request, exception=None):
    if _is_api(request):
        return _api_error("NOT_FOUND", errors.MSG_NOT_FOUND, 404)
    return render_error(request, "not_found", 404)


# trace: IF-028
def handler500(request):
    if _is_api(request):
        return _api_error("INTERNAL_ERROR", errors.MSG_INTERNAL, 500)
    request.mc_minimal_context = True
    heading, message = KINDS["system"]
    return render(
        request, "web/error.html", {"error_heading": heading, "error_message": message, "page_title": "エラー"},
        status=500,
    )


# trace: IF-028
def csrf_failure(request, reason: str = ""):
    """CSRF 検証失敗は権限なしと同じ SCR-901（403）。"""

    return render_error(request, "permission", 403)
