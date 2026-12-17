from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import shutil
import unittest
from pathlib import Path

import spec_design as design
import spec_design_test_support as support

for skill in ("quality-review", "security-review", "traceability-audit", "integration-test", "evaluation", "failure-triage"):
    sys.path.insert(0, str(support.SOURCE / f".github/skills/{skill}/scripts"))
import workflow_profile as profile
import integration_test_snapshots as snapshots
import validate_integration_test as integration
import experiment_recorder as recorder
import loop_control as loop
import test_validate_quality_review as qfixture
import test_validate_security_review as sfixture


class SpecificationWorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        support.setup(self.root)
        # These legacy snapshot fixtures synthesize pre-foundation evidence. The real design
        # assurance test below explicitly enables the new contract and exercises its packet binding.
        (self.root / '.github/test-foundation-policy.json').unlink(missing_ok=True)
        self.reports = self.root / "reports/integration-test"
        self.plan_path = self.reports / "integration-test-plan.json"
        self.evidence_path = self.reports / "integration-test-evidence.json"

    def cli(self, skill, name, *args):
        result = subprocess.run([sys.executable, "-X", "utf8", str(support.SOURCE / f".github/skills/{skill}/scripts/{name}.py"), *args], cwd=self.root, capture_output=True)
        self.assertEqual(0, result.returncode, (result.stdout + result.stderr).decode("utf-8", errors="replace"))

    def real_design_assurance(self):
        shutil.copyfile(support.SOURCE / '.github/test-foundation-policy.json', self.root / '.github/test-foundation-policy.json')
        self.assertEqual([], design.write_validation(self.root))
        from evidence_tools import packet
        input_packet = packet(self.root, 'ARCHITECTURE', 'RUN-SDD-ASSURANCE')
        for kind, fixture in (("quality-review", qfixture), ("security-review", sfixture)):
            folder = self.root / f"reports/{kind}"
            report_path = folder / (kind + "-report.json")
            report = fixture.base_report("ARCHITECTURE")
            report.update(run_id='RUN-SDD-ASSURANCE', input_packet=input_packet)
            if kind == "security-review":
                names = fixture.validator.discover_criteria(self.root / f".github/skills/{kind}/criteria", "*.criterion.md")
                report["criteria_results"] = [{"criterion": name, "applicable": fixture.validator.criterion_scope_applicable(name, "ARCHITECTURE"),
                    "result": "PASS" if fixture.validator.criterion_scope_applicable(name, "ARCHITECTURE") else "NOT_APPLICABLE", "reason": "Outside current scope when not applicable"} for name in sorted(names)]
                report["summary"]["criteria_total"] = len(names)
                report["summary"]["criteria_pass"] = sum(row["result"] == "PASS" for row in report["criteria_results"])
                report["summary"]["criteria_not_applicable"] = sum(row["result"] == "NOT_APPLICABLE" for row in report["criteria_results"])
            report.update(workflow_profile=profile.SPEC, design_manifest_sha256=design.digest(self.root / design.MANIFEST), source_baseline_sha256=design.digest(self.root / design.MANIFEST))
            support.write(self.root, report_path.relative_to(self.root), report)
            support.write(self.root, (folder / (kind + "-report.md")).relative_to(self.root), "# Synthetic independent review report\n")
            errors, result = fixture.validator.validate(self.root, self.root / f".github/skills/{kind}/policy/{kind}-policy.yaml", self.root / f".github/skills/{kind}/criteria", report_path, folder,
                self.root / "reports/unit-test/validation-result.json", self.root / "reports/integration-test/validation-result.json")
            self.assertEqual([], errors)
            self.assertEqual(design.digest(report_path), result["report_sha256"])
            support.write(self.root, f"reports/{kind}/validation-result.json", result)
        self.cli("traceability-audit", "trace_check", "--scope", "ARCHITECTURE")
        self.cli("traceability-audit", "trace_check", "--scope", "ARCHITECTURE", "--no-write")

    def integration_fixture(self, complete=True):
        support.gate(self.root)
        self.plan = {"run_id": "RUN-SDD", "workflow_profile": profile.SPEC, "cases": []}
        for identifier in ("AI-IT-001", "AI-IT-002"):
            self.plan["cases"].append({"case_id": identifier, "title": "注文APIとDBの連携", "origin": "AI_GENERATED", "generation_stage": "INITIAL",
                "requirement_id": "FR-001", "related_adr": None, "related_design_ids": ["IF-001"], "integration_point": "API -> DB", "test_category": "API", "criterion": "api", "coverage_key": "COV-001",
                "execution_conditions": ["隔離DBが起動済み", "有効な入力"], "steps": "注文を登録してDBを確認", "expected_result": "注文が登録される", "execution_type": "AUTOMATABLE"})
        self.evidence = {"run_id": "RUN-SDD", "workflow_profile": profile.SPEC, "execution_round": 1,
            "case_results": [{"case_id": case["case_id"], "origin": "AI_GENERATED", "generation_stage": "INITIAL", "related_adr": None, "result": result} for case, result in zip(self.plan["cases"], ("PASS", "FAIL"))]}
        self.save_integration()
        snapshots.capture(self.reports, "RUN-SDD", "start", self.plan_path, self.evidence_path, self.root)
        if not complete:
            return
        self.evidence["execution_round"] = 2
        for result in self.evidence["case_results"]: result["result"] = "PASS"
        self.evidence["traceability"] = [{"case_id": case["case_id"], "origin": "AI_GENERATED", "requirement_id": "FR-001", "related_adr": None, "related_design_ids": ["IF-001"], "integration_point": "API -> DB", "result": "PASS"} for case in self.plan["cases"]]
        self.evidence["criteria_coverage"] = [{"criterion": criterion, "applicable": criterion == "api", "result": "PASS" if criterion == "api" else "NOT_APPLICABLE", "reason": "Synthetic API fixture only"} for criterion in integration.discover_criteria(self.root / ".github/skills/integration-test/criteria", "*.criterion.md")]
        self.save_integration()
        snapshots.capture(self.reports, "RUN-SDD", "completion", self.plan_path, self.evidence_path, self.root)
        policy = integration.read_yaml(self.root / ".github/skills/integration-test/policy/integration-test-policy.yaml")
        for name in policy["reports"]["required"]:
            if not (self.reports / name).exists(): support.write(self.root, "reports/integration-test/" + name, "{}\n")
        support.write(self.root, "reports/integration-test/coverage-gap-report.json", {"required_coverage": [{"coverage_id": "RC-001", "coverage_key": "COV-001", "requirement_id": "FR-001", "integration_point": "API -> DB", "test_category": "API", "criterion": "api", "expected_behavior": "注文登録"}],
            "initial_metrics": {"required": 1, "common": 0, "ai_only": 1, "external_only": 0, "missing": 0, "ai_initial_coverage_rate": 100, "external_coverage_rate": None, "combined_initial_coverage_rate": 100}, "final_metrics": {"covered": 1, "missing": 0, "final_coverage_rate": 100}, "gaps": []})
        support.write(self.root, "reports/integration-test/case-comparison.json", {"items": [{"coverage_key": "COV-001", "classification": "AI_ONLY"}], "summary": {"common": 0, "ai_only": 1, "external_only": 0, "missing": 0}})
        support.write(self.root, "reports/integration-test/error-report.json", {"errors": [], "summary": {"total_errors": 0}})
        support.write(self.root, "reports/integration-test/junit.xml", '<testsuite><testcase name="AI-IT-001"/><testcase name="AI-IT-002"/></testsuite>')

    def save_integration(self):
        support.write(self.root, "reports/integration-test/integration-test-plan.json", self.plan)
        support.write(self.root, "reports/integration-test/integration-test-evidence.json", self.evidence)

    def test_real_quality_security_trace_results_can_issue_design_gate(self):
        self.real_design_assurance()
        self.assertEqual([], design.write_gate(self.root))
        self.cli("architecture", "validate_design", "--check-gate")
        self.assertTrue((self.root / "reports/traceability/design-index.csv").exists())
        self.assertFalse((self.root / "reports/traceability/addr-index.csv").exists())

    def test_quality_architecture_scope_requires_real_design_baseline_hash(self):
        report = qfixture.base_report("ARCHITECTURE")
        report["workflow_profile"] = profile.SPEC
        self.assertTrue(profile.report_errors(self.root, report, "quality-review"))

    def test_excluded_addr_scope_and_route_are_rejected(self):
        self.assertTrue(profile.report_errors(self.root, {"workflow_profile": profile.SPEC, "audit_scope": "ADDR", "recommended_route": "ADDR"}, "quality-review"))

    def test_first_and_final_pass_rates_and_design_refs_are_preserved(self):
        self.integration_fixture()
        index = design.read(self.root, "reports/integration-test/" + snapshots.INDEX_NAME)
        self.assertEqual(profile.SPEC, index["workflow_profile"])
        self.assertEqual(50, index["comparison"]["first_execution_pass_rate"])
        self.assertEqual(100, index["comparison"]["completion_pass_rate"])
        initial = snapshots.read_object(self.reports / index["start"]["path"])
        self.assertEqual(["IF-001"], initial["items"][0]["related_design_ids"])
        self.assertEqual([], snapshots.validate_snapshots(self.reports, self.plan, self.evidence, self.plan_path, self.evidence_path, self.root))

    def test_integration_validator_cli_passes_without_addr_or_manual_input(self):
        self.integration_fixture()
        self.cli("integration-test", "validate_integration_test")
        result = design.read(self.root, "reports/integration-test/validation-result.json")
        self.assertEqual(profile.SPEC, result["workflow_profile"])
        self.assertFalse((self.root / "docs/addr").exists())

    def test_unknown_case_design_id_fails(self):
        self.integration_fixture(False)
        self.plan["cases"][0]["related_design_ids"] = ["DES-999"]
        self.assertTrue(profile.integration_errors(self.root, self.plan, self.evidence))

    def test_task_plan_is_not_a_case_design_target(self):
        self.integration_fixture(False)
        self.plan["cases"][0]["related_design_ids"] = ["DES-011"]
        self.assertTrue(profile.integration_errors(self.root, self.plan, self.evidence))

    def test_case_related_adr_cannot_be_non_null(self):
        self.integration_fixture(False)
        self.plan["cases"][0]["related_adr"] = "ADDR-001"
        self.assertTrue(any("related_adr must be null" in error for error in profile.integration_errors(self.root, self.plan, self.evidence)))

    def test_evidence_design_refs_must_match_the_plan(self):
        self.integration_fixture()
        self.evidence["traceability"][0]["related_design_ids"] = ["DES-001"]
        self.assertTrue(profile.integration_errors(self.root, self.plan, self.evidence))

    def test_snapshot_cli_identifies_sdd_profile(self):
        self.integration_fixture(False)
        self.cli("integration-test", "integration_test_snapshots", "--run-id", "RUN-SDD", "--phase", "start")

    def test_measurement_starts_at_design_and_marks_only_addr_excluded(self):
        recorder.append(self.root, "RUN-SDD", "start", "RUN_STARTED", {"condition_id": "SDD", "phase": "ARCHITECTURE"})
        recorder.append(self.root, "RUN-SDD", "design-end", "PHASE_ENDED", {"phase": "ARCHITECTURE", "result": "PASS"})
        recorder.append(self.root, "RUN-SDD", "int-start", "PHASE_ENTERED", {"phase": "INTEGRATION_TEST", "previous_result": "PASS"})
        recorder.append(self.root, "RUN-SDD", "int-end", "PHASE_ENDED", {"phase": "INTEGRATION_TEST", "result": "PASS"})
        result = recorder.summary(self.root, "RUN-SDD")
        self.assertEqual("ARCHITECTURE", result["time_window"]["start_phase"])
        self.assertEqual("EXCLUDED_BY_PROFILE", result["phase_times"]["ADDR"]["status"])
        self.assertIsNone(result["phase_times"]["ADDR"]["seconds"])
        self.assertEqual("MEASURED", result["phase_times"]["ARCHITECTURE"]["status"])

    def test_recorder_cannot_dispatch_addr(self):
        recorder.append(self.root, "RUN-SDD", "start", "RUN_STARTED", {})
        with self.assertRaises(ValueError):
            recorder.append(self.root, "RUN-SDD", "addr", "PHASE_ENTERED", {"phase": "ADDR", "previous_result": "PASS"})

    def test_recorder_cannot_relabel_sdd_as_c0(self):
        with self.assertRaises(ValueError):
            recorder.append(self.root, "RUN-SDD", "start", "RUN_STARTED", {"condition_id": "C0"})

    def test_loop_keeps_architecture_checks_and_excludes_addr(self):
        policy = loop.policy(self.root)
        self.assertIn("architecture_gate", policy["required_checks"]["ARCHITECTURE"])
        self.assertNotIn("ADDR", policy["required_checks"])
        with self.assertRaises(ValueError):
            loop.phase_decision(self.root, "ADDR", {})

    def test_design_change_invalidates_saved_phase_transition(self):
        checks = {}
        for index, key in enumerate(loop.policy(self.root)["required_checks"]["ARCHITECTURE"]):
            relative = f"reports/loop-control/check-{index}.json"
            support.write(self.root, relative, {"status": "PASS", "audit_scope": "ARCHITECTURE", "errors": []})
            checks[key] = relative
        self.assertEqual("PASS", loop.phase_decision(self.root, "ARCHITECTURE", checks)["status"])
        with (self.root / "docs/architecture/component-design.md").open("a", encoding="utf-8") as stream: stream.write("\n変更\n")
        with self.assertRaises(ValueError): loop.verify_transition(self.root, "ARCHITECTURE")

    def test_parent_and_active_entries_have_no_addr_and_keep_design(self):
        import yaml
        root = support.SOURCE
        text = (root / ".github/agents/sdlc-orchestrator.agent.md").read_text(encoding="utf-8")
        front = yaml.safe_load(text.split("---", 2)[1])
        self.assertIn("Architecture", front["agents"])
        self.assertNotIn("ADDR", front["agents"])
        self.assertFalse((root / ".github/agents/addr.agent.md").exists())
        self.assertFalse((root / ".github/skills/addr/SKILL.md").exists())
        self.assertIn("--phase ARCHITECTURE", text)

    def test_unit_validator_cli_preserves_sdd_profile_and_thresholds(self):
        sys.path.insert(0, str(support.SOURCE / ".github/skills/unit-test/scripts"))
        import test_validate_unit_test as unit_fixture
        paths = unit_fixture.EndToEndValidationTest()._create_valid_repository(self.root)
        self.cli("unit-test", "validate_unit_test", "--policy", str(paths["policy"]), "--criteria-dir", str(paths["criteria"]),
            "--junit", str(paths["junit"]), "--coverage", str(paths["coverage"]), "--evidence", str(paths["evidence"]))
        result = design.read(self.root, "reports/unit-test/validation-result.json")
        self.assertEqual(profile.SPEC, result["workflow_profile"])
        self.assertEqual("PASS", result["status"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
