# trace: NFR-SC-05
# trace: DES-009, DES-010, CMP-001, IF-028
"""GAP_FILL（結合試験 visit 4 / round 13 で追加）：製品のテンプレート・コードに自動エスケープの無効化が無いことの検査。

追加理由：確定設計 DES-010 の改訂（Quality Review QR-IT-001 を受けた動的診断の状態の固定）で、テスト戦略表の
Static Security に「製品のテンプレート・コード（app 配下の .html・.py。試験コードを除く）に safe フィルター・
mark_safe・autoescape off の使用が無いこと」が追加された（状態の固定の残存リスク①の補完策：注文確定で作られた注文は
後処理で削除されるため、作られた注文の表示での格納型 XSS は動的診断で観測できない）。開始時の結合ケースにはこの検査が
無かった。実施範囲の定義（docs/requirements/test-execution-scope.json）は NFR-SC-05 に FUNCTIONAL と
DYNAMIC_SECURITY の観点だけを持つため、FUNCTIONAL の観点（スクリプトを含む値を表示してもスクリプトが実行されない）を
支える検査として明示ノードの pytest で実施し、実施範囲の定義・分類は変更しない。

期待値は要件・確定設計から導く。NFR-SC-05：利用者が入力した値を画面に表示する際にスクリプトとして実行されない。
DES-009 Security：テンプレートは自動エスケープ（safe フィルター・mark_safe を禁止）。DES-010：safeseq・SafeString・
TEMPLATES の autoescape 無効化も検出する。検出器自体が各形を検出できることを正の対照で確かめる。
"""

from __future__ import annotations

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
EXCLUDED_DIRS = {"tests", "__pycache__", ".venv", "node_modules", "staticfiles", ".ruff_cache", ".pytest_cache"}
TEMPLATE_RULES = {
    "safe filter": re.compile(r"\|\s*safe(?:seq)?\b"),
    "autoescape off": re.compile(r"\{%-?\s*autoescape\s+off\s*-?%\}"),
    "filter safe": re.compile(r"\{%-?\s*filter\b[^%]*\bsafe(?:seq)?\b[^%]*%\}"),
}
CODE_RULES = {
    "mark_safe": re.compile(r"\bmark_safe\b"),
    "SafeString/SafeText/SafeData": re.compile(r"\bSafe(?:String|Text|Data)\b"),
    "safe filter in code": re.compile(r"""['"][^'"\n]*\|\s*safe(?:seq)?\b"""),
    "autoescape disabled": re.compile(r"""(?:['"]autoescape['"]\s*:\s*False|\bautoescape\s*=\s*False)"""),
    "autoescape off in code": re.compile(r"autoescape\s+off"),
}


# trace: NFR-SC-05, DES-010
def _product_files(suffix: str) -> list[Path]:
    files = []
    for path in sorted(APP.rglob("*" + suffix)):
        if path.is_file() and not EXCLUDED_DIRS & set(path.relative_to(APP).parts[:-1]):
            files.append(path)
    return files


# trace: NFR-SC-05, DES-010
def _findings(text: str, rules: dict) -> list[str]:
    return sorted(name for name, pattern in rules.items() if pattern.search(text))


# trace: NFR-SC-05, DES-009, DES-010, CMP-001, IF-028
def test_product_templates_and_code_never_disable_autoescaping():
    # 検証する受入条件・関連設計: GAP_FILL（DES-010 Static Security の追加検査）, DES-009 Security
    from django.conf import settings

    # 正の対照：検出器が各形を検出できる（検出漏れのまま合格にしない）
    assert _findings("{{ name|safe }}", TEMPLATE_RULES) == ["safe filter"]
    assert _findings("{{ rows|safeseq }}", TEMPLATE_RULES) == ["safe filter"]
    assert _findings("{% autoescape off %}{{ x }}{% endautoescape %}", TEMPLATE_RULES) == ["autoescape off"]
    assert _findings("{% filter force_escape|safe %}x{% endfilter %}", TEMPLATE_RULES) == [
        "filter safe", "safe filter"]
    assert _findings("from django.utils.safestring import mark_safe", CODE_RULES) == ["mark_safe"]
    assert _findings("value = SafeString(text)", CODE_RULES) == ["SafeString/SafeText/SafeData"]
    assert _findings('Template("{{ x|safe }}")', CODE_RULES) == ["safe filter in code"]
    assert _findings('"OPTIONS": {"autoescape": False}', CODE_RULES) == ["autoescape disabled"]
    assert _findings("Engine(autoescape=False)", CODE_RULES) == ["autoescape disabled"]
    assert _findings("{{ name }} {{ name|escape }} {{ total|floatformat }}", TEMPLATE_RULES) == []
    templates, sources = _product_files(".html"), _product_files(".py")
    assert templates and sources, "product templates/code must be scanned"
    problems = []
    for path in templates:
        problems += [f"{path.relative_to(APP).as_posix()}: {name}"
                     for name in _findings(path.read_text(encoding="utf-8"), TEMPLATE_RULES)]
    for path in sources:
        problems += [f"{path.relative_to(APP).as_posix()}: {name}"
                     for name in _findings(path.read_text(encoding="utf-8"), CODE_RULES)]
    assert problems == []
    # 実行時の設定：全テンプレートエンジンが自動エスケープ有効（Django テンプレートの既定は有効、無効化の指定なし）
    for engine in settings.TEMPLATES:
        assert engine["BACKEND"] == "django.template.backends.django.DjangoTemplates", engine["BACKEND"]
        assert engine.get("OPTIONS", {}).get("autoescape", True) is True
