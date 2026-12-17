# trace: CMP-002
"""Web API 提示層アプリ（/api・/api/admin）。"""

from django.apps import AppConfig


class ApiConfig(AppConfig):
    name = "api"
    verbose_name = "Web API"
