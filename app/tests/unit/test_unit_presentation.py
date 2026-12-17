# trace: NFR-LG-02, NFR-EN-04, FR-033, FR-042, SCR-010, SCR-103, CMP-001, CMP-002, IF-001
"""画面の表示規約（総額表示・日時・金額・未設定値・郵便番号・表示名）と API の JSON 表現（IF-001）の単体試験。"""

from __future__ import annotations

import dataclasses
from datetime import UTC, date, datetime

from api import presenters
from core.errors import FieldError
from core.pagination import Page
from web import formatting
from web.templatetags import mc


# trace: NFR-LG-02, SCR-010, CMP-001
def test_price_pair_shows_tax_included_first():
    """CMN-32・UI-25：税込価格を主表示し税抜価格を併記する（例「1,100円（税込）／1,000円（税抜）」）。"""

    assert formatting.price_pair(1000) == "1,100円（税込）／1,000円（税抜）"
    assert mc.price_pair(1999) == "2,198円（税込）／1,999円（税抜）"


# trace: FR-033, SCR-010, CMP-001
def test_amount_datetime_and_unset_formats():
    """UI-23／UI-24／UI-32：金額は3桁区切り＋円、日時は JST の YYYY/MM/DD HH:MM、未設定は「－」。"""

    assert formatting.yen(0) == "0円" and formatting.yen(1234567) == "1,234,567円" and formatting.yen(None) == "－"
    utc = datetime(2027, 4, 30, 15, 0, 59, tzinfo=UTC)
    assert formatting.datetime_text(utc) == "2027/05/01 00:00" and formatting.datetime_text(None) == "－"
    assert mc.dt(utc) == "2027/05/01 00:00" and mc.yen(500) == "500円"
    assert mc.dash(None) == "－" and mc.dash("") == "－" and mc.dash("TRK-1") == "TRK-1"


# trace: FR-033, FR-042, SCR-010, SCR-103, CMP-001
def test_display_names_and_postal_code():
    """UI-27／UI-33：コード値ではなく表示名。郵便番号は 123-4567 形式。"""

    assert formatting.status_label("shipped") == "出荷済" and formatting.status_label(None) == "－"
    assert mc.status_label("cancelled") == "キャンセル済"
    assert mc.payment_label("error") == "連携エラー" and mc.payment_label("x") == "－"
    assert mc.role_label("admin") == "管理者" and mc.role_label("buyer") == "購入者"
    assert formatting.discount_text("percent", 10) == "10%引き"
    assert formatting.discount_text("fixed", 1000) == "1,000円引き"
    coupon = type("Coupon", (), {"discount_type": "fixed", "discount_value": 500})()
    assert mc.discount_text(coupon) == "500円引き"
    assert formatting.postal_text("1234567") == "123-4567" and mc.postal("") == "－"
    assert mc.inapplicable_reason("below_minimum") == "小計が最低購入金額に達していません"
    assert formatting.period_text(datetime(2027, 4, 1, tzinfo=UTC),
                                  datetime(2027, 4, 2, tzinfo=UTC)) == "2027/04/01 09:00〜2027/04/02 09:00"


# trace: FR-033, SCR-010, CMP-001
def test_form_helper_filters():
    assert mc.field_error({"email": "理由"}, "email") == "理由" and mc.field_error(None, "email") == ""
    assert mc.field_error({}, "x") == ""
    assert mc.value_for({"5": "3"}, 5) == "3" and mc.value_for(None, 5) is None


# trace: NFR-EN-04, FR-033, CMP-002, IF-001
def test_json_representation_rules():
    """IF-001：日時は +09:00 付き秒精度の ISO 8601、日付は YYYY-MM-DD、なしは null、データクラスは項目名のまま。"""

    @dataclasses.dataclass(frozen=True)
    class Row:
        at: datetime | None
        day: date
        items: tuple

    value = Row(datetime(2027, 4, 30, 15, 0, 59, 999999, tzinfo=UTC), date(2027, 4, 1), ({"k": 1},))
    assert presenters.to_json(value) == {"at": "2027-05-01T00:00:59+09:00", "day": "2027-04-01", "items": [{"k": 1}]}
    assert presenters.iso(None) is None
    page = presenters.page(Page([Row(None, date(2027, 1, 1), ())], 2, 20, 21, 2))
    assert page == {"results": [{"at": None, "day": "2027-01-01", "items": []}], "page": 2, "page_size": 20,
                    "total_count": 21, "total_pages": 2}
    body = presenters.error_body("VALIDATION_ERROR", "入力内容に誤りがあります。", [FieldError("email", "r")],
                                 {"valid_from": datetime(2027, 1, 1, tzinfo=UTC)})
    assert body == {"error": {"code": "VALIDATION_ERROR", "message": "入力内容に誤りがあります。",
                              "details": [{"field": "email", "reason": "r"}],
                              "context": {"valid_from": "2027-01-01T09:00:00+09:00"}}}
