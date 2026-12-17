# trace: FR-060, NFR-OM-04, NFR-OM-13, NFR-SC-01, NFR-SC-06, NFR-SC-15, NFR-EN-04, CMP-011, IF-027
"""CMP-011 初期データ一括投入（FR-060、IF-027）の解釈・全件検証・削除・登録と管理コマンドの単体試験。"""

from __future__ import annotations

import json
from io import StringIO
from pathlib import Path
from unittest import mock

import pytest
from _helpers import api_token, at, make_user, place_order_for
from django.core.management import call_command
from django.core.management.base import CommandError

from accounts.models import ApiToken, AuditLog, User
from cart.models import Cart, CartItem
from catalog.models import Category, Coupon, Product, ProductCategory, Sku, Supplier
from operations import seed_loader
from operations.management.commands.load_initial_data import Command
from orders.models import Order, OrderStatusHistory
from web.models import FormSubmission

SEED = Path(__file__).resolve().parents[2] / "seed" / "initial_data.json"


# trace: FR-060, CMP-011
def document(**overrides):
    base = {
        "users": [{"email": " Ops.Admin@Example.com ", "password": "Adm1nPassw0rd", "name": " 管理 花子 ",
                   "role": "admin"},
                  {"email": "shop@example.com", "password": "Sh0pPassw0rd", "name": "購入 次郎", "role": "buyer"}],
        "suppliers": [{"code": "SUP-01", "name": "架空仕入"}],
        "categories": [{"code": "top", "name": "トップ"},
                       {"code": "mid", "name": "ミドル", "parent_code": "top", "display_order": 5},
                       {"code": "leaf", "name": "リーフ", "parent_code": "mid"}],
        "products": [{"code": "PRD-1", "name": "商品1", "category_codes": ["leaf", "top"],
                      "registered_at": "2027-01-02T03:04:05+09:00"},
                     {"code": "PRD-2", "name": "商品2", "description": " 説明 ", "is_published": False}],
        "skus": [{"sku": "SKU-1", "product_code": "PRD-1", "supplier_code": "SUP-01", "spec_name": "標準",
                  "price": 9999999, "stock_quantity": 99999}],
        "coupons": [{"code": "CP-1", "name": "クーポン", "discount_type": "percent", "discount_value": 100,
                     "valid_from": "2027-01-01T00:00:00", "valid_to": "2027-01-01T00:00:00+09:00"}],
    }
    base.update(overrides)
    return base


# trace: FR-060, NFR-EN-04, CMP-011
def write(tmp_path, value, name="seed.json", *, bom=False):
    path = tmp_path / name
    text = json.dumps(value, ensure_ascii=False)
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))
    return path


# trace: FR-060, CMP-011
def violations_of(tmp_path, value, *, reset=False):
    with pytest.raises(seed_loader.SeedError) as caught:
        seed_loader.load(write(tmp_path, value), do_reset=reset)
    return {(v.data, v.row, v.field) for v in caught.value.violations}, caught.value


# trace: FR-060, NFR-SC-01, NFR-EN-04, CMP-011, IF-027
@pytest.mark.django_db
def test_load_registers_all_rows_with_defaults_and_audit(clock, tmp_path):
    """FR-060 手順4・10・11：正規化・既定値設定のうえ記載順に登録し、件数付きの監査ログ（成功）を1件記録する。"""

    counts = seed_loader.load(write(tmp_path, document(), bom=True), do_reset=False)
    assert counts == {"users": 2, "suppliers": 1, "categories": 3, "products": 2, "product_categories": 2,
                      "skus": 1, "coupons": 1}
    admin = User.objects.get(email="ops.admin@example.com")
    assert (admin.name, admin.role, admin.registered_at) == ("管理 花子", "admin", clock.now())
    assert admin.password != "Adm1nPassw0rd" and admin.check_password("Adm1nPassw0rd")
    depths = dict(Category.objects.values_list("code", "depth"))
    assert depths == {"top": 1, "mid": 2, "leaf": 3}
    assert Category.objects.get(code="top").display_order == 0
    first, second = Product.objects.order_by("id")
    assert (first.code, first.is_published, first.description, first.registered_at) == (
        "PRD-1", True, "", at(2027, 1, 2, 3, 4, 5))
    assert (second.is_published, second.description, second.registered_at) == (False, "説明", clock.now())
    assert set(ProductCategory.objects.values_list("category__code", flat=True)) == {"leaf", "top"}
    sku = Sku.objects.get()
    assert (sku.price, sku.stock_quantity, sku.updated_at) == (9999999, 99999, clock.now())
    coupon = Coupon.objects.get()
    assert (coupon.minimum_amount, coupon.valid_from, coupon.valid_to) == (0, at(2027, 1, 1), at(2027, 1, 1))
    log = AuditLog.objects.get()
    assert (log.event_type, log.result, log.user_id, log.occurred_at) == ("initial_data_load", "success", None,
                                                                          clock.now())
    assert json.loads(log.detail) == counts


