from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path


PROFILE_PATH = ".github/workflow-profile.json"
DIRECT = "NO_DESIGN_ADDR"
EXCLUDED = ("ARCHITECTURE", "ADDR")
EXPECTED = {"schema_version": 1, "profile": DIRECT, "condition_id": "C0", "excluded_phases": list(EXCLUDED)}
SPEC = "SPEC_DRIVEN_DESIGN"
SPEC_EXPECTED = {"schema_version": 1, "profile": SPEC, "condition_id": "SDD", "excluded_phases": ["ADDR"]}


def context(root: Path) -> dict:
    path = root / PROFILE_PATH
    if not path.is_file():
        return {"schema_version": 1, "profile": "FULL", "condition_id": None, "excluded_phases": []}
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if value not in (EXPECTED, SPEC_EXPECTED):
        raise ValueError("Unexpected workflow profile; use the fixed C0 or specification-driven design profile.")
    return value


def direct(root: Path) -> bool:
    return context(root)["profile"] == DIRECT


def spec(root: Path) -> bool:
    return context(root)["profile"] == SPEC


def configured(root: Path) -> bool:
    return context(root)["profile"] != "FULL"


def require_phase(root: Path, phase: str) -> None:
    if phase in context(root)["excluded_phases"]:
        raise ValueError(f"{phase} is excluded by the workflow profile.")


def check_workspace(root: Path) -> None:
    if spec(root):
        for relative in ("docs/addr", "docs/adr", "reports/addr"):
            directory = root / relative
            if directory.exists() and any(path.is_file() for path in directory.rglob("*")):
                raise ValueError(f"Specification-driven design must not reuse or generate ADDR artifacts: {relative}")
        for name in ("addr-request.json", "addr-result.json", "design-input.json"):
            if (root / "reports/architecture" / name).exists():
                raise ValueError(f"Legacy ADDR handoff is not valid in this workflow: {name}")
        return
    if not direct(root):
        return
    for relative in ("docs/architecture", "docs/addr", "docs/adr", "reports/architecture", "reports/addr"):
        directory = root / relative
        if directory.exists() and any(path.is_file() for path in directory.rglob("*")):
            raise ValueError(f"C0 must not reuse or generate design/ADDR artifacts: {relative}")


def effective_policy(root: Path, policy: dict, kind: str) -> dict:
    if spec(root):
        return specification_policy(policy, kind)
    if not direct(root):
        return policy
    result = copy.deepcopy(policy)
    result["workflow_profile"] = DIRECT
    if kind == "traceability":
        result["integration"]["preserve_architecture_gate"] = False
        for category in ("addr", "entity", "file_definition", "task"):
            result["sources"][category] = []
        for category in ("code", "unit_test", "integration_test"):
            result[category]["allowed"] = ["requirement", "acceptance"]
        excluded_checks = {"C02", "C03", "C04", "C09"}
        for scope in result["checks"]["scopes"].values():
            for level in ("fail", "warn"):
                scope[level] = [check for check in scope.get(level, []) if check not in excluded_checks]
        result["excluded_checks"] = sorted(excluded_checks)
        result["checks"]["commit_prefixes"] = result["ids"]["requirement"] + ["CR"]
    elif kind == "loop":
        for phase in EXCLUDED:
            result["required_checks"].pop(phase, None)
    elif kind in ("quality-review", "security-review"):
        result["audit"]["allowed_scopes"] = [scope for scope in result["audit"]["allowed_scopes"] if scope not in EXCLUDED]
        if kind == "quality-review":
            for classification in ("ARCHITECTURE_QUALITY_ISSUE", "ADDR_QUALITY_ISSUE"):
                result["issues"]["classifications"] = [value for value in result["issues"]["classifications"] if value != classification]
                result["routing"].pop(classification, None)
            result["quality"]["implementation"]["require_accepted_adr_alignment"] = False
    elif kind == "failure-triage":
        result["analysis"]["root_cause_priority"] = [phase for phase in result["analysis"]["root_cause_priority"] if phase not in EXCLUDED]
        result["classification"]["allowed"] = [value for value in result["classification"]["allowed"] if value != "ADR_REQUIRED"]
        result["routing"].pop("ADR_REQUIRED", None)
        result["routes"]["allowed"] = [phase for phase in result["routes"]["allowed"] if phase not in EXCLUDED]
        result["invalidation"] = {phase: [target for target in targets if target not in EXCLUDED] for phase, targets in result["invalidation"].items() if phase not in EXCLUDED}
    elif kind in ("unit-test", "integration-test"):
        result.setdefault("traceability", {})["require_related_adr_when_applicable"] = False
    else:
        raise ValueError("Unknown policy kind: " + kind)
    return result


