# trace: CMP-005, IF-006, IF-007, IF-008, IF-020, IF-029, DES-008, SEQ-004, EC-033, EC-034, SEQ-011
"""カタログサービス（IF-029）：商品分類一覧・商品検索・商品詳細と、管理者向けの在庫単位一覧・仕入先一覧。

いずれの照会も core.db.read_snapshot（REPEATABLE READ・READ ONLY）の中で、総件数・ページ・関連を
同じスナップショットから取得する。管理者向け照会はスナップショット内の最初の問合せで要求者を確認する。
"""

from __future__ import annotations

from dataclasses import dataclass

from django.db.models import Exists, Max, Min, OuterRef, Q
from django.db.models.functions import Collate

from accounts.services import ensure_actor
from core.access import Actor
from core.db import read_snapshot
from core.errors import ErrorCollector, NotFound
from core.pagination import PAGE_REASON, Page, bounds, parse_page, total_pages
from core.text import has_nul, norm_text, parse_identifier
from pricing.calculator import price_incl_tax

from .models import Category, Product, ProductCategory, Sku, Supplier

PRODUCT_PAGE_SIZE = 20
SKU_PAGE_SIZE = 50
LOW_STOCK_THRESHOLD = 5
KEYWORD_MAX = 50
SKU_QUERY_MAX = 32
PRODUCT_NAME_QUERY_MAX = 100
SORTS = ("newest", "price_asc", "price_desc", "name")

REASON_TYPE = "文字列で指定してください。"
REASON_CATEGORY = "登録されている商品分類を指定してください。"
REASON_KEYWORD = "キーワードは50文字以内で入力してください。"
REASON_SORT = "並び順は新着順・価格の安い順・価格の高い順・商品名順のいずれかを指定してください。"
REASON_SKU = "SKUは32文字以内で入力してください。"
REASON_PRODUCT_NAME = "商品名は100文字以内で入力してください。"
REASON_SUPPLIER = "登録されている仕入先を指定してください。"
REASON_LOW_STOCK = "低在庫のみは「指定する」または「指定しない」を指定してください。"


# trace: IF-006
@dataclass(frozen=True)
class CategoryView:
    category_id: int
    category_code: str
    category_name: str
    parent_category_id: int | None
    depth: int
    display_order: int


# trace: IF-007
@dataclass(frozen=True)
class CategoryRef:
    category_id: int
    category_name: str


# trace: IF-007
@dataclass(frozen=True)
class ProductSummary:
    product_id: int
    product_code: str
    product_name: str
    min_price: int
    min_price_incl_tax: int
    in_stock: bool
    categories: list[CategoryRef]


# trace: IF-008
@dataclass(frozen=True)
class SkuView:
    sku_id: int
    sku: str
    spec_name: str
    price: int
    price_incl_tax: int
    stock_quantity: int
    in_stock: bool


# trace: IF-008
@dataclass(frozen=True)
class ProductDetailView:
    product_id: int
    product_code: str
    product_name: str
    description: str
    categories: list[CategoryRef]
    skus: list[SkuView]


# trace: IF-020
@dataclass(frozen=True)
class AdminSkuView:
    sku_id: int
    sku: str
    product_id: int
    product_code: str
    product_name: str
    spec_name: str
    is_published: bool
    supplier_name: str
    price: int
    stock_quantity: int
    is_low_stock: bool


# trace: IF-020
@dataclass(frozen=True)
class SupplierView:
    supplier_id: int
    supplier_code: str
    supplier_name: str


# trace: IF-006
def _ordered_categories(rows: list[Category]) -> list[Category]:
    """深さ優先順（同一親内で display_order 昇順→名称のコードポイント昇順→id 昇順）。"""

    children: dict[int | None, list[Category]] = {}
    for row in rows:
        children.setdefault(row.parent_id, []).append(row)
    for group in children.values():
        group.sort(key=lambda item: (item.display_order, item.name, item.id))
    ordered: list[Category] = []
    seen: set[int] = set()

    def visit(parent_id: int | None) -> None:
        for item in children.get(parent_id, []):
            if item.id in seen:
                continue
            seen.add(item.id)
            ordered.append(item)
            visit(item.id)

    visit(None)
    return ordered


# trace: IF-006
def _category_view(row: Category) -> CategoryView:
    return CategoryView(row.id, row.code, row.name, row.parent_id, row.depth, row.display_order)


# trace: IF-006
def list_categories() -> list[CategoryView]:
    """商品分類一覧照会（FR-010）。全件を1回の問合せで取得し、木を組み立てて整列する。"""

    with read_snapshot():
        rows = list(Category.objects.all())
    return [_category_view(row) for row in _ordered_categories(rows)]