# trace: FR-060, NFR-SC-15, CMP-011, IF-027
@pytest.mark.django_db
def test_bundled_initial_data_loads(clock):
    """同梱の定義ファイル（app/seed/initial_data.json）が違反なく投入でき、管理者は投入でのみ作成される。"""

    counts = seed_loader.load(SEED, do_reset=True)
    assert counts == {"users": 4, "suppliers": 2, "categories": 7, "products": 6, "product_categories": 6,
                      "skus": 8, "coupons": 4}
    assert User.objects.filter(role="admin").count() == 2


# trace: FR-060, NFR-OM-13, CMP-011, IF-027
@pytest.mark.django_db
def test_value_domain_violations_are_all_reported_and_nothing_loaded(clock, tmp_path):
    """E-060-04：判定を中断せず全行・全項目の値域違反を記録し、何も登録しない。"""

    bad = document(
        users=[{"email": "bad", "password": "short", "name": "", "role": "owner", "extra": 1},
               {"password": "abcdefgh1", "name": "x" * 51, "role": "buyer"}, "not-object"],
        suppliers=[{"code": "sup-lower", "name": "x" * 101}],
        categories=[{"code": "UPPER", "name": "n", "display_order": 1000}],
        products=[{"code": "P", "name": "n", "description": "x" * 2001, "is_published": "yes",
                   "category_codes": "top", "registered_at": "2027-02-30T00:00:00"}],
        skus=[{"sku": "S", "product_code": "P", "supplier_code": "SUP-01", "spec_name": "s", "price": -1,
               "stock_quantity": 100000}],
        coupons=[{"code": "C", "name": "c", "discount_type": "percent", "discount_value": 101,
                  "valid_from": "2027-02-01T00:00:00", "valid_to": "2027-01-01T00:00:00"},
                 {"code": "C2", "name": "c", "discount_type": "rate", "discount_value": 1,
                  "valid_from": "2027-01-01 00:00:00", "valid_to": None}],
    )
    found, _ = violations_of(tmp_path, bad)
    assert {
        ("users", 1, "email"), ("users", 1, "password"), ("users", 1, "name"), ("users", 1, "role"),
        ("users", 1, "extra"), ("users", 2, "email"), ("users", 2, "name"), ("users", 3, "-"),
        ("suppliers", 1, "code"), ("suppliers", 1, "name"), ("categories", 1, "code"),
        ("categories", 1, "display_order"), ("products", 1, "description"), ("products", 1, "is_published"),
        ("products", 1, "category_codes"), ("products", 1, "registered_at"), ("skus", 1, "price"),
        ("skus", 1, "stock_quantity"), ("coupons", 1, "discount_value"), ("coupons", 1, "valid_from"),
        ("coupons", 2, "discount_type"), ("coupons", 2, "valid_from"), ("coupons", 2, "valid_to"),
    } <= found
    assert User.objects.count() == 0 and Supplier.objects.count() == 0


