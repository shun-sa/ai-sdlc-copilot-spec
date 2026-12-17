# trace: CMP-002, IF-001
"""Accept ヘッダーによらず JSON レンダラを選ぶ（ブラウザ用 API ビューを持たないため）。"""

from rest_framework.negotiation import BaseContentNegotiation


class JsonOnlyNegotiation(BaseContentNegotiation):
    def select_parser(self, request, parsers):
        return parsers[0] if parsers else None

    def select_renderer(self, request, renderers, format_suffix=None):
        renderer = renderers[0]
        return renderer, renderer.media_type