def specification_policy(policy: dict, kind: str) -> dict:
    result = copy.deepcopy(policy)
    result["workflow_profile"] = SPEC
    if kind == "traceability":
        result["ids"]["design"] = ["DES", "CMP", "DF", "SEQ", "IF", "EC"]
        result["sources"].update(addr=[], entity=[], file_definition=[], design=["docs/architecture/*.md"], task=["docs/architecture/implementation-task-list.md"])
        result["code"]["allowed"] = ["design"]
        for category in ("unit_test", "integration_test"):
            result[category]["allowed"] = ["requirement", "acceptance", "design", "task"]
        excluded = {"C02", "C03", "C09"}
        for scope in result["checks"]["scopes"].values():
            for level in ("fail", "warn"):
                scope[level] = [check for check in scope.get(level, []) if check not in excluded]
        result["excluded_checks"] = sorted(excluded)
        result["integration"]["allow_requirement_when_addr_not_needed"] = False
    elif kind == "loop":
        result["required_checks"].pop("ADDR", None)
    elif kind in ("quality-review", "security-review"):
        result["audit"]["allowed_scopes"] = [scope for scope in result["audit"]["allowed_scopes"] if scope != "ADDR"]
        if kind == "quality-review":
            result["issues"]["classifications"] = [value for value in result["issues"]["classifications"] if value != "ADDR_QUALITY_ISSUE"]
            result["routing"].pop("ADDR_QUALITY_ISSUE", None)
            for category in ("architecture", "implementation"):
                result["quality"][category]["require_accepted_adr_alignment"] = False
                result["quality"][category]["require_design_alignment"] = True
    elif kind == "failure-triage":
        result["analysis"]["root_cause_priority"] = [phase for phase in result["analysis"]["root_cause_priority"] if phase != "ADDR"]
        result["classification"]["allowed"] = ["DESIGN_REQUIRED" if value == "ADR_REQUIRED" else value for value in result["classification"]["allowed"]]
        result["routing"].pop("ADR_REQUIRED", None)
        result["routing"]["DESIGN_REQUIRED"] = "ARCHITECTURE"
        result["routes"]["allowed"] = [phase for phase in result["routes"]["allowed"] if phase != "ADDR"]
        result["invalidation"] = {phase: [target for target in targets if target != "ADDR"] for phase, targets in result["invalidation"].items() if phase != "ADDR"}
    elif kind in ("unit-test", "integration-test"):
        allowed = result.setdefault("error_classification", {"allowed": []})["allowed"]
        result["error_classification"]["allowed"] = ["DESIGN_REQUIRED" if value == "ADR_REQUIRED" else value for value in allowed]
        if "DESIGN_REQUIRED" not in result["error_classification"]["allowed"]:
            result["error_classification"]["allowed"].append("DESIGN_REQUIRED")
        result.setdefault("traceability", {})["require_related_adr_when_applicable"] = False
        result["traceability"]["require_design_reference"] = True
    else:
        raise ValueError("Unknown policy kind: " + kind)
    return result


