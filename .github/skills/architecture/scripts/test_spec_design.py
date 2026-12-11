from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import spec_design as design
import spec_design_test_support as support

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import workflow_profile as profile


class SpecificationDesignTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        support.setup(self.root)

    def errors(self):
        return design.validate_design(self.root)[0]

    def replace(self, path, before, after, refresh=True):
        target = self.root / path
        self.assertIn(before, target.read_text(encoding="utf-8"))
        target.write_text(target.read_text(encoding="utf-8").replace(before, after), encoding="utf-8")
        if refresh:
            support.refresh(self.root)

    def test_eleven_supplied_documents_validate_without_addr(self):
        self.assertEqual([], self.errors())
        self.assertEqual(11, len(design.registry(self.root)))
        self.assertIn("CMP-001", design.design_ids(self.root))

    def test_fixed_profile_keeps_design_and_excludes_only_addr(self):
        self.assertEqual(["ADDR"], profile.context(self.root)["excluded_phases"])
        profile.require_phase(self.root, "ARCHITECTURE")
        with self.assertRaises(ValueError):
            profile.require_phase(self.root, "ADDR")

    def test_wrong_condition_id_fails(self):
        value = profile.context(self.root)
        value["condition_id"] = "C0"
        support.write(self.root, profile.PROFILE_PATH, value)
        self.assertTrue(self.errors())

    def test_missing_document_fails(self):
        (self.root / "docs/architecture/sequence-diagrams.md").unlink()
        self.assertTrue(self.errors())

    def test_changed_source_hash_fails(self):
        support.write(self.root, "docs/requirements/acceptance.md", "# Changed\n")
        self.assertTrue(any("SHA-256" in error for error in self.errors()))

    def test_changed_artifact_hash_fails(self):
        self.replace("docs/architecture/data-model.md", "# データモデル", "# データモデル\n変更", False)
        self.assertTrue(any("SHA-256" in error for error in self.errors()))

    def test_changed_template_hash_fails(self):
        path = self.root / design.registry(self.root)[0]["template"]
        path.write_text(path.read_text(encoding="utf-8") + "\n変更\n", encoding="utf-8")
        self.assertTrue(any("template SHA-256" in error for error in self.errors()))

    def test_template_headings_are_preserved(self):
        self.replace("docs/architecture/data-model.md", "## 状態モデル", "## 別名")
        self.assertTrue(any("headings" in error for error in self.errors()))

    def test_template_table_columns_are_preserved(self):
        self.replace("docs/architecture/component-design.md", "| Component ID |", "| ID |")
        self.assertTrue(any("table columns" in error for error in self.errors()))

    def test_applicable_table_cannot_contain_only_headers(self):
        path = self.root / "docs/architecture/technology-stack.md"
        text = path.read_text(encoding="utf-8")
        text = "\n".join(line for line in text.splitlines() if not line.startswith(("| Language / Runtime |", "| Framework |", "| Storage |", "| Test Framework |"))) + "\n"
        path.write_text(text, encoding="utf-8")
        support.refresh(self.root)
        self.assertTrue(any("concrete rows" in error for error in self.errors()))

    def test_design_element_id_cannot_be_defined_in_two_table_rows(self):
        self.replace("docs/architecture/component-design.md", "| CMP-001 |", "| CMP-001 | duplicate | input | output | dependency | FR-001 |\n| CMP-001 |")
        self.assertTrue(any("Duplicate design element definition: CMP-001" in error for error in self.errors()))

    def test_task_checkbox_and_progress_status_must_match(self):
        self.replace("docs/architecture/implementation-task-list.md", "| TASK-001 | 未着手 |", "| TASK-001 | 完了 |")
        self.assertTrue(any("checkbox/progress status differs" in error for error in self.errors()))

    def test_unresolved_clarification_cannot_be_final(self):
        self.replace("docs/architecture/data-model.md", "# データモデル", "# データモデル\n[NEEDS CLARIFICATION]")
        self.assertTrue(any("clarification" in error for error in self.errors()))

    def test_unknown_design_reference_fails(self):
        self.replace("docs/architecture/data-model.md", "# データモデル", "# データモデル\nDES-999")
        self.assertTrue(any("unknown reference DES-999" in error for error in self.errors()))

    def test_unknown_requirement_in_metadata_fails(self):
        self.replace("docs/architecture/data-model.md", "- FR-001", "- FR-999")
        self.assertTrue(any("related_requirement_ids" in error for error in self.errors()))

    def test_missing_expected_fr_fails(self):
        (self.root / "docs/requirements/expected-fr.txt").unlink()
        self.assertTrue(self.errors())

    def test_expected_fr_cannot_omit_a_requirement(self):
        support.write(self.root, "docs/requirements/functional_requirements.md", "# 要件\n- FR-001: 登録\n- FR-002: 取消\n")
        support.refresh(self.root)
        self.assertTrue(any("classify all" in error for error in self.errors()))

    def test_no_design_or_task_gap_for_approved_fr(self):
        support.write(self.root, "docs/requirements/functional_requirements.md", "# 要件\n- FR-001: 登録\n- FR-002: 取消\n")
        support.write(self.root, "docs/requirements/expected-fr.txt", "FR-001\nFR-002\n")
        support.refresh(self.root)
        self.assertTrue(any("FR-002: missing design/task" in error for error in self.errors()))

    def test_mandatory_design_cannot_be_not_applicable(self):
        self.replace("docs/architecture/system-architecture.md", "applicability: APPLICABLE", "applicability: NOT_APPLICABLE\nreason: 不要")
        self.assertTrue(any("non-applicability" in error for error in self.errors()))

    def test_optional_design_needs_a_concrete_na_reason(self):
        self.replace("docs/architecture/sequence-diagrams.md", "applicability: APPLICABLE", "applicability: NOT_APPLICABLE")
        self.assertTrue(any("non-applicability" in error for error in self.errors()))

    def test_optional_design_may_be_na_with_reason(self):
        self.replace("docs/architecture/sequence-diagrams.md", "applicability: APPLICABLE", "applicability: NOT_APPLICABLE\nreason: 単一同期操作で追加のシナリオ図は不要")
        self.assertEqual([], self.errors())

    def test_task_requires_a_real_design_reference(self):
        self.replace("docs/architecture/implementation-task-list.md", "(DES-001)", "(DES-999)")
        self.assertTrue(any("unknown requirement/design" in error for error in self.errors()))

    def test_task_cannot_reference_its_own_plan_as_design(self):
        self.replace("docs/architecture/implementation-task-list.md", "(DES-001)", "(DES-011)")
        self.assertTrue(any("self plan reference" in error for error in self.errors()))

    def test_task_self_dependency_fails(self):
        self.replace("docs/architecture/implementation-task-list.md", "依存タスク: なし", "依存タスク: TASK-001")
        self.assertTrue(any("invalid dependency" in error for error in self.errors()))

    def test_unknown_task_dependency_fails(self):
        self.replace("docs/architecture/implementation-task-list.md", "依存タスク: なし", "依存タスク: TASK-999")
        self.assertTrue(any("invalid dependency" in error for error in self.errors()))

    def test_task_wave_table_cannot_omit_work(self):
        self.replace("docs/architecture/implementation-task-list.md", "| 1 | TASK-001 |", "| 1 | なし |")
        self.assertTrue(any("exact task set" in error for error in self.errors()))

    def test_addr_source_is_rejected(self):
        support.write(self.root, "docs/addr/ADDR-001.md", "legacy decision")
        self.assertTrue(any("must not reuse" in error for error in self.errors()))

    def test_legacy_addr_request_is_rejected(self):
        support.write(self.root, "reports/architecture/addr-request.json", {})
        self.assertTrue(any("Legacy ADDR handoff" in error for error in self.errors()))

    def test_gate_requires_three_independent_results(self):
        self.assertEqual([], design.write_validation(self.root))
        self.assertTrue(design.write_gate(self.root))

    def test_validated_gate_allows_implementation_without_addr(self):
        support.gate(self.root)
        self.assertEqual([], design.validate_gate(self.root))
        self.assertFalse((self.root / "reports/addr").exists())

    def test_stale_design_invalidates_implementation_gate(self):
        support.gate(self.root)
        self.replace("docs/architecture/data-model.md", "# データモデル", "# データモデル\n修正")
        self.assertTrue(design.validate_gate(self.root))

    def test_mutated_archived_assurance_fails(self):
        support.gate(self.root)
        gate = design.read(self.root, design.GATE)
        support.write(self.root, gate["assurance"][0]["report"], {"status": "PASS"})
        self.assertTrue(design.validate_gate(self.root))

    def test_gate_alias_cannot_be_missing(self):
        support.gate(self.root)
        (self.root / design.GATE_ALIAS).unlink()
        self.assertTrue(design.validate_gate(self.root))

    def test_excluded_checks_keep_task_and_fr_code_audits(self):
        import yaml
        policy = yaml.safe_load((self.root / ".github/skills/traceability-audit/policy/traceability-policy.yaml").read_text(encoding="utf-8"))
        effective = profile.effective_policy(self.root, policy, "traceability")
        self.assertEqual(["C02", "C03", "C09"], effective["excluded_checks"])
        self.assertIn("C04", effective["checks"]["scopes"]["ARCHITECTURE"]["fail"])
        self.assertIn("C12", effective["checks"]["scopes"]["FULL"]["fail"])

    def test_trace_design_to_code_and_reverse_reaches_fr(self):
        support.gate(self.root)
        support.write(self.root, "app/service.py", "# trace: CMP-001\ndef value():\n    return 1\n")
        sys.path.insert(0, str(support.SOURCE / ".github/skills/traceability-audit/scripts"))
        import trace_check as trace
        audit = trace.Auditor(self.root, trace.load_policy(support.SOURCE / trace.DEFAULT_POLICY), "IMPLEMENTATION")
        audit.load()
        audit.check_all(None)
        self.assertFalse([issue.text() for issue in audit.issues if issue.level == "FAIL"])
        self.assertIn("FR-001", audit.requirement_origins("CMP-001"))
        row = next(row for row in audit.requirement_rows() if row["要件ID"] == "FR-001")
        self.assertIn("CMP-001", row["設計"])
        self.assertEqual(["app/service.py"], row["コード"])

    def test_code_without_a_design_annotation_is_rejected(self):
        support.gate(self.root)
        support.write(self.root, "app/service.py", "# trace: FR-001\ndef value():\n    return 1\n")
        sys.path.insert(0, str(support.SOURCE / ".github/skills/traceability-audit/scripts"))
        import trace_check as trace
        audit = trace.Auditor(self.root, trace.load_policy(support.SOURCE / trace.DEFAULT_POLICY), "IMPLEMENTATION")
        audit.load()
        audit.check_all(None)
        self.assertTrue([issue for issue in audit.issues if issue.check == "C05" and issue.level == "FAIL"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
