"""Specification-driven design: eleven canonical documents, tasks and immutable handoff."""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from workflow_profile import SPEC, check_workspace, context

POLICY = ".github/skills/architecture/policy/spec-design-policy.json"
MANIFEST = "reports/architecture/design-manifest.json"
VALIDATION = "reports/architecture/validation-result.json"
ANALYSIS = "reports/architecture/cross-artifact-consistency.json"
GATE = "reports/architecture/design-gate.json"
GATE_ALIAS = "reports/architecture/architecture-gate.json"
REQ_PREFIX = r"(?:FR|NFR|SEC|CON|DR|IFR|UIR|SCR|UC|AC)"
ID = re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z][A-Z0-9]*)*-\d{2,}\b")
REQ = re.compile(r"\b" + REQ_PREFIX + r"(?:-[A-Z][A-Z0-9]*)*-\d{2,}\b")
TASK = re.compile(r"^- \[([ xX!\-])\]\s+(TASK-\d{2,})\s+(?:\[P\]\s*)?\*\*(必須|任意)\*\*\s+(.+)$", re.M)
CHILD = re.compile(r"^(?:\|\s*|#{1,6}\s*)(CMP|DF|SEQ|IF|EC)-\d{2,}\b")
EXPECTED_KEYS = ("system-architecture", "technology-stack", "data-model", "component-design", "interface-contract", "sequence-diagrams", "data-flow", "error-handling", "non-functional-design", "test-strategy", "implementation-task-list")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local(root: Path, value: str) -> Path:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value or ".." in Path(value).parts or Path(value).is_absolute():
        raise ValueError(f"Invalid repository path: {value}")
    path = (root / value).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Path escapes repository: {value}")
    return path


def read(root: Path, relative: str) -> dict:
    value = json.loads(local(root, relative).read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError("Expected object: " + relative)
    return value


def save(root: Path, relative: str, value: dict) -> None:
    path = local(root, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def visible(text: str) -> str:
    return html.unescape(re.sub(r"\\([\[\]`*_{}()>#+.!\-])", r"\1", re.sub(r"<!--.*?-->", "", text, flags=re.S)))


def parse(text: str) -> tuple[dict, str]:
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text.replace("\r\n", "\n"), re.S)
    if not match:
        raise ValueError("Design document requires YAML metadata")
    front = yaml.safe_load(match[1])
    if not isinstance(front, dict):
        raise ValueError("Design metadata must be an object")
    return front, visible(text[match.end():])


def registry(root: Path) -> list[dict]:
    policy = read(root, POLICY)
    rows = policy.get("documents")
    if policy.get("profile") != SPEC or not isinstance(rows, list) or len(rows) != 11:
        raise ValueError("Exactly eleven supplied design templates are required")
    for number, (row, key) in enumerate(zip(rows, EXPECTED_KEYS), 1):
        if row.get("design_id") != f"DES-{number:03}" or row.get("template_key") != key or row.get("path") != f"docs/architecture/{key}.md" or row.get("template") != f".github/skills/architecture/templates/{key}.template.md":
            raise ValueError("Unexpected design registry entry: " + key)
        local(root, row["path"])
        local(root, row["template"])
    return rows


def requirements(root: Path) -> tuple[set[str], dict[str, set[str]]]:
    known, edges = set(), {}
    for path in (root / "docs/requirements").rglob("*.md"):
        text = visible(path.read_text(encoding="utf-8-sig"))
        in_fence = False
        current = None
        for line in text.splitlines():
            if line.lstrip().startswith(("```", "~~~")):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            definition = re.match(r"^(?:\|\s*|#{1,6}\s*(?:[\d.]+\s+)?|\s*[-*]\s+)[*`]*(" + REQ.pattern[2:-2] + r")\b", line)
            if definition:
                current = definition[1]
                known.add(current)
                edges.setdefault(current, set()).update(REQ.findall(line))
            elif current and (line.startswith(" ") or not line.strip()):
                edges[current].update(REQ.findall(line))
            elif line.startswith("#"):
                current = None
    return known, edges


def origins(refs, edges: dict[str, set[str]]) -> set[str]:
    result, pending = set(), list(refs)
    while pending:
        value = pending.pop()
        if value in result:
            continue
        result.add(value)
        if value.split("-", 1)[0] in ("DR", "IFR", "SCR", "UIR", "UC", "AC"):
            pending.extend(edges.get(value, set()) - result)
    return result


def source_paths(root: Path) -> set[str]:
    paths = {p.relative_to(root).as_posix() for p in (root / "docs/requirements").rglob("*.md") if p.is_file()}
    paths.add("docs/requirements/expected-fr.txt")
    steering = ".github/project-context/project-ai-steering.md"
    if (root / steering).is_file():
        paths.add(steering)
    return paths


def expected_fr(root: Path, known: set[str], errors: list[str]) -> set[str]:
    path = root / "docs/requirements/expected-fr.txt"
    if not path.is_file():
        errors.append("Missing approved expected-fr.txt")
        return set()
    selected, classified = set(), set()
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"(FR-\d{2,})|EXCLUDE\s+(FR-\d{2,}):\s*(\S.*)", line)
        if not match:
            errors.append("Invalid expected-fr entry: " + line)
            continue
        identifier = match[1] or match[2]
        if identifier not in known or identifier in classified:
            errors.append("Unknown or duplicate expected FR: " + identifier)
        classified.add(identifier)
        if match[1]:
            selected.add(identifier)
    if classified != {value for value in known if re.fullmatch(r"FR-\d{2,}", value)}:
        errors.append("expected-fr.txt must classify all canonical FR exactly once")
    if not selected:
        errors.append("At least one approved implementation FR is required")
    return selected


