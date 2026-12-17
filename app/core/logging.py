# trace: CMP-013
"""JSON Lines 形式のログ（許可リスト方式。DF-012 アクセス、DF-013 アプリケーション・エラー・ジョブ、DF-014 外部連携）。

全 log_type 共通で timestamp（+09:00）・level・log_type・request_id・user_id を出力し、
log_type ごとに許可した項目だけを出力する。
要求本文・Authorization・Cookie・クエリ文字列・例外メッセージ・メールアドレス等は出力しない。
このモジュールは gunicorn の起動時にも読み込まれるため、Django の設定に依存しない。
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from types import TracebackType
from zoneinfo import ZoneInfo

from core.requestctx import current_request_id, current_user_id

_JST = ZoneInfo("Asia/Tokyo")
_APP_PACKAGES = (
    "config", "core", "accounts", "catalog", "cart", "orders", "payments", "operations", "pricing", "web", "api",
)

ALLOWED_FIELDS = {
    "access": ("method", "path", "status", "duration_ms"),
    "application": ("process", "result", "error_type"),
    "error": ("process", "error_type", "exception_type", "module", "function", "line"),
    "integration": ("order_number", "amount", "currency", "result", "transaction_ref", "duration_ms"),
    "job": ("process", "result", "counts", "violations", "error_type"),
}

_logger = logging.getLogger("minicommerce")


def _location(tb: TracebackType | None) -> tuple[str | None, str | None, int | None]:
    chosen = None
    last = None
    while tb is not None:
        last = tb
        module = tb.tb_frame.f_globals.get("__name__", "")
        if module.split(".", 1)[0] in _APP_PACKAGES:
            chosen = tb
        tb = tb.tb_next
    frame = chosen or last
    if frame is None:
        return None, None, None
    return frame.tb_frame.f_globals.get("__name__"), frame.tb_frame.f_code.co_name, frame.tb_lineno


class JsonLinesFormatter(logging.Formatter):
    """許可リストに従い1行1イベントの JSON を出力する。"""

    def format(self, record: logging.LogRecord) -> str:
        log_type = getattr(record, "mc_log_type", None)
        fields = dict(getattr(record, "mc_fields", {}) or {})
        if log_type not in ALLOWED_FIELDS:
            log_type = "error" if record.levelno >= logging.ERROR else "application"
            fields = {"process": record.name}
        if record.exc_info and log_type == "error":
            exc_type = record.exc_info[0]
            module, function, line = _location(record.exc_info[2])
            fields.setdefault("exception_type", exc_type.__name__ if exc_type else None)
            fields.setdefault("module", module)
            fields.setdefault("function", function)
            fields.setdefault("line", line)
            fields.setdefault("error_type", "system_error")
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, tz=_JST).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "log_type": log_type,
            "request_id": getattr(record, "mc_request_id", None) or current_request_id(),
            "user_id": None if log_type == "job" else current_user_id(),
        }
        for key in ALLOWED_FIELDS[log_type]:
            if key in fields:
                payload[key] = fields[key]
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"), default=str)


def _emit(level: int, log_type: str, fields: dict, exc_info=None) -> None:
    _logger.log(level, log_type, extra={"mc_log_type": log_type, "mc_fields": fields}, exc_info=exc_info)


def access(method: str, path: str, status: int, duration_ms: int) -> None:
    _emit(logging.INFO, "access", {"method": method, "path": path, "status": status, "duration_ms": duration_ms})


def application(process: str, result: str, error_type: str | None = None, level: int = logging.INFO) -> None:
    fields = {"process": process, "result": result}
    if error_type:
        fields["error_type"] = error_type
    _emit(level, "application", fields)


def error(process: str, error_type: str, exc: BaseException | None = None) -> None:
    fields = {"process": process, "error_type": error_type}
    if exc is not None:
        module, function, line = _location(exc.__traceback__)
        fields.update(
            {"exception_type": type(exc).__name__, "module": module, "function": function, "line": line}
        )
    _emit(logging.ERROR, "error", fields)


def integration(
    order_number: str,
    amount: int,
    currency: str,
    result: str,
    transaction_ref: str | None,
    duration_ms: int | None,
    level: int = logging.INFO,
) -> None:
    _emit(
        level,
        "integration",
        {
            "order_number": order_number,
            "amount": amount,
            "currency": currency,
            "result": result,
            "transaction_ref": transaction_ref,
            "duration_ms": duration_ms,
        },
    )


def job(process: str, result: str, counts: dict | None = None, violations: list | None = None,
        error_type: str | None = None, level: int = logging.INFO) -> None:
    fields: dict = {"process": process, "result": result}
    if counts is not None:
        fields["counts"] = counts
    if violations is not None:
        fields["violations"] = violations
    if error_type:
        fields["error_type"] = error_type
    _emit(level, "job", fields)
