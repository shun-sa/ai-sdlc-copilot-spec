# trace: FR-010, FR-011, FR-012, AC-UC-003-001, AC-UC-003-002, AC-UC-003-003, AC-UC-003-004, AC-UC-003-005
# trace: AC-UC-003-006, AC-UC-003-007, AC-UC-003-008, AC-UC-003-009, AC-UC-003-010, AC-UC-003-011, AC-UC-003-012
# trace: AC-UC-003-013, AC-UC-003-014, AC-UC-003-015, AC-UC-003-016, AC-UC-003-017, CMP-005, CMP-007, IF-001, IF-006
# trace: IF-007, IF-008, SEQ-004, EC-014, EC-015
"""商品分類一覧・商品一覧検索・商品詳細の Web API と DB（分類・商品・在庫単位）の結合試験。"""

from __future__ import annotations

import pytest
from _helpers import (
    anonymous_api,
    api_for,
    at,
    error_of,
    fields_of,
    make_category,
    make_product,
    make_sku,
    make_supplier,
)


# trace: FR-010, IF-006, CMP-005, SEQ-004
@pytest.mark.django_db
def test_categories_depth_first_order_and_empty(clock):
    # 検証する受入条件・関連設計: AC-UC-003-001, AC-UC-003-002
    api = anonymous_api()
    assert api.get("/api/categories") == (200, [])
    root_b = make_category("b", "Bravo", display_order=1)
    root_a = make_category("a", "Alpha", display_order=1)
    child = make_category("a1", "子", root_a, display_order=5)
    grand = make_category("a11", "孫", child)
    first = make_category("z", "Zeta", display_order=0)
    status, body = api.get("/api/categories?ignored=1")
    assert status == 200
    assert [row["category_id"] for row in body] == [first.id, root_a.id, child.id, grand.id, root_b.id]
    assert body[2] == {"category_id": child.id, "category_code": "a1", "category_name": "子",
                       "parent_category_id": root_a.id, "depth": 2, "display_order": 5}
    assert body[0]["parent_category_id"] is None and body[3]["depth"] == 3


