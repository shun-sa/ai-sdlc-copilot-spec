# trace: FR-031, NFR-OM-06, NFR-SC-24, CMP-009, CMP-010, IF-016, IF-026
"""CMP-009 支払サービス（FR-031）と CMP-010 決済サービス（模擬）・IF-026 応答形式検証の単体試験。"""

from __future__ import annotations

import dataclasses
import re
from datetime import UTC, datetime
from unittest import mock

import pytest
from _helpers import actor_of, place_order_for, set_status

from core import testhooks
from core.errors import BusinessError, NotFound, PaymentServiceError, ValidationError
from orders.models import Order, OrderStatusHistory, PaymentRecord
from payments import gateway, services
from payments.gateway import PaymentRequest, PaymentResponse
from payments.mock import MockPaymentGateway

REF = re.compile(r"^MOCK-[A-Z0-9]{16}$")


# trace: FR-031, CMP-009
@pytest.fixture
def order(clock, buyer, catalog_data):
    return place_order_for(buyer, catalog_data["mug_blue"], 2)


# trace: FR-031, CMP-009
def _records(order_id):
    return list(PaymentRecord.objects.filter(order_id=order_id).order_by("id").values_list(
        "result", "amount", "transaction_ref"))


# trace: FR-031, CMP-009, IF-016
@pytest.mark.django_db
def test_approved_payment_marks_paid_and_records_once(clock, buyer, order):
    """FR-031 手順8：承認は決済記録（承認・金額＝注文の合計・取引参照番号）・支払済・履歴を記録する。"""

    detail = services.pay(actor_of(buyer), str(order.order_id), {})
    stored = Order.objects.get(pk=order.order_id)
    assert (detail.status, stored.status, stored.paid_at) == ("paid", "paid", clock.now())
    [(result, amount, ref)] = _records(order.order_id)
    assert (result, amount) == ("approved", order.amounts.total) and REF.fullmatch(ref)
    history = OrderStatusHistory.objects.filter(order_id=order.order_id).order_by("-id").first()
    assert (history.from_status, history.to_status, history.actor_role) == ("created", "paid", "buyer")
    with pytest.raises(BusinessError) as again:
        services.pay(actor_of(buyer), order.order_id, {"mock_instruction": "approve"})
    assert again.value.code == "INVALID_ORDER_STATUS" and again.value.context == {"current_status": "paid"}
    assert len(_records(order.order_id)) == 1


# trace: FR-031, CMP-009, IF-016
@pytest.mark.django_db
def test_declined_payment_keeps_created_and_records_decline(clock, buyer, order):
    """E-031-06：否認は決済記録（否認）だけを残し、注文受付のまま。再度支払える。"""

    with pytest.raises(BusinessError) as caught:
        services.pay(actor_of(buyer), order.order_id, {"mock_instruction": " decline "})
    assert caught.value.code == "PAYMENT_DECLINED" and caught.value.http_status == 409
    assert _records(order.order_id) == [("declined", order.amounts.total, None)]
    stored = Order.objects.get(pk=order.order_id)
    assert (stored.status, stored.paid_at) == ("created", None)
    assert OrderStatusHistory.objects.filter(order_id=order.order_id).count() == 1
    assert services.pay(actor_of(buyer), order.order_id, {"mock_instruction": "approve"}).status == "paid"


# trace: FR-031, NFR-OM-06, CMP-009, CMP-010, IF-016, IF-026
@pytest.mark.django_db
@pytest.mark.parametrize(
    ("mode", "instruction"),
    [
        ("connection_error", "approve"),
        ("invalid_result", "approve"),
        ("missing_transaction_ref", "approve"),
        ("invalid_transaction_ref", "approve"),
        ("missing_processed_at", "approve"),
        ("missing_decline_reason", "decline"),
        ("missing_processed_at", "decline"),
    ],
)
def test_integration_errors_record_error_and_keep_created(clock, buyer, order, mode, instruction):
    """E-031-07・IF-01-EXC-04：接続不可・応答不正は連携エラーの決済記録（取引参照番号なし）を残し、注文受付のまま。"""

    testhooks.set_payment_fault(mode)
    with pytest.raises(PaymentServiceError) as caught:
        services.pay(actor_of(buyer), order.order_id, {"mock_instruction": instruction})
    assert caught.value.http_status == 502
    assert _records(order.order_id) == [("error", order.amounts.total, None)]
    assert PaymentRecord.objects.get(order_id=order.order_id).processed_at == clock.now()
    assert Order.objects.get(pk=order.order_id).status == "created"