# trace: IF-007
def _descendants(rows: list[Category], root_id: int) -> set[int]:
    children: dict[int | None, list[int]] = {}
    for row in rows:
        children.setdefault(row.parent_id, []).append(row.id)
    result = {root_id}
    stack = [root_id]
    while stack:
        current = stack.pop()
        for child in children.get(current, []):
            if child not in result:
                result.add(child)
                stack.append(child)
    return result


# trace: IF-007
def _category_refs(links, order_index: dict[int, int]) -> list[CategoryRef]:
    categories = sorted((link.category for link in links), key=lambda item: (order_index.get(item.id, 0), item.id))
    return [CategoryRef(item.id, item.name) for item in categories]


# trace: IF-007, SEQ-004, DES-008, EC-033, EC-034
def search_products(query: dict) -> Page[ProductSummary]:
    """商品一覧検索（FR-011）。公開かつ在庫単位1件以上の商品を、分類配下・キーワードで絞り込む。

    NUL（U+0000）：category_id・sort・page は既存の判定で不備（EC-034）。keyword は入力エラーにせず、
    入力判定の後に商品を照会せず0件のページを返す（EC-033）。
    """

    errors = ErrorCollector()
    raw_category = query.get("category_id")
    keyword = norm_text(query.get("keyword"))
    sort = norm_text(query.get("sort"))
    page, page_reason = parse_page(query.get("page"))
    if keyword is None:
        errors.add("keyword", REASON_TYPE)
    elif len(keyword) > KEYWORD_MAX:
        errors.add("keyword", REASON_KEYWORD)
    if sort is None:
        errors.add("sort", REASON_SORT)
    elif sort == "":
        sort = "newest"
    elif sort not in SORTS:
        errors.add("sort", REASON_SORT)
    if page_reason:
        errors.add("page", page_reason)

    with read_snapshot():
        categories = list(Category.objects.all())
        category_id = None
        if raw_category not in (None, "") and not errors.has("category_id"):
            category_id = parse_identifier(raw_category)
            if category_id is None or category_id not in {row.id for row in categories}:
                errors.add("category_id", REASON_CATEGORY)
        errors.raise_if_any()
        if has_nul(keyword):
            # DB の文字列型は NUL を保持できず照合結果は必ず該当なしのため、照会せず0件とする（EC-033）。
            return Page([], page, PRODUCT_PAGE_SIZE, 0, 0)

        products = (
            Product.objects.filter(is_published=True)
            .annotate(min_price=Min("skus__price"), max_stock=Max("skus__stock_quantity"))
            .filter(min_price__isnull=False)
        )
        if category_id is not None:
            ids = _descendants(categories, category_id)
            products = products.filter(
                Exists(ProductCategory.objects.filter(product_id=OuterRef("pk"), category_id__in=ids))
            )
        if keyword:
            products = products.filter(Q(name__icontains=keyword) | Q(description__icontains=keyword))
        ordering = {
            "newest": ("-registered_at", "-id"),
            "price_asc": ("min_price", "id"),
            "price_desc": ("-min_price", "id"),
            "name": (Collate("name", "C"), "id"),
        }[sort]
        total = products.count()
        start, end = bounds(page, PRODUCT_PAGE_SIZE, total)
        rows = list(
            products.order_by(*ordering).prefetch_related("product_categories__category")[start:end]
        )
    order_index = {row.id: index for index, row in enumerate(_ordered_categories(categories))}
    results = [
        ProductSummary(
            row.id,
            row.code,
            row.name,
            row.min_price,
            price_incl_tax(row.min_price),
            bool(row.max_stock and row.max_stock > 0),
            _category_refs(row.product_categories.all(), order_index),
        )
        for row in rows
    ]
    return Page(results, page, PRODUCT_PAGE_SIZE, total, total_pages(total, PRODUCT_PAGE_SIZE))


# trace: IF-008
def get_product(product_id) -> ProductDetailView:
    """商品詳細照会（FR-012）。存在しない・非公開・在庫単位なし・解釈不能を区別せず対象なし。"""

    identifier = parse_identifier(product_id)
    if identifier is None:
        raise NotFound("product")
    with read_snapshot():
        product = Product.objects.filter(pk=identifier, is_published=True).first()
        if product is None:
            raise NotFound("product")
        skus = list(Sku.objects.filter(product_id=product.id).order_by(Collate("sku", "C")))
        if not skus:
            raise NotFound("product")
        links = list(ProductCategory.objects.filter(product_id=product.id).select_related("category"))
        categories = list(Category.objects.all())
    order_index = {row.id: index for index, row in enumerate(_ordered_categories(categories))}
    return ProductDetailView(
        product.id,
        product.code,
        product.name,
        product.description,
        _category_refs(links, order_index),
        [
            SkuView(
                sku.id,
                sku.sku,
                sku.spec_name,
                sku.price,
                price_incl_tax(sku.price),
                sku.stock_quantity,
                sku.stock_quantity > 0,
            )
            for sku in skus
        ],
    )


