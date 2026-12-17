# trace: FR-010, FR-011, FR-012, FR-040, NFR-SC-24, NFR-LG-02, CMP-005, IF-006, IF-007, IF-008, IF-020, EC-014
"""CMP-005 カタログサービス（FR-010 商品分類一覧・FR-011
商品一覧検索・FR-012 商品詳細・FR-040 在庫単位一覧）の単体試験。"""

from __future__ import annotations

import dataclasses

import pytest
from _helpers import actor_of, at, make_category, make_product, make_sku, make_supplier

from catalog import services
from core.access import Actor
from core.errors import AuthenticationRequired, NotFound, ValidationError


# trace: FR-011, FR-040, CMP-005
def _fields(error):
    return {item.field for item in error.details}


# trace: FR-010, CMP-005, IF-006
@pytest.mark.django_db
def test_categories_depth_first_by_display_order_name_and_registration(catalog_data):
    """FR-010 手順2：深さ優先順。同じ親の中は表示順→分類名（コードポイント）→登録順。"""

    # 文房具（U+6587…）と本（U+672C）は表示順20で同順位 → 分類名のコードポイント順で文房具が先。
    make_category("z-books", "本", display_order=20)
    make_category("a-sub", "Bags", catalog_data["stationery"], display_order=0)
    make_category("a-sub2", "Bags", catalog_data["kitchen"], display_order=20)  # 調理器具と同順位・名称 'B'<'調'
    rows = services.list_categories()
    assert [row.category_code for row in rows] == [
        "kitchen", "tableware", "mugs", "a-sub2", "cookware", "stationery", "a-sub", "z-books",
    ]
    names = {row.category_code: row for row in rows}
    assert names["mugs"].depth == 3 and names["mugs"].parent_category_id == catalog_data["tableware"].id
    assert names["kitchen"].parent_category_id is None and names["kitchen"].display_order == 10
    assert names["kitchen"].category_name == "キッチン"


# trace: FR-010, CMP-005, IF-006
@pytest.mark.django_db
def test_categories_empty_list():
    assert services.list_categories() == []


# trace: FR-011, NFR-LG-02, CMP-005, IF-007
@pytest.mark.django_db
def test_search_default_is_published_products_with_skus_newest_first(catalog_data):
    """FR-011 手順3・7・9：公開かつ在庫単位1件以上（在庫0のみも含む）を新着順。最低税抜・税込価格と在庫有無。"""

    page = services.search_products({})
    assert [row.product_code for row in page.results] == ["P-6", "P-3", "P-2", "P-1"]
    assert (page.page, page.page_size, page.total_count, page.total_pages) == (1, 20, 4, 1)
    jar, note, _board, mug = page.results
    assert (mug.min_price, mug.min_price_incl_tax, mug.in_stock) == (1500, 1650, True)
    assert (jar.min_price, jar.in_stock) == (1200, False)
    assert note.in_stock is True
    assert [(c.category_id, c.category_name) for c in mug.categories] == [(catalog_data["mugs"].id, "マグ")]
    assert "supplier" not in str(dataclasses.asdict(mug))


# trace: FR-011, CMP-005, IF-007
@pytest.mark.django_db
@pytest.mark.parametrize(
    ("sort", "codes"),
    [
        ("newest", ["P-6", "P-3", "P-2", "P-1"]),
        ("price_asc", ["P-3", "P-6", "P-1", "P-2"]),
        ("price_desc", ["P-2", "P-1", "P-6", "P-3"]),
        ("name", ["P-2", "P-6", "P-3", "P-1"]),
        ("  name\t", ["P-2", "P-6", "P-3", "P-1"]),
    ],
)
def test_search_sort_orders(catalog_data, sort, codes):
    assert [row.product_code for row in services.search_products({"sort": sort}).results] == codes


# trace: FR-011, CMP-005, IF-007
@pytest.mark.django_db
def test_search_ties_follow_registration_order(catalog_data):
    """同値は新着順で後に登録された商品から、価格順・商品名順で先に登録された商品から（CMN-39）。"""

    sup = catalog_data["sup_a"]
    first = make_product("T-1", "Same", registered_at=at(2027, 2, 1))
    second = make_product("T-2", "Same", registered_at=at(2027, 2, 1))
    lower = make_product("T-3", "apple", registered_at=at(2026, 1, 1))
    for product in (first, second, lower):
        make_sku(product, sup, f"SKU-{product.code}", price=1500)
    newest = [r.product_code for r in services.search_products({"sort": "newest"}).results]
    assert newest[:2] == ["T-2", "T-1"]
    price = [r.product_code for r in services.search_products({"sort": "price_asc"}).results]
    assert price.index("P-1") < price.index("T-1") < price.index("T-2") < price.index("T-3")
    by_name = [r.product_code for r in services.search_products({"sort": "name"}).results]
    assert by_name.index("T-1") < by_name.index("T-2")
    assert by_name[-1] == "T-3"  # 'a'(0x61) は 'S'(0x53) より後（コードポイント順 CMN-36）