def design_ids(root: Path, applicable_only: bool = False) -> set[str]:
    result = set()
    for row in registry(root):
        path = local(root, row["path"])
        if not path.is_file():
            continue
        front, body = parse(path.read_text(encoding="utf-8-sig"))
        if applicable_only and front.get("applicability") != "APPLICABLE":
            continue
        if front.get("design_id") == row["design_id"]:
            result.add(row["design_id"])
        for line in body.splitlines():
            if CHILD.match(line):
                result.update(ID.findall(line.split("|", 2)[1] if line.startswith("|") else line.split(" ", 1)[-1])[:1])
    return result


def task_records(body: str) -> list[dict]:
    matches = list(TASK.finditer(body))
    rows = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        block = body[match.end():end].split("\n## ", 1)[0]
        fields = {name: value.strip() for name, value in re.findall(r"^\s+-\s+(要件参照|設計参照|実施内容|期待結果|依存タスク|検証):\s*(.+)$", block, re.M)}
        rows.append({"id": match[2], "classification": match[3], "marker": match[1], "fields": fields,
            "requirements": REQ.findall(fields.get("要件参照", "")), "design": [value for value in ID.findall(fields.get("設計参照", "")) if not value.startswith("TASK-")],
            "dependencies": re.findall(r"TASK-\d{2,}", fields.get("依存タスク", ""))})
    return rows


def check_tasks(body: str, known: set[str], design: set[str], errors: list[str]) -> list[dict]:
    rows = task_records(body)
    by_id = {row["id"]: row for row in rows}
    if not rows or len(by_id) != len(rows):
        errors.append("Implementation tasks must have unique TASK IDs")
    fields = {"要件参照", "設計参照", "実施内容", "期待結果", "依存タスク", "検証"}
    for row in rows:
        if set(row["fields"]) != fields or not row["requirements"] or not row["design"]:
            errors.append(row["id"] + ": all task fields and explicit requirement/design IDs are required")
        if set(row["requirements"]) - known or set(row["design"]) - design or "DES-011" in row["design"]:
            errors.append(row["id"] + ": unknown requirement/design reference or self plan reference")
        for dependency in row["dependencies"]:
            if dependency not in by_id or dependency == row["id"]:
                errors.append(row["id"] + ": invalid dependency " + dependency)
    visiting, visited = set(), set()

    def visit(identifier):
        if identifier in visiting:
            errors.append("Cyclic task dependency: " + identifier)
            return
        if identifier in visited or identifier not in by_id:
            return
        visiting.add(identifier)
        for dependency in by_id[identifier]["dependencies"]:
            visit(dependency)
        visiting.remove(identifier)
        visited.add(identifier)

    for identifier in by_id:
        visit(identifier)
    waves = {}
    progress = {}
    for line in body.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0].isdigit():
            for identifier in re.findall(r"TASK-\d{2,}", cells[1]):
                if identifier in waves:
                    errors.append("Task appears in multiple waves: " + identifier)
                waves[identifier] = int(cells[0])
        if len(cells) == 4 and re.fullmatch(r"TASK-\d{2,}", cells[0]):
            if cells[0] in progress:
                errors.append("Duplicate task progress row: " + cells[0])
            progress[cells[0]] = cells[1:]
    if set(waves) != set(by_id) or set(progress) != set(by_id):
        errors.append("Wave/progress tables must cover the exact task set")
    for row in rows:
        if row["id"] in progress and progress[row["id"]][1] != row["classification"]:
            errors.append("Task mandatory/optional classification differs: " + row["id"])
        statuses = {" ": "未着手", "-": "実行中", "x": "完了", "X": "完了", "!": "ブロック"}
        if row["id"] in progress and progress[row["id"]][0] != statuses[row["marker"]]:
            errors.append("Task checkbox/progress status differs: " + row["id"])
        for dependency in row["dependencies"]:
            if dependency in waves and row["id"] in waves and waves[dependency] >= waves[row["id"]]:
                errors.append("Task wave precedes dependency completion: " + row["id"])
    return rows


