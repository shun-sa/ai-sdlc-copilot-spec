# trace: CMP-013, IF-001, EC-014
"""ページ番号の検証とページ情報の算出（IF-001 のページング形式、CMN-35）。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TypeVar

from core.text import digits_to_int

T = TypeVar("T")

PAGE_PATTERN = re.compile(r"^[0-9]+$")
PAGE_REASON = "ページは1以上の整数で指定してください。"


# trace: IF-001, EC-014
def parse_page(value) -> tuple[int | None, str | None]:
    """page の値を検証する。(ページ番号, 理由) を返し、不備なら番号は None。省略時は1。"""

    if value is None:
        return 1, None
    if isinstance(value, bool):
        return None, PAGE_REASON
    if isinstance(value, int):
        return (value, None) if value >= 1 else (None, PAGE_REASON)
    if isinstance(value, str):
        text = value
        if text == "":
            return 1, None
        if PAGE_PATTERN.fullmatch(text):
            # 桁数が整数変換上限を超えるページ番号も総ページ数超過（0件の一覧）として扱い、例外にしない（CMN-35）。
            number = digits_to_int(text)
            if number >= 1:
                return number, None
    return None, PAGE_REASON


# trace: IF-001
@dataclass(frozen=True)
class Page[T]:
    results: list[T]
    page: int
    page_size: int
    total_count: int
    total_pages: int

    @property
    def start_index(self) -> int:
        return (self.page - 1) * self.page_size + 1 if self.results else 0

    @property
    def end_index(self) -> int:
        return self.start_index + len(self.results) - 1 if self.results else 0


# trace: IF-001
def total_pages(total_count: int, page_size: int) -> int:
    return (total_count + page_size - 1) // page_size if total_count > 0 else 0


# trace: IF-001, EC-014
def bounds(page: int, page_size: int, total_count: int) -> tuple[int, int]:
    """取得範囲 [開始, 終了) を総件数の範囲内に収めて返す（IF-001、EC-014）。

    page が total_pages を超える場合は開始＝終了＝総件数となり、スライスは空（LIMIT/OFFSET を発行しない）。
    ページ番号に上限はないため、OFFSET が DB の整数範囲を超える値を問合せへ渡さない。
    """

    offset = min((page - 1) * page_size, total_count)
    return offset, min(offset + page_size, total_count)
