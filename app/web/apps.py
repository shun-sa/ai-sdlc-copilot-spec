# trace: CMP-014
"""画面提示層アプリ。--reset の削除対象（画面送信トークン・画面セッション）を登録する。"""

from django.apps import AppConfig

RESET_ORDER_FORM_SUBMISSION = 10
RESET_ORDER_SESSION = 20


class WebConfig(AppConfig):
    name = "web"
    verbose_name = "画面"

    def ready(self) -> None:
        from django.contrib.sessions.models import Session

        from core import reset

        from .models import FormSubmission

        reset.register(RESET_ORDER_FORM_SUBMISSION, FormSubmission)
        reset.register(RESET_ORDER_SESSION, Session)