# trace: FR-011, CMP-005, IF-007
@pytest.mark.django_db
def test_search_category_includes_descendants_and_keyword_is_case_insensitive(catalog_data):
    """手順4・5：分類は配下の全分類を含む。キーワードは商品名または商品説明の部分一致（大小区別なし）。"""

    kitchen = services.search_products({"category_id": str(catalog_data["kitchen"].id)})
    assert {r.product_code for r in kitchen.results} == {"P-1", "P-2", "P-6"}
    tableware = services.search_products({"category_id": catalog_data["tableware"].id})
    assert [r.product_code for r in tableware.results] == ["P-1"]
    assert [r.product_code for r in services.search_products({"keyword": " mUG "}).results] == ["P-1"]
    assert [r.product_code for r in services.search_products({"keyword": "OAK"}).results] == ["P-2"]
    both = services.search_products({"category_id": catalog_data["kitchen"].id, "keyword": "方眼"})
    assert both.total_count == 0 and both.total_pages == 0 and both.results == []


# trace: FR-011, CMP-005, IF-007
@pytest.mark.django_db
def test_search_keyword_boundary_and_all_invalid_fields(catalog_data):
    """E-011-01：分類ID未登録・キーワード51文字以上・並び順不正・ページ不正を全項目まとめて通知する。"""

    assert services.search_products({"keyword": "あ" * 50}).total_count == 0
    with pytest.raises(ValidationError) as caught:
        services.search_products({"category_id": "999999", "keyword": "あ" * 51, "sort": "popular", "page": "0"})
    assert _fields(caught.value) == {"category_id", "keyword", "sort", "page"}
    with pytest.raises(ValidationError) as typed:
        services.search_products({"category_id": "abc", "keyword": 5, "sort": 3})
    assert _fields(typed.value) == {"category_id", "keyword", "sort"}


# trace: FR-011, CMP-005, IF-007, EC-014
@pytest.mark.django_db
def test_search_pages_of_twenty_and_beyond_last_page_is_empty(catalog_data):
    """手順8：1ページ20件。総ページ数を超えるページ番号は0件の一覧（エラーにしない）。"""

    sup = catalog_data["sup_a"]
    for index in range(17):
        product = make_product(f"Q-{index:02d}", f"Bulk {index:02d}", registered_at=at(2026, 6, 1, 0, index))
        make_sku(product, sup, f"BULK-{index:02d}", price=100)
    first = services.search_products({"page": "1"})
    second = services.search_products({"page": "2"})
    beyond = services.search_products({"page": "3"})
    assert (len(first.results), first.total_count, first.total_pages) == (20, 21, 2)
    assert len(second.results) == 1 and beyond.results == [] and beyond.total_count == 21
    assert {r.product_id for r in first.results}.isdisjoint({r.product_id for r in second.results})


# trace: FR-011, CMP-005, IF-007, EC-014
@pytest.mark.django_db
def test_search_page_with_more_than_4300_digits_returns_empty_page(catalog_data):
    """CMN-35：1以上の整数で総ページ数を超えるページ番号は0件の一覧であり、桁数が多くても例外にしない。"""

    page = services.search_products({"page": "9" * 4301})
    assert page.results == [] and page.total_count == 4


# trace: FR-012, NFR-LG-02, CMP-005, IF-008
@pytest.mark.django_db
def test_product_detail_with_skus_in_code_point_order(catalog_data):
    """FR-012：公開商品の詳細。在庫単位は SKU のコードポイント順、税込価格・在庫有無を返す。"""

    detail = services.get_product(str(catalog_data["mug"].id))
    assert (detail.product_code, detail.product_name, detail.description) == ("P-1", "Stone Mug", "陶器のマグ")
    assert [(s.sku, s.price, s.price_incl_tax, s.stock_quantity, s.in_stock) for s in detail.skus] == [
        ("MUG-BL", 1500, 1650, 20, True), ("MUG-WH", 1500, 1650, 3, True)]
    assert [c.category_name for c in detail.categories] == ["マグ"]
    jar = services.get_product(catalog_data["jar"].id)
    assert [s.in_stock for s in jar.skus] == [False]


# trace: FR-012, CMP-005, IF-008
@pytest.mark.django_db
@pytest.mark.parametrize("key", ["hidden", "no_sku", "missing", "text", "zero"])
def test_product_detail_not_found_cases_are_indistinguishable(catalog_data, key):
    """E-012：存在しない・非公開・在庫単位なし・解釈不能を区別せず対象なしとする。"""

    value = {"hidden": catalog_data["hidden"].id, "no_sku": catalog_data["no_sku"].id, "missing": "99999999",
             "text": "abc", "zero": "0"}[key]
    with pytest.raises(NotFound) as caught:
        services.get_product(value)
    assert caught.value.message == "指定した商品が見つかりません。" and caught.value.http_status == 404