def snapshot_errors(root: Path, records, expected: set[str], label: str) -> list[str]:
    errors, paths = [], []
    if not isinstance(records, list):
        return [label + " must be an array"]
    for record in records:
        if not isinstance(record, dict):
            errors.append(label + " contains a non-object")
            continue
        try:
            path = local(root, record.get("path"))
            paths.append(record["path"])
            if not path.is_file() or record.get("sha256") != digest(path):
                errors.append(label + ": missing/stale SHA-256: " + record["path"])
        except (OSError, TypeError, ValueError) as error:
            errors.append(str(error))
    if set(paths) != expected or len(paths) != len(set(paths)):
        errors.append(label + " must cover the exact current file set")
    return errors


def validate_design(root: Path) -> tuple[list[str], dict]:
    errors, coverage = [], {}
    try:
        if context(root)["profile"] != SPEC:
            raise ValueError("This design validator requires SPEC_DRIVEN_DESIGN")
        check_workspace(root)
        rows = registry(root)
        known, edges = requirements(root)
        selected = expected_fr(root, known, errors)
        manifest = read(root, MANIFEST)
        if manifest.get("version") != 3 or manifest.get("stage") != "FINAL" or manifest.get("workflow_profile") != SPEC:
            errors.append("Design manifest requires version=3, stage=FINAL and SPEC_DRIVEN_DESIGN")
        if not isinstance(manifest.get("source_revision"), str) or not manifest["source_revision"].strip() or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", str(manifest.get("run_id", ""))):
            errors.append("Manifest requires parent run_id and source_revision")
        errors += snapshot_errors(root, manifest.get("sources"), source_paths(root), "Design sources")
        artifacts = manifest.get("artifacts", [])
        errors += snapshot_errors(root, artifacts, {row["path"] for row in rows}, "Design artifacts")
        artifacts = {record["path"]: record for record in artifacts if isinstance(record, dict) and isinstance(record.get("path"), str)} if isinstance(artifacts, list) else {}
        ids = design_ids(root)
        definitions = {}
        bodies = {}
        refs_by_document = {}
        for row in rows:
            path = local(root, row["path"])
            if not path.is_file():
                continue
            front, body = parse(path.read_text(encoding="utf-8-sig"))
            bodies[row["template_key"]] = body
            artifact = artifacts.get(row["path"], {})
            if front.get("document_type") != "SPEC_DESIGN" or front.get("design_id") != row["design_id"] or front.get("status") != "FINAL":
                errors.append(row["path"] + ": invalid design metadata/ID/status")
            refs = front.get("related_requirement_ids")
            if not isinstance(refs, list) or any(not isinstance(value, str) or value not in known for value in refs) or len(refs) != len(set(refs)):
                errors.append(row["path"] + ": invalid canonical related_requirement_ids")
                refs = []
            refs_by_document[row["design_id"]] = origins(refs, edges)
            if artifact.get("artifact_id") != row["design_id"] or artifact.get("template") != row["template_key"] or artifact.get("related_requirement_ids") != refs or artifact.get("related_addr_ids") not in (None, []):
                errors.append(row["path"] + ": manifest/document linkage differs")
            template = local(root, row["template"])
            if artifact.get("template_sha256") != digest(template):
                errors.append(row["path"] + ": template SHA-256 differs")
            original = visible(template.read_text(encoding="utf-8-sig"))
            headers = re.findall(r"^#{1,2} .+$", original, re.M)
            if any(header not in body.splitlines() for header in headers if "[" not in header):
                errors.append(row["path"] + ": supplied document headings must be preserved")
            applicability = front.get("applicability")
            if applicability != "APPLICABLE":
                refs_by_document[row["design_id"]] = set()
            if applicability == "NOT_APPLICABLE":
                if not row["allow_not_applicable"] or not isinstance(front.get("reason"), str) or not front["reason"].strip():
                    errors.append(row["path"] + ": non-applicability requires an allowed document and a concrete reason")
            elif applicability == "APPLICABLE":
                if not refs:
                    errors.append(row["path"] + ": applicable design requires requirement references")
                for header in (header for header in headers if "[" in header):
                    pattern = re.escape(header)
                    for identifier in ID.findall(header):
                        pattern = pattern.replace(re.escape(identifier), re.escape(identifier.rsplit("-", 1)[0]) + r"-\d{2,}")
                    for placeholder in re.findall(r"\[[^\]]+\]", header):
                        pattern = pattern.replace(re.escape(placeholder), r".+")
                    if not re.search("^" + pattern + "$", body, re.M):
                        errors.append(row["path"] + ": concrete scenario headings are required")
                for header in re.findall(r"^\| .+\|$", original, re.M):
                    if "[" not in header and not re.match(r"^\|\s*[-:]", header) and header not in body.splitlines():
                        errors.append(row["path"] + ": supplied table columns must be preserved")
                    elif "[" not in header and not re.match(r"^\|\s*[-:]", header):
                        lines = body.splitlines()
                        at = lines.index(header)
                        if at + 2 >= len(lines) or not lines[at + 2].strip().startswith("|") or re.match(r"^\|\s*[-:]", lines[at + 2]):
                            errors.append(row["path"] + ": applicable tables need concrete rows or an explicit section non-applicability reason row")
                if "```mermaid" in original and not re.search(r"```mermaid\s*\n\S[\s\S]+?```", body):
                    errors.append(row["path"] + ": Mermaid design is required")
            else:
                errors.append(row["path"] + ": applicability must be explicit")
            placeholders = set(re.findall(r"\[([^\]\n]+)\]", original)) - {" ", "-", "x", "!", "P", "Table view"}
            if "NEEDS CLARIFICATION" in body or any("[" + value + "]" in body for value in placeholders):
                errors.append(row["path"] + ": unresolved clarification/template placeholder")
            if re.search(r"\b(?:ADDR|ADR)-\d", body):
                errors.append(row["path"] + ": ADDR/ADR references are excluded")
            for value in ID.findall(body):
                if value.startswith("TASK-"):
                    continue
                if value not in known | ids:
                    errors.append(row["path"] + ": unknown reference " + value)
            local_definitions = set()
            for line in body.splitlines():
                if CHILD.match(line):
                    value = ID.findall(line)[0]
                    occurrence = ("table" if line.startswith("|") else "heading", value)
                    if occurrence in local_definitions:
                        errors.append("Duplicate design element definition: " + value)
                    local_definitions.add(occurrence)
                    if value in definitions and definitions[value] != row["path"]:
                        errors.append("Duplicate design element ID: " + value)
                    definitions[value] = row["path"]
        tasks = check_tasks(bodies.get("implementation-task-list", ""), known, ids, errors)
        all_tasks = {row["id"] for row in tasks}
        for key, body in bodies.items():
            if set(re.findall(r"\bTASK-\d{2,}\b", body)) - all_tasks:
                errors.append(key + ": unknown TASK reference")
        for identifier in sorted(selected):
            docs = sorted(key for key, refs in refs_by_document.items() if identifier in refs and key != "DES-011")
            task_ids = sorted(row["id"] for row in tasks if identifier in origins(row["requirements"], edges))
            coverage[identifier] = {"design_ids": docs, "task_ids": task_ids}
            if not docs or not task_ids:
                errors.append(identifier + ": missing design/task coverage")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, yaml.YAMLError) as error:
        errors.append(str(error))
    return errors, coverage


