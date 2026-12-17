# trace: CMP-011, IF-027, DES-008, SEQ-013, EC-034, EC-035, EC-036
"""初期データ一括投入（FR-060、IF-027）の解釈・全件検証・削除・登録。

1トランザクションで pg_advisory_xact_lock により同時実行を直列化し、検証→（--reset 時）削除→記載順の登録→
監査ログ success の順に行う。違反が1件でもあれば何も削除・登録しない。--reset の削除は core.reset の
レジストリに各所有アプリが登録したモデルを、accounts_user を先頭とする LOCK TABLE（EXCLUSIVE）の後に
子→親の固定順で ORM（QuerySet.delete()）により削除する（TRUNCATE は使わない）。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from django.apps import apps
from django.contrib.auth.hashers import make_password
from django.db import IntegrityError, connection, transaction
from django.db.models.deletion import ProtectedError, RestrictedError

from accounts import audit, validators
from accounts.models import AuditLog, User
from catalog.models import Category, Coupon, Product, ProductCategory, Sku, Supplier
from core import clock, reset
from core.text import has_nul, is_integer, strip

ADVISORY_LOCK_KEY = 6060
TOP_KEYS = ("users", "suppliers", "categories", "products", "skus", "coupons")
DATA_NAMES = {
    "users": "利用者",
    "suppliers": "仕入先",
    "categories": "商品分類",
    "products": "商品",
    "skus": "在庫単位",
    "coupons": "クーポン",
}
FIELDS = {
    "users": ("email", "password", "name", "role"),
    "suppliers": ("code", "name"),
    "categories": ("code", "name", "parent_code", "display_order"),
    "products": ("code", "name", "description", "is_published", "category_codes", "registered_at"),
    "skus": ("sku", "product_code", "supplier_code", "spec_name", "price", "stock_quantity"),
    "coupons": ("code", "name", "discount_type", "discount_value", "minimum_amount", "valid_from", "valid_to"),
}
COUNT_LABELS = (
    ("users", "利用者"),
    ("suppliers", "仕入先"),
    ("categories", "商品分類"),
    ("products", "商品"),
    ("product_categories", "商品分類所属"),
    ("skus", "在庫単位"),
    ("coupons", "クーポン"),
)
RESET_APP_LABELS = ("accounts", "catalog", "cart", "orders", "web")

UPPER_CODE = re.compile(r"^[A-Z0-9\-]+$")
LOWER_CODE = re.compile(r"^[a-z0-9\-]+$")
DATETIME_PATTERN = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\+09:00)?$")

R_REQUIRED = "必須項目です。"
R_UNKNOWN = "定義されていない項目です。"
R_OBJECT = "オブジェクトで記載してください。"
R_TEXT = "文字列で記載してください。"
R_INTEGER = "整数で記載してください。"
R_BOOLEAN = "公開状態は true または false で記載してください。"
R_DATETIME = "日時は YYYY-MM-DDTHH:MM:SS（任意で +09:00）の実在する日時で記載してください。"
# 文字種の違反の理由（パターン不一致・自由文字列の NUL（U+0000）。DES-008 EC-035）。
R_CHARS = "使用できない文字が含まれています。"
R_DUPLICATE_FILE = "定義ファイル内で業務キーが重複しています。"
R_DUPLICATE_DB = "登録済みのデータと業務キーが重複しています。"
R_DUPLICATE_NAME_FILE = "同じ親分類の中で分類名が重複しています。"
R_DUPLICATE_NAME_DB = "同じ親分類を持つ登録済みの分類と分類名が重複しています。"
R_DUPLICATE_CATEGORY = "同じ商品で同じ分類コードが重複して指定されています。"
R_REFERENCE = "参照先の業務キーが存在しません。"
R_DEPTH = "分類の階層が3階層を超えています。"
R_CYCLE = "親分類をたどって最上位の分類に到達しません（循環しています）。"
R_PERIOD = "有効開始日時は有効終了日時以前にしてください。"


# trace: IF-027
class SeedError(Exception):
    """投入の失敗（違反・解釈不能等）。exit_code と運用者向けの理由を持つ。"""

    def __init__(self, reason: str, violations: list[Violation] | None = None, exit_code: int = 1):
        super().__init__(reason)
        self.reason = reason
        self.violations = violations or []
        self.exit_code = exit_code


# trace: IF-027
@dataclass(frozen=True)
class Violation:
    data: str
    row: int
    field: str
    reason: str

    def line(self) -> str:
        return f"{DATA_NAMES.get(self.data, self.data)} {self.row} {self.field} {self.reason}"

    def as_log(self) -> dict:
        return {"data": self.data, "row": self.row, "field": self.field, "reason": self.reason}


# trace: IF-027
@dataclass
class Rows:
    """正規化済みの行（各データの記載順）。"""

    users: list[dict] = field(default_factory=list)
    suppliers: list[dict] = field(default_factory=list)
    categories: list[dict] = field(default_factory=list)
    products: list[dict] = field(default_factory=list)
    skus: list[dict] = field(default_factory=list)
    coupons: list[dict] = field(default_factory=list)


# trace: IF-027
def zero_counts() -> dict[str, int]:
    return {key: 0 for key, _label in COUNT_LABELS}


# trace: IF-027
def parse_file(path: Path) -> dict:
    """UTF-8（BOM付き可）の JSON を読み、トップレベルの形式を確認する。"""

    try:
        raw = path.read_bytes()
    except OSError:
        raise SeedError(f"定義ファイルが見つからないか、読み込めません（指定された定義ファイル：{path}）。") from None
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise SeedError("定義ファイルを解釈できません（文字コードの誤り：UTF-8 で作成してください）。") from None
    try:
        document = json.loads(text, parse_constant=_reject_constant)
    except (json.JSONDecodeError, ValueError):
        raise SeedError("定義ファイルを解釈できません（記載形式の誤り：JSON として解釈できません）。") from None
    if not isinstance(document, dict):
        raise SeedError("定義ファイルを解釈できません（記載形式の誤り：トップレベルはオブジェクトにしてください）。")
    unknown = [key for key in document if key not in TOP_KEYS]
    if unknown:
        raise SeedError(
            "定義ファイルを解釈できません（記載形式の誤り：定義されていないトップレベルのキーがあります）。"
        )
    for value in document.values():
        if not isinstance(value, list):
            raise SeedError("定義ファイルを解釈できません（記載形式の誤り：各データは配列で記載してください）。")
    return document


# trace: IF-027
def _reject_constant(value: str):
    raise ValueError(value)


# trace: IF-027, SEQ-013, DES-008, EC-034, EC-035
class _Checker:
    """1行分の値域判定（必須・型・文字数・文字種・範囲）。"""

    def __init__(self, data: str, row: int, element, violations: list[Violation]):
        self.data, self.row, self.element, self.violations = data, row, element, violations
        self.ok = True

    def fail(self, field_name: str, reason: str) -> None:
        self.ok = False
        self.violations.append(Violation(self.data, self.row, field_name, reason))

    def text(self, name: str, *, required: bool = True, max_length: int | None = None, min_length: int = 1,
             pattern: re.Pattern | None = None, default: str | None = None, keep_spaces: bool = False,
             choice: bool = False):
        """文字列項目の判定。必須→型→文字数の後に、pattern 指定の項目はパターン（NUL（U+0000）も不一致。EC-034）、
        pattern のない自由文字列は NUL を文字種の違反（EC-035）として判定する。choice=True の項目（利用者区分・
        割引方式）は NUL を判定せず、呼出し側の選択肢の判定で違反とする（EC-034）。違反の値は返さない。"""

        value = self.element.get(name)
        if value is None:
            if required:
                self.fail(name, R_REQUIRED)
            return default
        if not isinstance(value, str):
            self.fail(name, R_TEXT)
            return None
        text = value if keep_spaces else strip(value)
        if text == "" and required:
            self.fail(name, R_REQUIRED)
            return None
        if text == "" and not required:
            return default
        if len(text) < min_length or (max_length is not None and len(text) > max_length):
            self.fail(name, f"{min_length}文字以上{max_length}文字以下で記載してください。")
            return None
        if pattern is not None and not pattern.fullmatch(text):
            self.fail(name, R_CHARS)
            return None
        if pattern is None and not choice and has_nul(text):
            self.fail(name, R_CHARS)
            return None
        return text

    def integer(self, name: str, low: int, high: int, *, required: bool = True, default: int | None = None):
        value = self.element.get(name)
        if value is None:
            if required:
                self.fail(name, R_REQUIRED)
            return default
        if not is_integer(value):
            self.fail(name, R_INTEGER)
            return None
        if not low <= value <= high:
            self.fail(name, f"{low}以上{high}以下で記載してください。")
            return None
        return value

    def moment(self, name: str, *, required: bool = True, default: datetime | None = None):
        value = self.element.get(name)
        if value is None:
            if required:
                self.fail(name, R_REQUIRED)
            return default
        text = strip(value) if isinstance(value, str) else None
        if not text or not DATETIME_PATTERN.fullmatch(text):
            self.fail(name, R_DATETIME)
            return None
        try:
            parsed = datetime.fromisoformat(text[:19])
        except ValueError:
            self.fail(name, R_DATETIME)
            return None
        return parsed.replace(tzinfo=clock.JST)


# trace: IF-027
def normalize(document: dict, now: datetime, violations: list[Violation]) -> Rows:
    """正規化と全行・全項目の値域判定。違反は violations に全件追記する。"""

    rows = Rows()
    for data in TOP_KEYS:
        for index, element in enumerate(document.get(data) or [], start=1):
            if not isinstance(element, dict):
                violations.append(Violation(data, index, "-", R_OBJECT))
                continue
            check = _Checker(data, index, element, violations)
            for key in element:
                if key not in FIELDS[data]:
                    check.fail(str(key), R_UNKNOWN)
            record = _NORMALIZERS[data](check, now)
            record["_row"] = index
            record["_ok"] = check.ok
            getattr(rows, data).append(record)
    return rows


# trace: IF-027, DES-008, EC-034, EC-036
def _user(check: _Checker, now: datetime) -> dict:
    raw_email = check.element.get("email")
    email = validators.normalize_email(raw_email) if raw_email is not None else None
    if raw_email is None:
        check.fail("email", R_REQUIRED)
    else:
        reason = validators.email_reason(email)
        if reason:
            check.fail("email", reason)
    # パスワードは要件の条件だけで判定し、NUL（U+0000）は判定しない（EC-036）。
    password = check.element.get("password")
    reason = validators.password_reason(password, email if isinstance(email, str) else None)
    if reason:
        check.fail("password", reason)
    if has_nul(email):
        # NUL を含むメールアドレスは形式違反（EC-034）で、以降の一意性の判定に使わない。
        email = None
    name = check.text("name", max_length=validators.NAME_MAX)
    role = check.text("role", max_length=10, choice=True)
    if role is not None and role not in (User.ROLE_BUYER, User.ROLE_ADMIN):
        check.fail("role", "利用者区分は buyer または admin で記載してください。")
        role = None
    return {"email": email, "password": password, "name": name, "role": role, "registered_at": now}


# trace: IF-027, DES-008, EC-034, EC-035
def _supplier(check: _Checker, now: datetime) -> dict:
    return {
        "code": check.text("code", max_length=20, pattern=UPPER_CODE),
        "name": check.text("name", max_length=100),
    }


# trace: IF-027, DES-008, EC-034, EC-035
def _category(check: _Checker, now: datetime) -> dict:
    return {
        "code": check.text("code", max_length=30, pattern=LOWER_CODE),
        "name": check.text("name", max_length=50),
        "parent_code": check.text("parent_code", required=False, max_length=30, pattern=LOWER_CODE),
        "display_order": check.integer("display_order", 0, 999, required=False, default=0),
    }


# trace: IF-027, DES-008, EC-034, EC-035
def _product(check: _Checker, now: datetime) -> dict:
    description = check.element.get("description")
    if description is None:
        description = ""
    elif not isinstance(description, str):
        check.fail("description", R_TEXT)
        description = None
    else:
        description = strip(description)
        if len(description) > 2000:
            check.fail("description", "0文字以上2000文字以下で記載してください。")
        elif has_nul(description):
            # 文字数の判定の後に NUL（U+0000）を文字種の違反とし、値は使わない（EC-035）。
            check.fail("description", R_CHARS)
            description = None
    published = check.element.get("is_published", True)
    if published is None:
        published = True
    if not isinstance(published, bool):
        check.fail("is_published", R_BOOLEAN)
    codes = check.element.get("category_codes")
    category_codes: list[str] = []
    if codes is not None:
        if not isinstance(codes, list) or not all(isinstance(item, str) for item in codes):
            check.fail("category_codes", "分類コードの配列で記載してください。")
        else:
            category_codes = [strip(item) for item in codes]
            if any(not LOWER_CODE.fullmatch(code) or len(code) > 30 for code in category_codes):
                check.fail("category_codes", R_CHARS)
                if has_nul(category_codes):
                    # NUL を含む分類コードは形式違反（EC-034）で、以降の参照の判定に使わない。
                    category_codes = []
    return {
        "code": check.text("code", max_length=20, pattern=UPPER_CODE),
        "name": check.text("name", max_length=100),
        "description": description,
        "is_published": published,
        "category_codes": category_codes,
        "registered_at": check.moment("registered_at", required=False, default=now),
    }


# trace: IF-027, DES-008, EC-034, EC-035
def _sku(check: _Checker, now: datetime) -> dict:
    return {
        "sku": check.text("sku", max_length=32, pattern=UPPER_CODE),
        "product_code": check.text("product_code", max_length=20),
        "supplier_code": check.text("supplier_code", max_length=20),
        "spec_name": check.text("spec_name", max_length=50),
        "price": check.integer("price", 0, 9999999),
        "stock_quantity": check.integer("stock_quantity", 0, 99999),
        "updated_at": now,
    }


# trace: IF-027, DES-008, EC-034, EC-035
def _coupon(check: _Checker, now: datetime) -> dict:
    discount_type = check.text("discount_type", max_length=10, choice=True)
    if discount_type is not None and discount_type not in (Coupon.DISCOUNT_FIXED, Coupon.DISCOUNT_PERCENT):
        check.fail("discount_type", "割引方式は fixed または percent で記載してください。")
        discount_type = None
    high = 100 if discount_type == Coupon.DISCOUNT_PERCENT else 9999999
    record = {
        "code": check.text("code", max_length=20, pattern=UPPER_CODE),
        "name": check.text("name", max_length=50),
        "discount_type": discount_type,
        "discount_value": check.integer("discount_value", 1, high),
        "minimum_amount": check.integer("minimum_amount", 0, 9999999, required=False, default=0),
        "valid_from": check.moment("valid_from"),
        "valid_to": check.moment("valid_to"),
    }
    if record["valid_from"] and record["valid_to"] and record["valid_from"] > record["valid_to"]:
        check.fail("valid_from", R_PERIOD)
    return record


_NORMALIZERS = {
    "users": _user,
    "suppliers": _supplier,
    "categories": _category,
    "products": _product,
    "skus": _sku,
    "coupons": _coupon,
}


# trace: IF-027
def _unique(data: str, rows: list[dict], key: str, field_name: str, existing: set, violations: list[Violation]):
    seen: set = set()
    for row in rows:
        value = row.get(key)
        if value is None:
            continue
        if value in seen:
            violations.append(Violation(data, row["_row"], field_name, R_DUPLICATE_FILE))
        elif value in existing:
            violations.append(Violation(data, row["_row"], field_name, R_DUPLICATE_DB))
        seen.add(value)


# trace: IF-027
def check_integrity(rows: Rows, use_existing: bool, violations: list[Violation]) -> dict[str, dict]:
    """一意性・参照整合性・分類の階層と循環の判定（違反は全件）。登録で使う参照表を返す。"""

    def existing(model, column):
        return set(model.objects.values_list(column, flat=True)) if use_existing else set()

    _unique("users", rows.users, "email", "email", existing(User, "email"), violations)
    _unique("suppliers", rows.suppliers, "code", "code", existing(Supplier, "code"), violations)
    _unique("categories", rows.categories, "code", "code", existing(Category, "code"), violations)
    _unique("products", rows.products, "code", "code", existing(Product, "code"), violations)
    _unique("skus", rows.skus, "sku", "sku", existing(Sku, "sku"), violations)
    _unique("coupons", rows.coupons, "code", "code", existing(Coupon, "code"), violations)

    db_categories = {}
    if use_existing:
        db_categories = {row.code: row for row in Category.objects.all()}
    file_categories = {}
    for row in rows.categories:
        if row.get("code") and row["code"] not in file_categories:
            file_categories[row["code"]] = row
    known_codes = set(file_categories) | set(db_categories)

    # 親分類の参照・同じ親の中の分類名の一意性
    names_seen: set = set()
    db_names = set()
    if use_existing:
        db_names = {(row.parent.code if row.parent_id else None, row.name)
                    for row in Category.objects.select_related("parent")}
    for row in rows.categories:
        parent = row.get("parent_code")
        if parent is not None and parent not in known_codes:
            violations.append(Violation("categories", row["_row"], "parent_code", R_REFERENCE))
        if row.get("name") is None:
            continue
        key = (parent, row["name"])
        if key in names_seen:
            violations.append(Violation("categories", row["_row"], "name", R_DUPLICATE_NAME_FILE))
        elif key in db_names:
            violations.append(Violation("categories", row["_row"], "name", R_DUPLICATE_NAME_DB))
        names_seen.add(key)

    # 階層（3以下）と循環
    for row in rows.categories:
        code = row.get("code")
        if not code or file_categories.get(code) is not row:
            continue
        depth, problem = _depth_of(code, file_categories, db_categories)
        if problem == "cycle":
            violations.append(Violation("categories", row["_row"], "parent_code", R_CYCLE))
        elif problem is None and depth > 3:
            violations.append(Violation("categories", row["_row"], "parent_code", R_DEPTH))
        row["_depth"] = depth

    # 商品の所属分類
    for row in rows.products:
        seen_codes: set = set()
        for code in row.get("category_codes") or []:
            if code in seen_codes:
                violations.append(Violation("products", row["_row"], "category_codes", R_DUPLICATE_CATEGORY))
            elif code not in known_codes:
                violations.append(Violation("products", row["_row"], "category_codes", R_REFERENCE))
            seen_codes.add(code)

    # 在庫単位の商品・仕入先
    product_codes = {row["code"] for row in rows.products if row.get("code")}
    supplier_codes = {row["code"] for row in rows.suppliers if row.get("code")}
    if use_existing:
        product_codes |= set(Product.objects.values_list("code", flat=True))
        supplier_codes |= set(Supplier.objects.values_list("code", flat=True))
    for row in rows.skus:
        if row.get("product_code") is not None and row["product_code"] not in product_codes:
            violations.append(Violation("skus", row["_row"], "product_code", R_REFERENCE))
        if row.get("supplier_code") is not None and row["supplier_code"] not in supplier_codes:
            violations.append(Violation("skus", row["_row"], "supplier_code", R_REFERENCE))
    return {"db_categories": db_categories}


# trace: IF-027
def _depth_of(code: str, file_categories: dict, db_categories: dict) -> tuple[int, str | None]:
    """分類の階層を求める。循環は "cycle"、参照先なしは "missing"。"""

    visited: set[str] = set()
    depth = 0
    current: str | None = code
    while current is not None:
        if current in visited:
            return depth, "cycle"
        visited.add(current)
        if current in file_categories:
            depth += 1
            current = file_categories[current].get("parent_code")
        elif current in db_categories:
            return depth + db_categories[current].depth, None
        else:
            return depth, "missing"
    return depth, None


# trace: IF-027
def expected_reset_labels() -> set[str]:
    """--reset の削除対象であるべき集合：業務アプリと web の全モデルから監査ログを除いたもの＋画面セッション。"""

    labels = set()
    for app_label in RESET_APP_LABELS:
        for model in apps.get_app_config(app_label).get_models():
            labels.add(model._meta.label_lower)
    labels.discard(AuditLog._meta.label_lower)
    labels.add("sessions.session")
    return labels


# trace: IF-027
def reset_all() -> None:
    """core.reset のレジストリから削除対象を得て、LOCK TABLE（EXCLUSIVE）の後に子→親の順で削除する。"""

    if reset.registered_labels() != expected_reset_labels():
        raise RuntimeError("reset registry does not match the expected deletion targets")
    quote = connection.ops.quote_name
    tables = ", ".join(quote(model._meta.db_table) for model in reset.lock_order())
    with connection.cursor() as cursor:
        cursor.execute(f"LOCK TABLE {tables} IN EXCLUSIVE MODE")
    for model in reset.deletion_order():
        _delete_all(model)


# trace: IF-027
def _delete_all(model) -> None:
    """モデルの全行を ORM で削除する。自己参照（親分類等）を持つモデルは参照されていない行（子）から順に削除する。"""

    self_refs = [
        fk for fk in model._meta.get_fields()
        if getattr(fk, "many_to_one", False) and fk.related_model is model and not fk.auto_created
    ]
    if not self_refs:
        model.objects.all().delete()
        return
    while model.objects.exists():
        leaves = model.objects.all()
        for fk in self_refs:
            referenced = model.objects.filter(**{f"{fk.name}__isnull": False}).values(fk.attname)
            leaves = leaves.exclude(pk__in=referenced)
        deleted, _detail = leaves.delete()
        if deleted == 0:
            raise RuntimeError(f"cannot delete self-referencing rows of {model._meta.db_table}")


# trace: IF-027
def _allocate_category_ids(count: int) -> list[int]:
    if count == 0:
        return []
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT nextval(pg_get_serial_sequence('catalog_category', 'id')) FROM generate_series(1, %s)",
            [count],
        )
        return [value for (value,) in cursor.fetchall()]


# trace: IF-027
def insert_all(rows: Rows, refs: dict) -> dict[str, int]:
    """仕入先→商品分類→商品→商品分類所属→在庫単位→クーポン→利用者の順に、各データを記載順に登録する。"""

    counts = zero_counts()
    suppliers = Supplier.objects.bulk_create([Supplier(code=r["code"], name=r["name"]) for r in rows.suppliers])
    supplier_ids = {item.code: item.id for item in suppliers}
    counts["suppliers"] = len(suppliers)

    ids = _allocate_category_ids(len(rows.categories))
    category_ids = {row["code"]: ids[index] for index, row in enumerate(rows.categories)}
    db_categories = refs["db_categories"]
    for code, item in db_categories.items():
        category_ids.setdefault(code, item.id)
    categories = [
        Category(
            id=ids[index],
            code=row["code"],
            name=row["name"],
            parent_id=category_ids[row["parent_code"]] if row["parent_code"] else None,
            depth=row["_depth"],
            display_order=row["display_order"],
        )
        for index, row in enumerate(rows.categories)
    ]
    Category.objects.bulk_create(categories)
    counts["categories"] = len(categories)

    products = Product.objects.bulk_create(
        [
            Product(
                code=row["code"],
                name=row["name"],
                description=row["description"],
                is_published=row["is_published"],
                registered_at=row["registered_at"],
            )
            for row in rows.products
        ]
    )
    product_ids = {item.code: item.id for item in products}
    counts["products"] = len(products)

    links = [
        ProductCategory(product_id=product_ids[row["code"]], category_id=category_ids[code])
        for row in rows.products
        for code in row["category_codes"]
    ]
    ProductCategory.objects.bulk_create(links)
    counts["product_categories"] = len(links)

    if rows.skus:
        missing_products = {r["product_code"] for r in rows.skus} - set(product_ids)
        product_ids.update(dict(Product.objects.filter(code__in=missing_products).values_list("code", "id")))
        missing_suppliers = {r["supplier_code"] for r in rows.skus} - set(supplier_ids)
        supplier_ids.update(dict(Supplier.objects.filter(code__in=missing_suppliers).values_list("code", "id")))
    skus = Sku.objects.bulk_create(
        [
            Sku(
                product_id=product_ids[row["product_code"]],
                supplier_id=supplier_ids[row["supplier_code"]],
                sku=row["sku"],
                spec_name=row["spec_name"],
                price=row["price"],
                stock_quantity=row["stock_quantity"],
                updated_at=row["updated_at"],
            )
            for row in rows.skus
        ]
    )
    counts["skus"] = len(skus)

    coupons = Coupon.objects.bulk_create(
        [
            Coupon(
                code=row["code"],
                name=row["name"],
                discount_type=row["discount_type"],
                discount_value=row["discount_value"],
                minimum_amount=row["minimum_amount"],
                valid_from=row["valid_from"],
                valid_to=row["valid_to"],
            )
            for row in rows.coupons
        ]
    )
    counts["coupons"] = len(coupons)

    users = User.objects.bulk_create(
        [
            User(
                email=row["email"],
                password=make_password(row["password"]),
                name=row["name"],
                role=row["role"],
                registered_at=row["registered_at"],
            )
            for row in rows.users
        ]
    )
    counts["users"] = len(users)
    return counts


# trace: IF-027
def load(path: Path, *, do_reset: bool) -> dict[str, int]:
    """定義ファイルを投入する。成功時はデータ別件数を返し、失敗時は SeedError を送出する（何も投入しない）。"""

    document = parse_file(path)
    now = clock.now()
    violations: list[Violation] = []
    rows = normalize(document, now, violations)
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_xact_lock(%s)", [ADVISORY_LOCK_KEY])
            refs = check_integrity(rows, not do_reset, violations)
            if violations:
                raise SeedError("定義ファイルに違反があるため投入できません。", violations)
            if do_reset:
                reset_all()
            counts = insert_all(rows, refs)
            audit.record(audit.INITIAL_DATA_LOAD, audit.SUCCESS, None, counts, occurred_at=now)
    except (ProtectedError, RestrictedError):
        raise
    except IntegrityError:
        raise SeedError("登録中に登録済みのデータと業務キーの重複を検出したため投入できません。") from None
    return counts
