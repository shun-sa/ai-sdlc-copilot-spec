# trace: CMP-009, IF-016, DES-008, SEQ-008, EC-034
"""支払サービス（IF-029 の pay）。注文行ロック下で決済要求を1回だけ送信し、最大10秒待つ。

承認：決済記録（approved）・支払済・注文状態履歴を同一トランザクションで確定する。
否認・連携エラー：決済記録だけを確定してから業務エラーを送出する（注文は created のまま）。
10秒超過後に返った応答は破棄する。自動再送しない。
"""

from __future__ import annotations

import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from datetime import datetime

from django.conf import settings
from django.db import transaction

from accounts.services import lock_actor
from core import clock
from core import logging as applog
from core.access import ROLE_BUYER, Actor
from core.errors import BusinessError, ErrorCollector, NotFound, PaymentServiceError
from core.text import norm_text, parse_identifier
from orders import state_machine
from orders.models import Order, OrderStatusHistory, PaymentRecord
from orders.services import OrderDetailView, build_buyer_detail

from .gateway import CURRENCY_JPY, PaymentRequest, PaymentResponse, get_gateway

INSTRUCTIONS = ("approve", "decline")
TRANSACTION_REF_PATTERN = re.compile(r"^MOCK-[A-Za-z0-9]{16}$")
REASON_INSTRUCTION = "模擬決済の結果を選択してください。"

_executor = ThreadPoolExecutor(max_workers=16, thread_name_prefix="payment")


# trace: IF-016, SEQ-008, DES-008, EC-034
def _instruction(data: dict) -> str:
    """模擬決済の結果の指定。NUL（U+0000）を含む値は選択肢外の不備（EC-034）。"""

    value = data.get("mock_instruction") if isinstance(data, dict) else None
    if value is None:
        return "approve"
    text = norm_text(value)
    if text not in INSTRUCTIONS:
        errors = ErrorCollector()
        errors.add("mock_instruction", REASON_INSTRUCTION)
        errors.raise_if_any()
    return text


# trace: CMP-009
def _valid(response: PaymentResponse) -> str | None:
    """応答形式を検証し、正しい形式なら approved／declined、それ以外は None（応答不正）。"""

    if not isinstance(response, PaymentResponse):
        return None
    has_time = isinstance(response.processed_at, datetime) and response.processed_at.tzinfo is not None
    if (
        response.result == "approved"
        and isinstance(response.transaction_ref, str)
        and TRANSACTION_REF_PATTERN.fullmatch(response.transaction_ref)
        and has_time
    ):
        return "approved"
    if response.result == "declined" and response.decline_reason and has_time:
        return "declined"
    return None


# trace: CMP-009
def _call(request: PaymentRequest) -> tuple[PaymentResponse | None, BaseException | None]:
    timeout = getattr(settings, "PAYMENT_TIMEOUT_SECONDS", 10)
    future = _executor.submit(get_gateway().charge, request)
    try:
        return future.result(timeout=timeout), None
    except FutureTimeout as exc:
        future.cancel()
        return None, exc
    except Exception as exc:  # 接続不可（呼出しの例外）は連携エラーとして扱う
        return None, exc


# trace: IF-016
def pay(actor: Actor, order_id, data: dict) -> OrderDetailView:
    """支払（模擬決済、FR-031）。"""

    instruction = _instruction(data or {})
    outcome = None
    with transaction.atomic():
        lock_actor(actor)
        identifier = parse_identifier(order_id)
        order = (
            Order.objects.select_for_update().filter(pk=identifier, buyer_id=actor.user_id).first()
            if identifier
            else None
        )
        if order is None:
            raise NotFound("order")
        if not state_machine.can_pay(order.status):
            raise BusinessError("INVALID_ORDER_STATUS", {"current_status": order.status})

        request = PaymentRequest(order.order_number, order.total, CURRENCY_JPY, instruction)
        applog.integration(order.order_number, order.total, CURRENCY_JPY, "requested", None, None)
        started = time.monotonic()
        response, failure = _call(request)
        duration = int((time.monotonic() - started) * 1000)
        result = _valid(response) if failure is None else None

        if result == "approved":
            now = clock.now()
            PaymentRecord.objects.create(
                order_id=order.id,
                result=PaymentRecord.RESULT_APPROVED,
                amount=order.total,
                transaction_ref=response.transaction_ref,
                processed_at=response.processed_at,
            )
            order.status = state_machine.PAID
            order.paid_at = now
            order.save(update_fields=["status", "paid_at"])
            OrderStatusHistory.objects.create(
                order_id=order.id, from_status=state_machine.CREATED, to_status=state_machine.PAID,
                changed_at=now, actor_id=actor.user_id, actor_role=ROLE_BUYER,
            )
            applog.integration(order.order_number, order.total, CURRENCY_JPY, "approved", response.transaction_ref,
                               duration)
            detail = build_buyer_detail(order)
        elif result == "declined":
            PaymentRecord.objects.create(
                order_id=order.id, result=PaymentRecord.RESULT_DECLINED, amount=order.total, transaction_ref=None,
                processed_at=response.processed_at,
            )
            applog.integration(order.order_number, order.total, CURRENCY_JPY, "declined", None, duration)
            outcome = "declined"
        else:
            PaymentRecord.objects.create(
                order_id=order.id, result=PaymentRecord.RESULT_ERROR, amount=order.total, transaction_ref=None,
                processed_at=clock.now(),
            )
            applog.integration(order.order_number, order.total, CURRENCY_JPY, "error", None, duration,
                               level=logging.WARNING)
            applog.error("pay", "payment_service_error", failure)
            outcome = "error"

    if outcome == "declined":
        applog.application("pay", "declined", "PAYMENT_DECLINED")
        raise BusinessError("PAYMENT_DECLINED")
    if outcome == "error":
        applog.application("pay", "error", "PAYMENT_SERVICE_ERROR", level=logging.WARNING)
        raise PaymentServiceError()
    applog.application("pay", "success")
    return detail