# trace: FR-011, IF-007, CMP-005, CMP-007, SEQ-004
@pytest.mark.django_db
def test_product_search_targets_published_with_skus_and_prices(clock, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-003-002, AC-UC-003-003, AC-UC-003-013, AC-UC-003-014
    status, body = anonymous_api().get("/api/products")
    assert status == 200
    names = [row["product_name"] for row in body["results"]]
    assert names == ["Glass Jar", "Note A5", "Cutting Board", "Stone Mug"]
    assert (body["page"], body["page_size"], body["total_count"], body["total_pages"]) == (1, 20, 4, 1)
    jar = body["results"][0]
    assert jar["in_stock"] is False and jar["min_price"] == 1200 and jar["min_price_incl_tax"] == 1320
    mug = body["results"][3]
    assert set(mug) == {"product_id", "product_code", "product_name", "min_price", "min_price_incl_tax", "in_stock",
                        "categories"}
    assert mug["in_stock"] is True and mug["categories"] == [{"category_id": catalog_data["mugs"].id,
                                                              "category_name": "マグ"}]
    make_sku(catalog_data["board"], catalog_data["sup_a"], "BRD-S", price=1999, stock=1, spec="S")
    board = next(r for r in anonymous_api().get("/api/products")[1]["results"] if r["product_name"] == "Cutting Board")
    assert (board["min_price"], board["min_price_incl_tax"]) == (1999, 2198)


# trace: FR-011, IF-007, CMP-005
@pytest.mark.django_db
def test_product_search_category_subtree_keyword_and_escape(clock, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-003-004, AC-UC-003-005, AC-UC-003-006
    api = anonymous_api()
    kitchen = catalog_data["kitchen"].id
    def names(query):
        return [r["product_name"] for r in api.get("/api/products" + query)[1]["results"]]
    assert names(f"?category_id={kitchen}") == ["Glass Jar", "Cutting Board", "Stone Mug"]
    from catalog.models import ProductCategory

    ProductCategory.objects.create(product=catalog_data["mug"], category=catalog_data["cookware"])
    assert names(f"?category_id={kitchen}") == ["Glass Jar", "Cutting Board", "Stone Mug"]
    assert names(f"?category_id={kitchen}&keyword=%20%20MUG%20") == ["Stone Mug"]
    assert names("?keyword=OAK") == ["Cutting Board"]
    special = make_product("P-9", "100%_off", registered_at=at(2027, 2, 1), categories=[catalog_data["stationery"]])
    make_sku(special, catalog_data["sup_a"], "SP-1")
    assert names("?keyword=%25") == ["100%_off"] and names("?keyword=_") == ["100%_off"]
    assert names("?keyword=0%25_") == ["100%_off"] and names("?keyword=x%25") == []


# trace: FR-011, IF-007, IF-001, EC-014
@pytest.mark.django_db
def test_product_sort_orders_ties_and_paging(clock):
    # 検証する受入条件・関連設計: AC-UC-003-007, AC-UC-003-008
    supplier = make_supplier("S")
    for number in range(25):
        product = make_product(f"Q-{number:02d}", f"Item{number:02d}", registered_at=at(2027, 1, 1 + number % 3))
        make_sku(product, supplier, f"Q-{number:02d}", price=1000 + (number % 2) * 100)
    api = anonymous_api()
    status, page1 = api.get("/api/products?sort=price_asc")
    assert status == 200 and (page1["total_count"], page1["total_pages"], len(page1["results"])) == (25, 2, 20)
    prices = [row["min_price"] for row in page1["results"]]
    assert prices == sorted(prices)
    tied = [row["product_code"] for row in page1["results"] if row["min_price"] == 1000]
    assert tied == sorted(tied)
    assert len(api.get("/api/products?sort=price_asc&page=2")[1]["results"]) == 5
    assert api.get("/api/products?page=3")[1]["results"] == []
    desc = [row["min_price"] for row in api.get("/api/products?sort=price_desc")[1]["results"]]
    assert desc == sorted(desc, reverse=True)
    by_name = [row["product_name"] for row in api.get("/api/products?sort=name")[1]["results"]]
    assert by_name == sorted(by_name)
    newest = api.get("/api/products")[1]["results"]
    assert newest[0]["product_code"] in {"Q-02", "Q-05", "Q-08", "Q-11", "Q-14", "Q-17", "Q-20", "Q-23"}


# trace: FR-011, IF-007, EC-014
@pytest.mark.django_db
def test_product_search_validation_lists_all_fields(clock, catalog_data):
    # 検証する受入条件・関連設計: AC-UC-003-009, AC-UC-003-010, AC-UC-003-011, AC-UC-003-012
    api = anonymous_api()
    for page in ("0", "-1", "1.5", "abc"):
        status, body = api.get(f"/api/products?page={page}")
        assert status == 400 and fields_of(body) == ["page"], page
    assert fields_of(api.get("/api/products?sort=popular")[1]) == ["sort"]
    assert fields_of(api.get("/api/products?category_id=999999")[1]) == ["category_id"]
    assert fields_of(api.get("/api/products?category_id=abc")[1]) == ["category_id"]
    assert api.get("/api/products?keyword=" + "a" * 50)[0] == 200
    assert fields_of(api.get("/api/products?keyword=" + "a" * 51)[1]) == ["keyword"]
    status, body = api.get("/api/products?category_id=x&keyword=" + "a" * 51 + "&sort=bad&page=0")
    assert status == 400 and error_of(body) == "VALIDATION_ERROR"
    assert set(fields_of(body)) == {"category_id", "keyword", "sort", "page"}


# trace: FR-012, IF-008, CMP-005, SEQ-004, EC-015
@pytest.mark.django_db
def test_product_detail_contents_not_found_and_same_for_all_roles(clock, catalog_data, buyer, admin):
    # 検証する受入条件・関連設計: AC-UC-003-015, AC-UC-003-016, AC-UC-003-017
    mug = catalog_data["mug"]
    anon = anonymous_api().get(f"/api/products/{mug.id}")
    assert anon[0] == 200
    body = anon[1]
    assert set(body) == {"product_id", "product_code", "product_name", "description", "categories", "skus"}
    assert [s["sku"] for s in body["skus"]] == ["MUG-BL", "MUG-WH"]
    assert body["skus"][0] == {"sku_id": catalog_data["mug_blue"].id, "sku": "MUG-BL", "spec_name": "ブルー",
                               "price": 1500, "price_incl_tax": 1650, "stock_quantity": 20, "in_stock": True}
    assert "supplier" not in str(body) and "仕入エー" not in str(body)
    assert api_for(buyer).get(f"/api/products/{mug.id}") == anon
    assert api_for(admin).get(f"/api/products/{mug.id}") == anon
    for target in (catalog_data["hidden"].id, catalog_data["no_sku"].id, 999999, "abc", "1x"):
        status, body = anonymous_api().get(f"/api/products/{target}")
        assert status == 404 and error_of(body) == "NOT_FOUND", target
    listing = anonymous_api().get("/api/products")
    assert api_for(buyer).get("/api/products") == listing == api_for(admin).get("/api/products")