def write_validation(root: Path) -> list[str]:
    errors, coverage = validate_design(root)
    result = {"status": "FAIL" if errors else "PASS", "audit_scope": "ARCHITECTURE", "workflow_profile": SPEC,
        "design_manifest_sha256": digest(root / MANIFEST) if (root / MANIFEST).is_file() else None, "errors": errors,
        "coverage": coverage, "scope": "STRUCTURE_AND_LINKS; semantic review remains independent"}
    save(root, VALIDATION, result)
    save(root, ANALYSIS, result)
    path = local(root, "reports/architecture/cross-artifact-consistency.md")
    path.write_text("# 成果物間整合性分析\n\n" + result["status"] + "\n\n構造・参照の検証結果です。独立したQuality/Security/Traceabilityを代替しません。\n\n" + "\n".join(f"- {identifier}: 設計 {', '.join(row['design_ids'])}; Task {', '.join(row['task_ids'])}" for identifier, row in coverage.items()) + "\n\n" + "\n".join("- " + error for error in errors) + "\n", encoding="utf-8")
    return errors


def gate_paths(root: Path) -> set[str]:
    return source_paths(root) | {row[key] for row in registry(root) for key in ("path", "template")} | {MANIFEST, VALIDATION, ANALYSIS, POLICY, ".github/workflow-profile.json"}