# trace: FR-031, NFR-OM-06, CMP-009, IF-016
@pytest.mark.django_db
def test_response_after_timeout_is_discarded(clock, buyer, order, settings):
    """手順7・11：待機上限を超えた応答は反映せず連携エラーとする（上限は設定値。試験では短縮）。"""

    settings.PAYMENT_TIMEOUT_SECONDS = 0.2
    testhooks.set_payment_fault("delay", 0.6)
    with pytest.raises(PaymentServiceError):
        services.pay(actor_of(buyer), order.order_id, {})
    assert _records(order.order_id) == [("error", order.amounts.total, None)]
    assert Order.objects.get(pk=order.order_id).status == "created"


# trace: FR-031, CMP-009, IF-016
@pytest.mark.django_db
def test_delayed_response_within_limit_is_accepted(clock, buyer, order, settings):
    settings.PAYMENT_TIMEOUT_SECONDS = 5
    testhooks.set_payment_fault("delay", 0.05)
    assert services.pay(actor_of(buyer), order.order_id, {}).status == "paid"


# trace: FR-031, CMP-009, IF-016
@pytest.mark.django_db
def test_validation_target_and_state_errors_send_no_request(clock, buyer, other_buyer, order):
    """E-031-03〜05：指示不正・他人の注文・注文受付以外では決済要求を送信せず、データを変更しない。"""

    with mock.patch.object(services, "_call", wraps=services._call) as call:
        with pytest.raises(ValidationError) as invalid:
            services.pay(actor_of(buyer), order.order_id, {"mock_instruction": "refund"})
        assert {d.field for d in invalid.value.details} == {"mock_instruction"}
        with pytest.raises(ValidationError):
            services.pay(actor_of(buyer), order.order_id, {"mock_instruction": ""})
        for target in ("abc", "99999999"):
            with pytest.raises(NotFound):
                services.pay(actor_of(buyer), target, {})
        with pytest.raises(NotFound):
            services.pay(actor_of(other_buyer), order.order_id, {})
        for status in ("cancelled",):
            set_status(order.order_id, status)
            with pytest.raises(BusinessError) as state:
                services.pay(actor_of(buyer), order.order_id, {})
            assert state.value.context == {"current_status": status}
        assert call.call_count == 0
    assert _records(order.order_id) == []


# trace: FR-031, NFR-SC-24, CMP-009, IF-026
@pytest.mark.django_db
def test_payment_request_contains_no_personal_information(clock, buyer, order):
    """NFR-SC-24：決済サービスへの要求は注文番号・決済金額・通貨・模擬決済指示だけ。"""

    fixed = datetime(2027, 4, 15, 1, 0, 0, tzinfo=UTC)
    with mock.patch.object(MockPaymentGateway, "charge", autospec=True,
                           side_effect=lambda self, request: PaymentResponse("declined", None, "DECLINED",
                                                                             fixed)) as charge, \
            pytest.raises(BusinessError):
        services.pay(actor_of(buyer), order.order_id, {"mock_instruction": "decline"})
    request = charge.call_args.args[1]
    assert {f.name for f in dataclasses.fields(request)} == {"order_number", "amount", "currency", "mock_instruction"}
    assert (request.order_number, request.amount, request.currency, request.mock_instruction) == (
        order.order_number, order.amounts.total, "JPY", "decline")