# trace: IF-020
def _low_stock_flag(value) -> tuple[bool | None, bool]:
    """低在庫のみの指定を解釈する。(値, 妥当か)。空・省略は指定なし。"""

    if value is None:
        return False, True
    if isinstance(value, bool):
        return value, True
    if not isinstance(value, str):
        return None, False
    text = norm_text(value)
    if text == "":
        return False, True
    if text == "true":
        return True, True
    if text == "false":
        return False, True
    return None, False


# trace: IF-020, SEQ-011, DES-008, EC-033, EC-034
def list_skus_admin(actor: Actor, query: dict) -> Page[AdminSkuView]:
    """在庫単位一覧照会（FR-040）。全在庫単位（非公開商品・在庫0を含む）を SKU のコードポイント昇順で返す。

    NUL（U+0000）：supplier_id・low_stock_only・page は既存の判定で不備（EC-034）。sku・product_name は
    要求者の確認と入力判定の後に在庫単位を照会せず0件のページを返す（EC-033）。
    """

    sku_query = norm_text(query.get("sku"))
    name_query = norm_text(query.get("product_name"))
    raw_supplier = query.get("supplier_id")
    low_stock_only, low_ok = _low_stock_flag(query.get("low_stock_only"))
    page, page_reason = parse_page(query.get("page"))

    with read_snapshot():
        ensure_actor(actor)
        errors = ErrorCollector()
        if sku_query is None:
            errors.add("sku", REASON_TYPE)
        elif len(sku_query) > SKU_QUERY_MAX:
            errors.add("sku", REASON_SKU)
        if name_query is None:
            errors.add("product_name", REASON_TYPE)
        elif len(name_query) > PRODUCT_NAME_QUERY_MAX:
            errors.add("product_name", REASON_PRODUCT_NAME)
        supplier_id = None
        if raw_supplier not in (None, "") and not errors.has("supplier_id"):
            supplier_id = parse_identifier(raw_supplier)
            if supplier_id is None or not Supplier.objects.filter(pk=supplier_id).exists():
                errors.add("supplier_id", REASON_SUPPLIER)
        if not low_ok:
            errors.add("low_stock_only", REASON_LOW_STOCK)
        if page_reason:
            errors.add("page", PAGE_REASON)
        errors.raise_if_any()
        if has_nul(sku_query) or has_nul(name_query):
            # NUL を含む検索条件は照合結果が必ず該当なしのため、照会せず0件とする（EC-033）。
            return Page([], page, SKU_PAGE_SIZE, 0, 0)

        skus = Sku.objects.select_related("product", "supplier")
        if sku_query:
            skus = skus.filter(sku__istartswith=sku_query)
        if name_query:
            skus = skus.filter(product__name__icontains=name_query)
        if supplier_id is not None:
            skus = skus.filter(supplier_id=supplier_id)
        if low_stock_only:
            skus = skus.filter(stock_quantity__lte=LOW_STOCK_THRESHOLD)
        total = skus.count()
        start, end = bounds(page, SKU_PAGE_SIZE, total)
        rows = list(skus.order_by(Collate("sku", "C"))[start:end])
    results = [
        AdminSkuView(
            row.id,
            row.sku,
            row.product_id,
            row.product.code,
            row.product.name,
            row.spec_name,
            row.product.is_published,
            row.supplier.name,
            row.price,
            row.stock_quantity,
            row.stock_quantity <= LOW_STOCK_THRESHOLD,
        )
        for row in rows
    ]
    return Page(results, page, SKU_PAGE_SIZE, total, total_pages(total, SKU_PAGE_SIZE))


# trace: IF-020
def list_suppliers(actor: Actor) -> list[SupplierView]:
    """仕入先一覧（SCR-101 の選択肢。仕入先コードのコードポイント昇順）。"""

    with read_snapshot():
        ensure_actor(actor)
        rows = list(Supplier.objects.order_by(Collate("code", "C")))
    return [SupplierView(row.id, row.code, row.name) for row in rows]