def validate_gate(root: Path, candidate: dict | None = None) -> list[str]:
    errors, _ = validate_design(root)
    try:
        gate = read(root, GATE) if candidate is None else candidate
        if gate.get("status") != "PASS" or gate.get("phase") != "ARCHITECTURE" or gate.get("workflow_profile") != SPEC or gate.get("design_manifest_sha256") != digest(root / MANIFEST):
            errors.append("Design Gate must identify the current specification-driven design baseline")
        errors += snapshot_errors(root, gate.get("snapshots"), gate_paths(root), "Design Gate")
        if read(root, VALIDATION).get("status") != "PASS":
            errors.append("Design structure validation must PASS")
        assurance = gate.get("assurance", [])
        if not isinstance(assurance, list) or len(assurance) != 3 or {record.get("kind") for record in assurance} != {"quality-review", "security-review", "traceability"}:
            errors.append("Design Gate requires three independent validated assurance results")
        else:
            for record in assurance:
                errors += snapshot_errors(root, record.get("snapshots"), {record.get("validation"), record.get("report")}, record["kind"])
                validation, report = read(root, record["validation"]), read(root, record["report"])
                for item in (validation, report):
                    if item.get("status") != "PASS" or item.get("audit_scope") != "ARCHITECTURE" or item.get("workflow_profile") != SPEC or item.get("design_manifest_sha256") != digest(root / MANIFEST):
                        errors.append(record["kind"] + ": assurance does not bind the current design manifest/scope/profile")
                if validation.get("errors") or validation.get("report_sha256") != digest(local(root, record["report"])):
                    errors.append(record["kind"] + ": validation/report hash differs")
        if candidate is None and (not (root / GATE_ALIAS).is_file() or (root / GATE_ALIAS).read_bytes() != (root / GATE).read_bytes()):
            errors.append("Implementation Gate alias differs from the validated design Gate")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        errors.append(str(error))
    return errors


def write_gate(root: Path) -> list[str]:
    errors, _ = validate_design(root)
    if errors:
        return errors
    gate = {"status": "PASS", "phase": "ARCHITECTURE", "workflow_profile": SPEC,
        "design_manifest_sha256": digest(root / MANIFEST), "snapshots": [], "assurance": []}
    try:
        gate["snapshots"] = [{"path": relative, "sha256": digest(local(root, relative))} for relative in sorted(gate_paths(root))]
        for kind in ("quality-review", "security-review", "traceability"):
            original = [f"reports/{kind}/validation-result.json", f"reports/{kind}/{'traceability-report' if kind == 'traceability' else kind + '-report'}.json"]
            archived = []
            for relative in original:
                data = local(root, relative).read_bytes()
                path = "reports/architecture/gate-evidence/" + hashlib.sha256(data).hexdigest() + ".json"
                destination = local(root, path)
                destination.parent.mkdir(parents=True, exist_ok=True)
                if destination.exists() and destination.read_bytes() != data:
                    raise ValueError("Immutable Gate evidence collision")
                destination.write_bytes(data)
                archived.append(path)
            gate["assurance"].append({"kind": kind, "validation": archived[0], "report": archived[1],
                "snapshots": [{"path": path, "sha256": digest(local(root, path))} for path in sorted(set(archived))]})
        errors += validate_gate(root, gate)
        if not errors:
            save(root, GATE, gate)
            save(root, GATE_ALIAS, gate)
    except (OSError, ValueError, TypeError, KeyError) as error:
        errors.append(str(error))
    return errors
