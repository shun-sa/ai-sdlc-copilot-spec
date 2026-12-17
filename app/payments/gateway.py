# trace: IF-026
"""決済要求インターフェース（IF-026）と、設定 PAYMENT_GATEWAY_CLASS からの実装の解決。

支払サービスはこのインターフェース型でだけ決済サービスを参照し、具象クラスを import しない（NFR-PF-17）。
実装クラスは設定値から解決し、利用者入力では変更できない。
"""

from __future__ import annotations

import abc
import threading
from dataclasses import dataclass
from datetime import datetime

from django.conf import settings
from django.utils.module_loading import import_string

CURRENCY_JPY = "JPY"


@dataclass(frozen=True)
class PaymentRequest:
    """決済要求。個人情報（氏名・住所・電話番号・メールアドレス）を含めない。"""

    order_number: str
    amount: int
    currency: str
    mock_instruction: str


@dataclass(frozen=True)
class PaymentResponse:
    result: str | None
    transaction_ref: str | None
    decline_reason: str | None
    processed_at: datetime | None


class PaymentGateway(abc.ABC):
    @abc.abstractmethod
    def charge(self, request: PaymentRequest) -> PaymentResponse:
        """決済要求を1回送信し、決済応答を返す。接続不可の場合は例外を送出する。"""


_lock = threading.Lock()
_cache: dict[str, PaymentGateway] = {}


def get_gateway() -> PaymentGateway:
    """設定 PAYMENT_GATEWAY_CLASS の実装を返す（クラスパスごとに1インスタンス）。"""

    path = getattr(settings, "PAYMENT_GATEWAY_CLASS", "payments.mock.MockPaymentGateway")
    with _lock:
        gateway = _cache.get(path)
        if gateway is None:
            gateway_class = import_string(path)
            gateway = gateway_class()
            if not isinstance(gateway, PaymentGateway):
                raise TypeError("PAYMENT_GATEWAY_CLASS must implement PaymentGateway")
            _cache[path] = gateway
        return gateway
