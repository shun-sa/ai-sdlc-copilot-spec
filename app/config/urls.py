# trace: IF-001, IF-028
"""URL ルート：/api（Web API）と画面。エラー応答は web.views の handler で画面・API に振り分ける。"""

from django.urls import include, path, re_path

from api.views import UndefinedView

urlpatterns = [
    re_path(r"^api$", UndefinedView.as_view()),
    path("api/", include("api.urls")),
    path("", include("web.urls")),
]

handler403 = "web.views.handler403"
handler404 = "web.views.handler404"
handler500 = "web.views.handler500"