# trace: FR-060, CMP-011, IF-027
@pytest.mark.django_db
def test_uniqueness_reports_second_occurrence_and_existing_keys(clock, tmp_path):
    """E-060-05：定義ファイル内の重複は2回目以降の行、登録済みとの重複は追加投入（--reset なし）時だけ違反。"""

    make_user("shop@example.com")
    dup = document(suppliers=[{"code": "SUP-01", "name": "a"}, {"code": "SUP-01", "name": "b"}],
                   categories=[{"code": "top", "name": "同名"}, {"code": "top2", "name": "同名"},
                               {"code": "c3", "name": "子", "parent_code": "top"}])
    found, _ = violations_of(tmp_path, dup)
    assert ("suppliers", 2, "code") in found and ("suppliers", 1, "code") not in found
    assert ("categories", 2, "name") in found and ("users", 2, "email") in found
    assert seed_loader.load(write(tmp_path, dup | {"suppliers": [{"code": "SUP-01", "name": "a"}],
                                                   "categories": [{"code": "top", "name": "同名"},
                                                                  {"code": "c3", "name": "子", "parent_code": "top"}],
                                                   "products": [], "skus": []}), do_reset=True)["users"] == 2


# trace: FR-060, CMP-011, IF-027
@pytest.mark.django_db
def test_reference_depth_and_cycle_violations(clock, tmp_path):
    """E-060-05：参照先なし・4階層目以降・循環・同じ商品での分類の重複指定を違反とする。"""

    bad = document(
        categories=[{"code": "a", "name": "A"}, {"code": "b", "name": "B", "parent_code": "a"},
                    {"code": "c", "name": "C", "parent_code": "b"}, {"code": "d", "name": "D", "parent_code": "c"},
                    {"code": "x", "name": "X", "parent_code": "y"}, {"code": "y", "name": "Y", "parent_code": "x"},
                    {"code": "m", "name": "M", "parent_code": "missing"}],
        products=[{"code": "PRD-1", "name": "p", "category_codes": ["a", "a", "nope"]}],
        skus=[{"sku": "SKU-1", "product_code": "NOPE", "supplier_code": "NOPE", "spec_name": "s", "price": 1,
               "stock_quantity": 1}],
    )
    found, error = violations_of(tmp_path, bad)
    assert {("categories", 4, "parent_code"), ("categories", 5, "parent_code"), ("categories", 6, "parent_code"),
            ("categories", 7, "parent_code"), ("products", 1, "category_codes"), ("skus", 1, "product_code"),
            ("skus", 1, "supplier_code")} <= found
    reasons = {(v.data, v.row): v.reason for v in error.violations if v.field == "parent_code"}
    assert reasons[("categories", 4)] == seed_loader.R_DEPTH and reasons[("categories", 5)] == seed_loader.R_CYCLE
    assert ("categories", 3, "parent_code") not in found


# trace: FR-060, CMP-011, IF-027
@pytest.mark.django_db
def test_additional_load_can_reference_existing_rows(clock, tmp_path):
    """--reset なしの追加投入は登録済みの分類・商品・仕入先を参照先に含める。"""

    seed_loader.load(write(tmp_path, document(), "first.json"), do_reset=False)
    extra = {"categories": [{"code": "deep", "name": "深い", "parent_code": "leaf"}],
             "skus": [{"sku": "SKU-2", "product_code": "PRD-2", "supplier_code": "SUP-01", "spec_name": "s",
                       "price": 0, "stock_quantity": 0}],
             "products": [{"code": "PRD-3", "name": "p3", "category_codes": ["mid"]}]}
    found, _ = violations_of(tmp_path, extra)
    assert found == {("categories", 1, "parent_code")}  # 既存の leaf（3階層）の子は4階層目
    extra["categories"] = [{"code": "ok", "name": "OK", "parent_code": "mid"}]
    counts = seed_loader.load(write(tmp_path, extra, "second.json"), do_reset=False)
    assert (counts["categories"], counts["skus"], counts["products"]) == (1, 1, 1)
    assert Category.objects.get(code="ok").depth == 3