# trace: FR-040, CMP-005, IF-020
@pytest.mark.django_db
def test_admin_sku_list_includes_unpublished_and_zero_stock_in_sku_order(catalog_data, admin):
    """FR-040 手順5・10・12：非公開商品・在庫0を含む全在庫単位を SKU 昇順で返し、在庫5以下を低在庫とする。"""

    make_sku(catalog_data["board"], catalog_data["sup_a"], "BRD-S", price=2000, stock=6)
    page = services.list_skus_admin(actor_of(admin), {})
    assert [row.sku for row in page.results] == [
        "BRD-L", "BRD-S", "JAR-500", "MUG-BL", "MUG-WH", "NOTE-DT", "NOTE-GR", "POT-WH"]
    by_sku = {row.sku: row for row in page.results}
    assert by_sku["POT-WH"].is_published is False and by_sku["POT-WH"].is_low_stock is True
    assert by_sku["BRD-S"].is_low_stock is False and by_sku["NOTE-DT"].is_low_stock is True
    assert by_sku["MUG-BL"].supplier_name == "仕入エー" and by_sku["MUG-BL"].product_code == "P-1"
    assert (page.page_size, page.total_count, page.total_pages) == (50, 8, 1)


# trace: FR-040, CMP-005, IF-020
@pytest.mark.django_db
def test_admin_sku_filters_are_combined_with_and(catalog_data, admin):
    """FR-040 手順6〜9：SKU 前方一致（大小区別なし）、商品
    名部分一致、仕入先完全一致、低在庫のみ を「かつ」で組み合わせる。"""

    actor = actor_of(admin)
    assert [r.sku for r in services.list_skus_admin(actor, {"sku": " mug "}).results] == ["MUG-BL", "MUG-WH"]
    assert [r.sku for r in services.list_skus_admin(actor, {"sku": "UG"}).results] == []
    assert [r.sku for r in services.list_skus_admin(actor, {"product_name": "note"}).results] == ["NOTE-DT", "NOTE-GR"]
    supplier_b = str(catalog_data["sup_b"].id)
    assert [r.sku for r in services.list_skus_admin(actor, {"supplier_id": supplier_b}).results] == [
        "BRD-L", "JAR-500", "NOTE-DT", "NOTE-GR"]
    low = services.list_skus_admin(actor, {"low_stock_only": "true"})
    assert [r.sku for r in low.results] == ["JAR-500", "MUG-WH", "NOTE-DT", "POT-WH"]
    combined = services.list_skus_admin(actor, {"supplier_id": supplier_b, "low_stock_only": True, "sku": "n"})
    assert [r.sku for r in combined.results] == ["NOTE-DT"]
    assert services.list_skus_admin(actor, {"low_stock_only": "false"}).total_count == 7
    assert services.list_skus_admin(actor, {"low_stock_only": ""}).total_count == 7
    assert services.list_skus_admin(actor, {"page": "2"}).results == []


# trace: FR-040, CMP-005, IF-020
@pytest.mark.django_db
def test_admin_sku_list_reports_all_invalid_conditions(catalog_data, admin):
    """E-040-03：SKU 33文字以上・商品名101文字以上・未登録の仕入先・低在庫のみ不正・ページ不正を全項目通知する。"""

    actor = actor_of(admin)
    assert services.list_skus_admin(actor, {"sku": "A" * 32, "product_name": "あ" * 100}).total_count == 0
    with pytest.raises(ValidationError) as caught:
        services.list_skus_admin(actor, {"sku": "A" * 33, "product_name": "あ" * 101, "supplier_id": "999999",
                                         "low_stock_only": "yes", "page": "x"})
    assert _fields(caught.value) == {"sku", "product_name", "supplier_id", "low_stock_only", "page"}
    with pytest.raises(ValidationError) as typed:
        services.list_skus_admin(actor, {"sku": 1, "product_name": 2, "supplier_id": "abc", "low_stock_only": 3})
    assert _fields(typed.value) == {"sku", "product_name", "supplier_id", "low_stock_only"}


# trace: FR-040, CMP-005, IF-020
@pytest.mark.django_db
def test_admin_queries_require_existing_actor_and_suppliers_are_code_ordered(catalog_data, admin):
    make_supplier("SUP-0", "先頭")
    assert [s.supplier_code for s in services.list_suppliers(actor_of(admin))] == ["SUP-0", "SUP-A", "SUP-B"]
    ghost = Actor(987654, "admin")
    with pytest.raises(AuthenticationRequired):
        services.list_skus_admin(ghost, {})
    with pytest.raises(AuthenticationRequired):
        services.list_suppliers(ghost)
