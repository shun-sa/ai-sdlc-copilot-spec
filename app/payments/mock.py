# trace: CMP-010
"""決済サービス（模擬）（IF-026 の既定実装）。外部へ接続せず、DBにもアクセスしない。

承認：取引参照番号「MOCK-」＋英大文字と数字16文字・処理日時。否認：否認理由 DECLINED・処理日時。
検証環境の試験フックが有効な場合に限り、遅延・接続不可・応答不正を返す（core.testhooks）。
"""

from __future__ import annotations

import secrets
import string
import time

from core import clock, testhooks

from .gateway import PaymentGateway, PaymentRequest, PaymentResponse

_ALPHABET = string.ascii_uppercase + string.digits


def _transaction_ref() -> str:
    return "MOCK-" + "".join(secrets.choice(_ALPHABET) for _ in range(16))


class MockPaymentGateway(PaymentGateway):
    def charge(self, request: PaymentRequest) -> PaymentResponse:
        fault = testhooks.get_payment_fault()
        if fault.delay_seconds > 0:
            time.sleep(fault.delay_seconds)
        if fault.mode == "connection_error":
            raise ConnectionError("mock payment service unavailable")
        now = clock.now()
        if fault.mode == "invalid_result":
            return PaymentResponse("unknown", None, None, now)
        if request.mock_instruction == "decline":
            if fault.mode == "missing_decline_reason":
                return PaymentResponse("declined", None, None, now)
            if fault.mode == "missing_processed_at":
                return PaymentResponse("declined", None, "DECLINED", None)
            return PaymentResponse("declined", None, "DECLINED", now)
        if fault.mode == "missing_transaction_ref":
            return PaymentResponse("approved", None, None, now)
        if fault.mode == "invalid_transaction_ref":
            return PaymentResponse("approved", "MOCK-INVALID", None, now)
        if fault.mode == "missing_processed_at":
            return PaymentResponse("approved", _transaction_ref(), None, None)
        return PaymentResponse("approved", _transaction_ref(), None, now)
