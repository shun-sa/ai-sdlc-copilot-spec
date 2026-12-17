# trace: CMP-013
"""業務例外階層とエラーコード・HTTPステータスの対応（DES-008 APIエラーコード一覧）。

サービス（IF-029）が送出し、API は共通エラー形式（IF-001）、画面は表示先（項目近傍・画面上部・SCR-901）へ振り分ける。
メッセージは利用者向けの日本語で、内部情報を含めない。
"""

from __future__ import annotations

from dataclasses import dataclass, field

MSG_VALIDATION = "入力内容に誤りがあります。"
MSG_AUTH_REQUIRED = "ログインが必要です。ログインしていないか、ログイン状態の有効期限が切れています。"
MSG_INVALID_CREDENTIALS = "メールアドレスまたはパスワードが正しくありません。"
MSG_PERMISSION_DENIED = "この操作を行う権限がありません。"
MSG_NOT_FOUND = "指定された対象が見つかりません。"
MSG_METHOD_NOT_ALLOWED = "このメソッドは利用できません。"
MSG_INTERNAL = "システムエラーが発生しました。時間をおいて再実行し、解消しない場合はお問い合わせください。"
MSG_PAYMENT_SERVICE = (
    "決済サービスとの連携に失敗したため支払が完了していません。注文は注文受付のままです。"
    "時間をおいて支払を再実行してください。"
)

NOT_FOUND_MESSAGES = {
    "product": "指定した商品が見つかりません。",
    "sku": "指定した商品の規格が見つかりません。",
    "cart_item": "指定したカート明細が見つかりません。",
    "order": "指定した注文が見つかりません。",
}

BUSINESS_MESSAGES = {
    "EMAIL_ALREADY_REGISTERED": "入力したメールアドレスは既に登録されています。",
    "QUANTITY_LIMIT_EXCEEDED": "同一の規格の数量は10個までです。",
    "OUT_OF_STOCK": "在庫が不足しています。",
    "PRODUCT_NOT_AVAILABLE": "現在販売していない商品が含まれているため注文を確定できません。",
    "CART_EMPTY": "カートに商品がないため操作できません。",
    "COUPON_ALREADY_APPLIED": (
        "クーポンは1枚まで適用できます。別のクーポンを適用するには適用中のクーポンを解除してください。"
    ),
    "COUPON_NOT_FOUND": "入力したクーポンコードのクーポンが見つかりません。",
    "COUPON_NOT_STARTED": "クーポンの有効期間前です。",
    "COUPON_EXPIRED": "クーポンの有効期間が終了しています。",
    "COUPON_MINIMUM_NOT_MET": "カートの小計がクーポンの最低購入金額に達していません。",
    "INVALID_ORDER_STATUS": "現在の注文状態ではこの操作を行えません。",
    "PAYMENT_DECLINED": "決済が否認されたため支払が完了していません。注文は注文受付のままで、再度支払えます。",
}


@dataclass(frozen=True)
class FieldError:
    field: str
    reason: str


class AppError(Exception):
    """業務例外の基底。"""

    code = "INTERNAL_ERROR"
    http_status = 500
    default_message = MSG_INTERNAL

    def __init__(self, message: str | None = None):
        self.message = message or self.default_message
        super().__init__(self.code)

    @property
    def details(self) -> list[FieldError]:
        return []

    @property
    def context(self) -> dict:
        return {}


class ValidationError(AppError):
    code = "VALIDATION_ERROR"
    http_status = 400
    default_message = MSG_VALIDATION

    def __init__(self, details: list[FieldError], message: str | None = None):
        super().__init__(message)
        self._details = list(details)

    @property
    def details(self) -> list[FieldError]:
        return self._details


class AuthenticationRequired(AppError):
    code = "AUTHENTICATION_REQUIRED"
    http_status = 401
    default_message = MSG_AUTH_REQUIRED


class InvalidCredentials(AppError):
    code = "INVALID_CREDENTIALS"
    http_status = 401
    default_message = MSG_INVALID_CREDENTIALS


class PermissionDenied(AppError):
    code = "PERMISSION_DENIED"
    http_status = 403
    default_message = MSG_PERMISSION_DENIED


class NotFound(AppError):
    code = "NOT_FOUND"
    http_status = 404
    default_message = MSG_NOT_FOUND

    def __init__(self, target: str | None = None):
        super().__init__(NOT_FOUND_MESSAGES.get(target or "", MSG_NOT_FOUND))
        self.target = target


class BusinessError(AppError):
    http_status = 409

    def __init__(self, code: str, context: dict | None = None, message: str | None = None):
        self.code = code
        super().__init__(message or BUSINESS_MESSAGES.get(code, MSG_VALIDATION))
        self._context = dict(context or {})

    @property
    def context(self) -> dict:
        return self._context


class PaymentServiceError(AppError):
    code = "PAYMENT_SERVICE_ERROR"
    http_status = 502
    default_message = MSG_PAYMENT_SERVICE


class SystemError(AppError):  # IF-029 の契約名（組込みの SystemError とは別）
    code = "INTERNAL_ERROR"
    http_status = 500
    default_message = MSG_INTERNAL


@dataclass
class ErrorCollector:
    """全項目を判定してから ValidationError を送出するための入れ物（全項目列挙）。"""

    errors: list[FieldError] = field(default_factory=list)

    def add(self, field_name: str, reason: str) -> None:
        if not any(item.field == field_name for item in self.errors):
            self.errors.append(FieldError(field_name, reason))

    def has(self, field_name: str) -> bool:
        return any(item.field == field_name for item in self.errors)

    def raise_if_any(self) -> None:
        if self.errors:
            raise ValidationError(self.errors)