# trace: FR-031, CMP-009, IF-026
@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (PaymentResponse("approved", "MOCK-ABCDEFGHIJKLMNOP", None, datetime(2027, 1, 1).astimezone()), "approved"),
        (PaymentResponse("approved", "MOCK-abcdefghijklmnop", None, datetime(2027, 1, 1).astimezone()), "approved"),
        (PaymentResponse("approved", "MOCK-ABCDEFGHIJKLMNO", None, datetime(2027, 1, 1).astimezone()), None),
        (PaymentResponse("approved", "MOCK-ABCDEFGHIJKLMNOP", None, datetime(2027, 1, 1)), None),
        (PaymentResponse("declined", None, "DECLINED", datetime(2027, 1, 1).astimezone()), "declined"),
        (PaymentResponse("declined", None, "", datetime(2027, 1, 1).astimezone()), None),
        (PaymentResponse(None, None, None, datetime(2027, 1, 1).astimezone()), None),
        ("not a response", None),
    ],
)
def test_response_format_validation(response, expected):
    """手順7：取引参照番号「MOCK-」＋半角英数字16文字・処理日時（承認）、否認理由・処理日時（否認）以外は応答不正。"""

    assert services._valid(response) == expected


# trace: FR-031, CMP-010, IF-026
def test_mock_gateway_approves_and_declines():
    """CMP-010：承認は取引参照番号（MOCK-＋英大文字・数字16文字）と処理日時、否認は否認理由 DECLINED と処理日時。"""

    mock_gateway = MockPaymentGateway()
    approved = mock_gateway.charge(PaymentRequest("PO-00000001", 100, "JPY", "approve"))
    declined = mock_gateway.charge(PaymentRequest("PO-00000001", 100, "JPY", "decline"))
    assert approved.result == "approved" and REF.fullmatch(approved.transaction_ref)
    assert approved.processed_at.tzinfo is not None and approved.decline_reason is None
    assert (declined.result, declined.decline_reason, declined.transaction_ref) == ("declined", "DECLINED", None)
    refs = {mock_gateway.charge(PaymentRequest("PO-1", 1, "JPY", "approve")).transaction_ref for _ in range(20)}
    assert len(refs) == 20


# trace: FR-031, CMP-009, IF-026
def test_gateway_is_resolved_from_settings_and_must_implement_interface(settings):
    settings.PAYMENT_GATEWAY_CLASS = "payments.mock.MockPaymentGateway"
    assert isinstance(gateway.get_gateway(), MockPaymentGateway)
    settings.PAYMENT_GATEWAY_CLASS = "collections.OrderedDict"
    gateway._cache.pop("collections.OrderedDict", None)
    with pytest.raises(TypeError):
        gateway.get_gateway()


# trace: FR-031, CMP-009, IF-016
def test_instruction_defaults_to_approve():
    assert services._instruction({}) == "approve"
    assert services._instruction({"mock_instruction": "\tdecline "}) == "decline"
    with pytest.raises(ValidationError):
        services._instruction({"mock_instruction": 1})


# trace: FR-031, CMP-009, IF-026
def test_payment_wait_limit_is_ten_seconds_in_every_environment():
    """E-031-07・IF-026（QR-UT-002）：決済要求の応答待ちの上限は10秒。production・verification・試験設定のいずれの
    設定値も10秒であり、実行中の設定も10秒（UT-125・UT-126 は試験時間短縮のため設定を上書きする）。"""

    from django.conf import settings as active

    from config.settings_base import build
    from core.envconfig import load

    base = {"DJANGO_SECRET_KEY": "k", "POSTGRES_PASSWORD": "p"}
    for env, force_test in ((base, False), ({**base, "MC_ENVIRONMENT": "verification"}, False), (base, True)):
        assert build(load(env, force_test=force_test))["PAYMENT_TIMEOUT_SECONDS"] == 10
    assert active.PAYMENT_TIMEOUT_SECONDS == 10
