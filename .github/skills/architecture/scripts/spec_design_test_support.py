"""Synthetic fixtures for framework verification; never project design inputs."""
import json
import re
import shutil
from pathlib import Path

import yaml

import spec_design as design

SOURCE = Path(__file__).resolve().parents[4]


def write(root, relative, value):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n" if isinstance(value, (dict, list)) else value, encoding="utf-8")


def refresh(root):
    manifest = design.read(root, design.MANIFEST)
    manifest["sources"] = [{"path": name, "sha256": design.digest(root / name)} for name in sorted(design.source_paths(root))]
    for artifact in manifest["artifacts"]:
        artifact["sha256"] = design.digest(root / artifact["path"])
    write(root, design.MANIFEST, manifest)


def setup(root):
    shutil.copytree(SOURCE / ".github", root / ".github", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    write(root, "docs/requirements/functional_requirements.md", "# 機能要件\n\n- FR-001: 注文を登録する\n")
    write(root, "docs/requirements/acceptance.md", "# 受入条件\n\n- AC-001: FR-001の注文が記録される\n")
    write(root, "docs/requirements/expected-fr.txt", "FR-001\n")
    write(root, ".github/project-context/project-ai-steering.md", "# 事前承認済み制約\n業務環境を参照する。\n")
    manifest = {"version": 3, "stage": "FINAL", "workflow_profile": "SPEC_DRIVEN_DESIGN", "run_id": "RUN-SDD", "source_revision": "fixture-v1", "sources": [], "artifacts": []}
    replacements = {"成果物名 + ID": "FR-001", "要件成果物 + ID": "FR-001", "成果物 + 節": "docs/architecture/system-architecture.md § アーキテクチャ概要 (DES-001)", "TASK-ID / なし": "なし", "TASK IDs": "TASK-001", "リンク／結果": "未実施"}
    for row in design.registry(root):
        body = design.visible((root / row["template"]).read_text(encoding="utf-8"))
        body = re.sub(r"\[([^\]\n]+)\]", lambda match: match[0] if match[1] in (" ", "-", "x", "!", "P", "Table view") else replacements.get(match[1], "注文の仕様定義"), body)
        body = "\n".join(line for line in body.splitlines() if not line.startswith("| 2 |")) + "\n"
        front = {"document_type": "SPEC_DESIGN", "design_id": row["design_id"], "title": row["title"], "status": "FINAL", "applicability": "APPLICABLE", "related_requirement_ids": ["FR-001"]}
        write(root, row["path"], "---\n" + yaml.safe_dump(front, allow_unicode=True, sort_keys=False) + "---\n\n" + body)
        manifest["artifacts"].append({"artifact_id": row["design_id"], "path": row["path"], "template": row["template_key"], "template_sha256": design.digest(root / row["template"]), "sha256": design.digest(root / row["path"]), "related_requirement_ids": ["FR-001"], "related_addr_ids": []})
    write(root, design.MANIFEST, manifest)
    refresh(root)


def assurance(root):
    for kind in ("quality-review", "security-review", "traceability"):
        name = "traceability-report" if kind == "traceability" else kind + "-report"
        report_path = f"reports/{kind}/{name}.json"
        report = {"status": "PASS", "audit_scope": "ARCHITECTURE", "workflow_profile": "SPEC_DRIVEN_DESIGN", "design_manifest_sha256": design.digest(root / design.MANIFEST), "fixture": kind}
        write(root, report_path, report)
        write(root, f"reports/{kind}/validation-result.json", {**report, "errors": [], "report_sha256": design.digest(root / report_path)})


def gate(root):
    errors = design.write_validation(root)
    if errors:
        raise AssertionError(errors)
    assurance(root)
    errors = design.write_gate(root)
    if errors:
        raise AssertionError(errors)
