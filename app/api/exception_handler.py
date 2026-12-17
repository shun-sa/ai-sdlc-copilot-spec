# trace: IF-001
"""業務例外・DRF の例外を IF-001 の共通エラー形式へ変換する（内部情報を含めない）。"""

from __future__ import annotations

from django.http import Http404
from rest_framework import exceptions as drf
from rest_framework.response import Response

from core import errors
from core import logging as applog

from .presenters import error_body

BODY_REASON = "要求本文をJSONオブジェクトとして解釈できません。"


def _process(context) -> str:
    view = (context or {}).get("view")
    return type(view).__name__ if view is not None else "api"


def handle(exc, context):
    """DRF の EXCEPTION_HANDLER。全ての例外に共通エラー形式の応答を返す。"""

    process = _process(context)
    if isinstance(exc, errors.AppError):
        if exc.http_status >= 500:
            applog.error(process, exc.code.lower(), exc)
        else:
            applog.application(process, "error", exc.code)
        return Response(error_body(exc.code, exc.message, exc.details, exc.context), status=exc.http_status)
    if isinstance(exc, drf.ParseError | drf.UnsupportedMediaType):
        failure = errors.ValidationError([errors.FieldError("body", BODY_REASON)])
        return handle(failure, context)
    if isinstance(exc, drf.NotAuthenticated | drf.AuthenticationFailed):
        return handle(errors.AuthenticationRequired(), context)
    if isinstance(exc, drf.PermissionDenied):
        return handle(errors.PermissionDenied(), context)
    if isinstance(exc, drf.MethodNotAllowed):
        applog.application(process, "error", "METHOD_NOT_ALLOWED")
        return Response(error_body("METHOD_NOT_ALLOWED", errors.MSG_METHOD_NOT_ALLOWED), status=405)
    if isinstance(exc, Http404 | drf.NotFound):
        return handle(errors.NotFound(), context)
    applog.error(process, "system_error", exc)
    return Response(error_body("INTERNAL_ERROR", errors.MSG_INTERNAL), status=500)
