# trace: NFR-OM-06, DES-010
"""coverage.py の生JSON（同一実行の分岐計測結果）から Validator 用の coverage-summary.json を作る。

命令（statements）・行（lines）は coverage.py の実行可能行、分岐（branches）は num_branches／covered_branches、
関数（functions）は coverage.py JSON の functions 領域（モジュール直下の空名領域を除く）で、
1文以上が実行された関数を covered とする。値の推定・補完は行わない（欠測は失敗とする）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


# trace: DES-010
def _pct(covered: int, total: int) -> float:
    return round(100.0 * covered / total, 2) if total else 100.0


# trace: DES-010
def summarize(raw: dict) -> dict:
    meta = raw.get("meta", {})
    if meta.get("branch_coverage") is not True:
        raise SystemExit("Branch coverage was not enabled in the measured run")
    totals = raw["totals"]
    functions_total = 0
    functions_covered = 0
    for name, data in raw["files"].items():
        regions = data.get("functions")
        if regions is None:
            raise SystemExit(f"coverage.py JSON lacks function regions for {name}")
        for function_name, region in regions.items():
            if not function_name:
                continue
            statements = region["summary"]["num_statements"]
            if statements == 0:
                continue
            functions_total += 1
            if region["summary"]["covered_lines"] > 0:
                functions_covered += 1
    statements = {"total": totals["num_statements"], "covered": totals["covered_lines"]}
    branches = {"total": totals["num_branches"], "covered": totals["covered_branches"]}
    functions = {"total": functions_total, "covered": functions_covered}
    return {
        "source": "coverage.py JSON (same execution, branch=True)",
        "coverage_version": meta.get("version"),
        "total": {
            "statements": {**statements, "pct": _pct(statements["covered"], statements["total"])},
            "branches": {**branches, "pct": _pct(branches["covered"], branches["total"])},
            "functions": {**functions, "pct": _pct(functions["covered"], functions["total"])},
            "lines": {**statements, "pct": _pct(statements["covered"], statements["total"])},
        },
        "measured_files": len(raw["files"]),
    }


# trace: DES-010
def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: coverage_summary.py <coverage.json> <coverage-summary.json>")
    raw = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    Path(sys.argv[2]).write_text(json.dumps(summarize(raw), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