# trace: FR-060, NFR-OM-04, CMP-011, IF-027
@pytest.mark.django_db
def test_reset_deletes_all_business_data_but_keeps_audit_log(clock, tmp_path, buyer, catalog_data, client):
    """FR-060 手順9・NFR-OM-04：--reset は監査ログ以外の全データ（注文・カート・トークン・セッション等）を削除する。"""

    place_order_for(buyer, catalog_data["mug_blue"], 1)
    api_token(buyer)
    client.force_login(buyer)
    FormSubmission.objects.create(token="a" * 32, owner_key="b" * 64, status="DONE", created_at=clock.now())
    AuditLog.objects.create(occurred_at=clock.now(), event_type="logout", user_id=buyer.id, result="success")
    from django.contrib.sessions.models import Session

    assert Session.objects.exists()
    counts = seed_loader.load(write(tmp_path, document()), do_reset=True)
    for model in (Order, OrderStatusHistory, Cart, CartItem, ApiToken, Session, FormSubmission):
        assert not model.objects.exists(), model.__name__
    assert not User.objects.filter(pk=buyer.pk).exists()
    assert User.objects.count() == 2 and Supplier.objects.count() == 1 and counts["skus"] == 1
    assert AuditLog.objects.filter(event_type="logout").count() == 1
    again = seed_loader.load(write(tmp_path, document()), do_reset=True)
    assert again == counts and User.objects.count() == 2
    assert AuditLog.objects.filter(event_type="initial_data_load", result="success").count() == 2


# trace: FR-060, NFR-OM-13, CMP-011, IF-027
@pytest.mark.django_db
def test_rerun_without_reset_is_duplicate_and_adds_nothing(clock, tmp_path):
    """二重実行防止：同じ定義ファイルを --reset なしで再実行すると全行が業務キー重複となり、データは増えない。"""

    path = write(tmp_path, document())
    seed_loader.load(path, do_reset=False)
    with pytest.raises(seed_loader.SeedError) as caught:
        seed_loader.load(path, do_reset=False)
    assert {v.reason for v in caught.value.violations} >= {seed_loader.R_DUPLICATE_DB}
    assert User.objects.count() == 2 and Sku.objects.count() == 1


# trace: FR-060, NFR-EN-04, CMP-011, IF-027
@pytest.mark.parametrize(
    ("content", "fragment"),
    [
        ("当て".encode("cp932"), "文字コードの誤り"),
        (b"{not json", "記載形式の誤り"),
        (b"[]", "トップレベルはオブジェクト"),
        (b'{"users": [], "orders": []}', "トップレベルのキー"),
        (b'{"users": {}}', "配列"),
        (b'{"skus": [{"price": NaN}]}', "記載形式の誤り"),
    ],
    ids=["cp932", "broken-json", "top-array", "unknown-key", "not-array", "nan-constant"],
)
def test_unparseable_files_are_input_errors(tmp_path, content, fragment):
    """E-060-03：UTF-8 でない・記載形式の誤りは解釈できない旨と理由を示す。"""

    path = tmp_path / "bad.json"
    path.write_bytes(content)
    with pytest.raises(seed_loader.SeedError) as caught:
        seed_loader.parse_file(path)
    assert fragment in caught.value.reason and caught.value.violations == []


# trace: FR-060, CMP-011, IF-027
def test_missing_file_is_reported(tmp_path):
    with pytest.raises(seed_loader.SeedError) as caught:
        seed_loader.parse_file(tmp_path / "none.json")
    assert "見つからない" in caught.value.reason