def report_errors(root: Path, report: dict, kind: str) -> list[str]:
    if not configured(root):
        return []
    errors = []
    profile = context(root)
    excluded = profile["excluded_phases"]
    if report.get("workflow_profile") != profile["profile"]:
        errors.append("Report must identify workflow_profile=" + profile["profile"])
    if spec(root) and report.get("audit_scope") in ("ARCHITECTURE", "IMPLEMENTATION", "UNIT_TEST", "INTEGRATION_TEST", "FULL"):
        import hashlib
        manifest = root / "reports/architecture/design-manifest.json"
        if not manifest.is_file() or report.get("design_manifest_sha256") != hashlib.sha256(manifest.read_bytes()).hexdigest():
            errors.append("Assurance report must bind the current design_manifest_sha256")
    for key in ("audit_scope", "source_phase", "recommended_route", "resume_from"):
        if report.get(key) in excluded:
            errors.append(f"Report {key} targets an excluded phase.")
    for phase in report.get("invalidated_phases", []) if isinstance(report.get("invalidated_phases"), list) else []:
        if phase in excluded:
            errors.append("Excluded phases must not be invalidated or revisited.")
    for issue in report.get("issues", []) if isinstance(report.get("issues"), list) else []:
        if isinstance(issue, dict) and issue.get("recommended_route") in excluded:
            errors.append("Issue routes to an excluded phase.")
    if kind == "quality-review" and direct(root):
        criteria = report.get("criteria_results", [])
        architecture = [item for item in criteria if isinstance(item, dict) and item.get("criterion") == "architecture-quality"] if isinstance(criteria, list) else []
        if len(architecture) != 1 or architecture[0].get("applicable") is not False or architecture[0].get("result") != "NOT_APPLICABLE" or not architecture[0].get("reason"):
            errors.append("architecture-quality must be explicitly NOT_APPLICABLE with a C0 exclusion reason.")
    return errors


def bind_result(root: Path, report_path: Path, result: dict) -> None:
    if not configured(root):
        return
    import hashlib
    result["workflow_profile"] = context(root)["profile"]
    if spec(root):
        manifest = root / "reports/architecture/design-manifest.json"
        if manifest.is_file():
            result["design_manifest_sha256"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
        if report_path.is_file():
            result["report_sha256"] = hashlib.sha256(report_path.read_bytes()).hexdigest()


def integration_errors(root: Path, plan: dict, evidence: dict | None = None) -> list[str]:
    if not configured(root):
        return []
    check_workspace(root)
    errors = []
    for label, document in (("plan", plan), ("evidence", evidence)):
        if document is None:
            continue
        if document.get("workflow_profile") not in (None, context(root)["profile"]):
            errors.append(f"Integration {label} cannot identify a different workflow profile")
        for key in ("cases", "case_results", "traceability"):
            values = document.get(key, [])
            if not isinstance(values, list):
                continue
            for item in values:
                if isinstance(item, dict) and item.get("related_adr") is not None:
                    errors.append(f"Integration {label}/{key}: related_adr must be null")
    if spec(root):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent / "skills/architecture/scripts"))
        from spec_design import design_ids
        known = design_ids(root, applicable_only=True) - {"DES-011"}
        for item in plan.get("cases", []):
            refs = item.get("related_design_ids") if isinstance(item, dict) else None
            if not isinstance(refs, list) or not refs or any(not isinstance(value, str) or value not in known for value in refs) or len(refs) != len(set(refs)):
                errors.append("Every integration case requires real related_design_ids from the design documents")
        cases = {item["case_id"]: item for item in plan.get("cases", []) if isinstance(item, dict) and "case_id" in item}
        for item in (evidence or {}).get("traceability", []):
            if isinstance(item, dict) and item.get("case_id") in cases and item.get("related_design_ids") != cases[item["case_id"]].get("related_design_ids"):
                errors.append("Integration evidence design references differ from the plan")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the fixed development workflow profile.")
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()
    root = Path(args.repo_root).resolve()
    try:
        profile = context(root)
        check_workspace(root)
        print(json.dumps({"status": "PASS", **profile, "measurement_start_phase": "IMPLEMENTATION" if direct(root) else "ARCHITECTURE"}, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, TypeError) as error:
        print(f"[FAIL] {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
