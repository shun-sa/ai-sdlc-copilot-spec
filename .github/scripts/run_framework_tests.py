"""Run the framework's regression suites, separately from application tests."""
import json
import re
import subprocess
import sys
from pathlib import Path


root = Path(__file__).resolve().parents[2]
suites = []
for path in sorted(root.glob(".github/skills/*/scripts/test_*.py")):
    result = subprocess.run([sys.executable, "-X", "utf8", str(path)], cwd=root, capture_output=True, timeout=90)
    output = (result.stdout + result.stderr).decode("utf-8", errors="replace")
    match = re.search(r"Ran (\d+) tests?", output)
    suites.append({"path": path.relative_to(root).as_posix(), "status": "PASS" if result.returncode == 0 else "FAIL", "tests": int(match[1]) if match else None})
    print(f"[{suites[-1]['status']}] {suites[-1]['path']}: {suites[-1]['tests']}", flush=True)
    if result.returncode:
        print(output, flush=True)
report = {"status": "PASS" if all(row["status"] == "PASS" for row in suites) else "FAIL",
    "scope": "FRAMEWORK_REGRESSION; not application test execution", "total_tests": sum(row["tests"] or 0 for row in suites), "suites": suites}
destination = root / "reports/framework-tests/summary.json"
destination.parent.mkdir(parents=True, exist_ok=True)
destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"[{report['status']}] {report['total_tests']} tests")
raise SystemExit(report["status"] != "PASS")