# trace: FR-060, NFR-SC-06, NFR-OM-13, CMP-011, IF-027
@pytest.mark.django_db
def test_command_reports_violations_without_values_and_audits_failure(clock, tmp_path):
    """E-060-04/05 の通知：データ名・行番号・項目名・理由だけを全件示し、値（メール・パスワード・氏名）は示さない。"""

    path = write(tmp_path, document(users=[{"email": "leak@example.com", "password": "leakpass", "name": "漏洩 氏名",
                                            "role": "buyer"}, {"email": "leak@example.com", "password": "Leak1pass",
                                                               "name": "n", "role": "buyer"}]))
    with pytest.raises(CommandError) as caught:
        call_command("load_initial_data", str(path))
    text = str(caught.value)
    assert caught.value.returncode == 1
    assert "利用者 1 password" in text and "利用者 2 email" in text and "何も投入しませんでした。" in text
    for secret in ("leak@example.com", "leakpass", "Leak1pass", "漏洩 氏名"):
        assert secret not in text
    log = AuditLog.objects.get()
    assert (log.result, log.user_id) == ("failure", None)
    assert json.loads(log.detail) == seed_loader.zero_counts()
    assert User.objects.count() == 0


# trace: FR-060, NFR-SC-06, CMP-011, IF-027
@pytest.mark.django_db
def test_command_success_prints_counts_only(clock, tmp_path, capsys):
    out = StringIO()
    call_command("load_initial_data", str(write(tmp_path, document())), "--reset", stdout=out)
    text = out.getvalue()
    assert "初期データ一括投入に成功しました。" in text and "利用者: 2件" in text and "商品分類所属: 2件" in text
    assert "ops.admin@example.com" not in text and "Adm1nPassw0rd" not in text


# trace: FR-060, CMP-011, IF-027
@pytest.mark.django_db
def test_command_argument_errors_exit_2_and_audit_failure(clock):
    """E-060-01：定義ファイル未指定・指定できない実行条件は終了コード2、監査ログに失敗を1件記録する。"""

    from django.db import connections

    # 管理コマンドの終了処理が試験用トランザクションの接続を閉じないようにする（判定対象外の後始末だけを抑止）
    with mock.patch.object(connections, "close_all"), pytest.raises(SystemExit) as missing:
        Command().run_from_argv(["manage.py", "load_initial_data"])
    assert missing.value.code == 2
    with pytest.raises(CommandError) as unknown:
        call_command("load_initial_data", "a.json", "--force")
    assert unknown.value.returncode == 2
    assert list(AuditLog.objects.values_list("result", flat=True)) == ["failure", "failure"]


# trace: FR-060, CMP-011, IF-027
@pytest.mark.django_db
def test_command_missing_file_exit_1(clock, tmp_path):
    with pytest.raises(CommandError) as caught:
        call_command("load_initial_data", str(tmp_path / "missing.json"))
    assert caught.value.returncode == 1 and "missing.json" in str(caught.value)
    assert AuditLog.objects.get().result == "failure"


# trace: FR-060, CMP-011, IF-027
@pytest.mark.django_db
def test_command_system_error_rolls_back_and_audits(clock, tmp_path):
    """E-060-06：登録中のシステム障害は削除・登録を取り消し、システム障害の旨と監査ログ（失敗）を残す。"""

    with mock.patch.object(seed_loader, "insert_all", side_effect=RuntimeError("disk")), \
            pytest.raises(CommandError) as caught:
        call_command("load_initial_data", str(write(tmp_path, document())))
    assert caught.value.returncode == 1 and "システム障害" in str(caught.value) and "disk" not in str(caught.value)
    assert Supplier.objects.count() == 0 and AuditLog.objects.get().result == "failure"


# trace: FR-060, CMP-011, IF-027
@pytest.mark.django_db
def test_integrity_error_during_insert_is_duplicate_business_error(clock, tmp_path):
    from django.db import IntegrityError

    with mock.patch.object(seed_loader, "insert_all", side_effect=IntegrityError("dup")), \
            pytest.raises(seed_loader.SeedError) as caught:
        seed_loader.load(write(tmp_path, document()), do_reset=False)
    assert "重複" in caught.value.reason


# trace: FR-060, CMP-011, IF-027
@pytest.mark.django_db
def test_reset_refuses_when_registry_differs(clock, tmp_path):
    with mock.patch.object(seed_loader, "expected_reset_labels", return_value={"accounts.user"}), \
            pytest.raises(RuntimeError):
        seed_loader.reset_all()
