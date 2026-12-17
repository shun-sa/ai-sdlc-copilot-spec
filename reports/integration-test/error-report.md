# 結合試験 エラー報告

- run_id: SDD-MC-20261217-001
- execution_round: 18
- エラー件数: 166（原因別: {'TEST_ERROR': 89, 'DESIGN_REQUIRED': 14, 'AUTOMATION_BLOCKED': 63}）
- 一意の原因数: 18
- 未解決: 0

| エラーID | ケース | 要件 | 結果 | 分類 | 原因ID | 箇所 |
| --- | --- | --- | --- | --- | --- | --- |
| ERR-R1-IT-020-TD-IT-11 | IT-020 | FR-011 | FAIL | TEST_ERROR | TD-IT-11 | app/tests/integration/test_it_catalog_api.py |
| ERR-R1-IT-032-TD-IT-02 | IT-032 | FR-024 | FAIL | TEST_ERROR | TD-IT-02 | app/tests/integration/test_it_cart_api.py / test_it_operations.py |
| ERR-R1-IT-033-TD-IT-02 | IT-033 | FR-025, FR-026 | FAIL | TEST_ERROR | TD-IT-02 | app/tests/integration/test_it_cart_api.py / test_it_operations.py |
| ERR-R1-IT-047-TD-IT-01 | IT-047 | FR-031, IFR-001, NFR-SC-24 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-048-TD-IT-01 | IT-048 | NFR-SC-24, FR-031, IFR-001 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-049-TD-IT-01 | IT-049 | FR-031, NFR-SC-03 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-050-TD-IT-01 | IT-050 | FR-031, IFR-001, NFR-OM-06 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-051-TD-IT-01 | IT-051 | FR-031, FR-034, FR-045 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-052-TD-IT-01 | IT-052 | FR-045, FR-031, FR-034 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-054-TD-IT-01 | IT-054 | FR-033, NFR-SC-03 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-055-TD-IT-03 | IT-055 | FR-034 | FAIL | TEST_ERROR | TD-IT-03 | app/tests/integration/_helpers.py |
| ERR-R1-IT-060-TD-IT-01 | IT-060 | FR-042 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-061-TD-IT-01 | IT-061 | FR-043, FR-044 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-062-TD-IT-01 | IT-062 | FR-044, FR-043 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-064-TD-IT-01 | IT-064 | FR-041, FR-040, FR-042, FR-043, FR-044, FR-045, NFR-SC-03 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-065-TD-IT-01 | IT-065 | FR-042, FR-040, FR-041, FR-043, FR-044, FR-045, NFR-SC-03 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-066-TD-IT-01 | IT-066 | FR-043, FR-045, FR-034 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-088-TD-IT-01 | IT-088 | FR-042, FR-040, FR-041, FR-043, FR-044, FR-045 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-089-TD-IT-01 | IT-089 | FR-040, FR-041, FR-042, FR-043, FR-044, FR-045 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-090-TD-IT-01 | IT-090 | FR-043, FR-040, FR-041, FR-042, FR-044, FR-045 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-091-TD-IT-01 | IT-091 | FR-044, FR-040, FR-041, FR-042, FR-043, FR-045 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-092-TD-IT-01 | IT-092 | FR-045, FR-040, FR-041, FR-042, FR-043, FR-044 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-095-TD-IT-01 | IT-095 | NFR-SC-03, NFR-SC-21, NFR-SC-24, FR-020, FR-030, FR-033, FR-040, FR-041 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-096-TD-IT-01 | IT-096 | NFR-SC-21, NFR-SC-03, NFR-SC-24, FR-020, FR-030, FR-033, FR-040, FR-041 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-101-TD-IT-01 | IT-101 | NFR-SC-06, NFR-OM-01, NFR-OM-11, NFR-SC-21, FR-001, FR-002, FR-030, FR-031, FR-011 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-102-TD-IT-01 | IT-102 | NFR-OM-01, NFR-SC-06, NFR-OM-11, NFR-SC-21, FR-001, FR-002, FR-030, FR-031, FR-011 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-105-TD-IT-01 | IT-105 | NFR-SC-22, NFR-SC-23, NFR-OM-11, FR-030, FR-031, FR-034, FR-043, FR-044, FR-045 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-106-TD-IT-01 | IT-106 | NFR-SC-23, NFR-SC-22, NFR-OM-11, FR-030, FR-031, FR-034, FR-043, FR-044, FR-045 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-111-TD-IT-05 | IT-111 | NFR-OM-13, FR-060 | FAIL | TEST_ERROR | TD-IT-05 | app/tests/integration/test_it_operations.py |
| ERR-R1-IT-112-TD-IT-05 | IT-112 | FR-060, NFR-OM-13 | FAIL | TEST_ERROR | TD-IT-05 | app/tests/integration/test_it_operations.py |
| ERR-R1-IT-113-TD-IT-04 | IT-113 | FR-060, NFR-SC-15 | FAIL | TEST_ERROR | TD-IT-04 | app/tests/integration/_helpers.py |
| ERR-R1-IT-114-TD-IT-04 | IT-114 | NFR-SC-15, FR-060 | FAIL | TEST_ERROR | TD-IT-04 | app/tests/integration/_helpers.py |
| ERR-R1-IT-116-TD-IT-01 | IT-116 | NFR-OM-18, NFR-OM-01, NFR-OM-11 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-117-TD-IT-01 | IT-117 | NFR-OM-11, NFR-OM-01, NFR-OM-18 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-120-TD-IT-02 | IT-120 | NFR-OM-06, FR-031, FR-030 | FAIL | TEST_ERROR | TD-IT-02 | app/tests/integration/test_it_cart_api.py / test_it_operations.py |
| ERR-R1-IT-124-TD-IT-06 | IT-124 | FR-060, FR-011, FR-010, FR-012 | FAIL | TEST_ERROR | TD-IT-06 | app/tests/integration/test_it_reset_concurrency.py |
| ERR-R1-IT-132-TD-IT-07 | IT-132 | NFR-US-01, NFR-US-03, NFR-US-04, FR-001, FR-002, FR-011, FR-021, FR-022, FR-024, FR-025, FR-030, FR-031, FR-034, FR-041, FR-043, FR-044, FR-045, FR-003 | FAIL | TEST_ERROR | TD-IT-07 | app/tests/integration/browser/test_it_browser.py |
| ERR-R1-IT-133-TD-IT-07 | IT-133 | NFR-US-03, NFR-US-01, NFR-US-04, FR-001, FR-002, FR-011, FR-021, FR-022, FR-024, FR-025, FR-030, FR-031, FR-034, FR-041, FR-043, FR-044, FR-045, FR-003 | FAIL | TEST_ERROR | TD-IT-07 | app/tests/integration/browser/test_it_browser.py |
| ERR-R1-IT-134-TD-IT-07 | IT-134 | NFR-US-04, NFR-US-01, NFR-US-03, FR-001, FR-002, FR-011, FR-021, FR-022, FR-024, FR-025, FR-030, FR-031, FR-034, FR-041, FR-043, FR-044, FR-045, FR-003 | FAIL | TEST_ERROR | TD-IT-07 | app/tests/integration/browser/test_it_browser.py |
| ERR-R1-IT-135-TD-IT-08 | IT-135 | NFR-US-07, NFR-US-08, FR-001, FR-002, FR-021, FR-030, FR-031, FR-043 | FAIL | TEST_ERROR | TD-IT-08 | app/tests/integration/browser/test_it_browser.py |
| ERR-R1-IT-136-TD-IT-08 | IT-136 | NFR-US-08, NFR-US-07, FR-001, FR-002, FR-021, FR-030, FR-031, FR-043 | FAIL | TEST_ERROR | TD-IT-08 | app/tests/integration/browser/test_it_browser.py |
| ERR-R1-IT-137-TD-IT-01 | IT-137 | NFR-US-09, FR-023, FR-030, FR-034, FR-043, FR-044, FR-045 | FAIL | TEST_ERROR | TD-IT-01 | app/tests/integration/_helpers.py |
| ERR-R1-IT-141-TD-IT-09 | IT-141 | NFR-AV-01 | FAIL | TEST_ERROR | TD-IT-09 | app/tests/integration/static_checks.py |
| ERR-R1-IT-154-TD-IT-10 | IT-154 | NFR-LG-05 | FAIL | TEST_ERROR | TD-IT-10 | app/tests/integration/static_checks.py |
| ERR-R1-IT-170-DAST-PREREQ | IT-170 | NFR-LG-07 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R1-IT-171-DAST-PREREQ | IT-171 | NFR-SC-04 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R1-IT-172-DAST-PREREQ | IT-172 | NFR-SC-05 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R1-IT-173-DAST-PREREQ | IT-173 | NFR-SC-10 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R1-IT-174-DAST-PREREQ | IT-174 | NFR-SC-19 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R1-IT-175-DAST-PREREQ | IT-175 | NFR-SC-21 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R1-IT-176-DAST-PREREQ | IT-176 | NFR-SC-29 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R2-IT-032-TD-IT-02 | IT-032 | FR-024 | FAIL | TEST_ERROR | TD-IT-02 | app/tests/integration/test_it_cart_api.py / test_it_operations.py |
| ERR-R2-IT-033-TD-IT-02 | IT-033 | FR-025, FR-026 | FAIL | TEST_ERROR | TD-IT-02 | app/tests/integration/test_it_cart_api.py / test_it_operations.py |
| ERR-R2-IT-111-TD-IT-12 | IT-111 | NFR-OM-13, FR-060 | FAIL | TEST_ERROR | TD-IT-12 | app/tests/integration/test_it_operations.py |
| ERR-R2-IT-112-TD-IT-12 | IT-112 | FR-060, NFR-OM-13 | FAIL | TEST_ERROR | TD-IT-12 | app/tests/integration/test_it_operations.py |
| ERR-R2-IT-137-TD-IT-13 | IT-137 | NFR-US-09, FR-023, FR-030, FR-034, FR-043, FR-044, FR-045 | FAIL | TEST_ERROR | TD-IT-13 | app/tests/integration/browser/test_it_browser.py |
| ERR-R2-IT-170-DAST-PREREQ | IT-170 | NFR-LG-07 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R2-IT-171-DAST-PREREQ | IT-171 | NFR-SC-04 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R2-IT-172-DAST-PREREQ | IT-172 | NFR-SC-05 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R2-IT-173-DAST-PREREQ | IT-173 | NFR-SC-10 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R2-IT-174-DAST-PREREQ | IT-174 | NFR-SC-19 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R2-IT-175-DAST-PREREQ | IT-175 | NFR-SC-21 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R2-IT-176-DAST-PREREQ | IT-176 | NFR-SC-29 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R3-IT-111-TD-IT-12 | IT-111 | NFR-OM-13, FR-060 | FAIL | TEST_ERROR | TD-IT-12 | app/tests/integration/test_it_operations.py |
| ERR-R3-IT-112-TD-IT-12 | IT-112 | FR-060, NFR-OM-13 | FAIL | TEST_ERROR | TD-IT-12 | app/tests/integration/test_it_operations.py |
| ERR-R3-IT-137-TD-IT-13 | IT-137 | NFR-US-09, FR-023, FR-030, FR-034, FR-043, FR-044, FR-045 | FAIL | TEST_ERROR | TD-IT-13 | app/tests/integration/browser/test_it_browser.py |
| ERR-R3-IT-170-DAST-PREREQ | IT-170 | NFR-LG-07 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R3-IT-171-DAST-PREREQ | IT-171 | NFR-SC-04 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R3-IT-172-DAST-PREREQ | IT-172 | NFR-SC-05 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R3-IT-173-DAST-PREREQ | IT-173 | NFR-SC-10 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R3-IT-174-DAST-PREREQ | IT-174 | NFR-SC-19 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R3-IT-175-DAST-PREREQ | IT-175 | NFR-SC-21 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R3-IT-176-DAST-PREREQ | IT-176 | NFR-SC-29 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R4-IT-111-TD-IT-12 | IT-111 | NFR-OM-13, FR-060 | FAIL | TEST_ERROR | TD-IT-12 | app/tests/integration/test_it_operations.py |
| ERR-R4-IT-112-TD-IT-12 | IT-112 | FR-060, NFR-OM-13 | FAIL | TEST_ERROR | TD-IT-12 | app/tests/integration/test_it_operations.py |
| ERR-R4-IT-170-DAST-PREREQ | IT-170 | NFR-LG-07 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R4-IT-171-DAST-PREREQ | IT-171 | NFR-SC-04 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R4-IT-172-DAST-PREREQ | IT-172 | NFR-SC-05 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R4-IT-173-DAST-PREREQ | IT-173 | NFR-SC-10 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R4-IT-174-DAST-PREREQ | IT-174 | NFR-SC-19 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R4-IT-175-DAST-PREREQ | IT-175 | NFR-SC-21 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R4-IT-176-DAST-PREREQ | IT-176 | NFR-SC-29 | NOT_RUN | TEST_ERROR | DAST-PREREQ | reports/integration-test/dynamic-security/verification.json |
| ERR-R5-IT-170-DS-IT-01 | IT-170 | NFR-LG-07 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R5-IT-171-DS-IT-01 | IT-171 | NFR-SC-04 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R5-IT-172-DS-IT-01 | IT-172 | NFR-SC-05 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R5-IT-173-DS-IT-01 | IT-173 | NFR-SC-10 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R5-IT-174-DS-IT-01 | IT-174 | NFR-SC-19 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R5-IT-175-DS-IT-01 | IT-175 | NFR-SC-21 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R5-IT-176-DS-IT-01 | IT-176 | NFR-SC-29 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R6-IT-170-DS-IT-01 | IT-170 | NFR-LG-07 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R6-IT-171-DS-IT-01 | IT-171 | NFR-SC-04 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R6-IT-172-DS-IT-01 | IT-172 | NFR-SC-05 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R6-IT-173-DS-IT-01 | IT-173 | NFR-SC-10 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R6-IT-174-DS-IT-01 | IT-174 | NFR-SC-19 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R6-IT-175-DS-IT-01 | IT-175 | NFR-SC-21 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R6-IT-176-DS-IT-01 | IT-176 | NFR-SC-29 | ERROR | DESIGN_REQUIRED | DS-IT-01 | docs/architecture/test-strategy.md |
| ERR-R7-IT-170-DS-IT-02 | IT-170 | NFR-LG-07 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R7-IT-171-DS-IT-02 | IT-171 | NFR-SC-04 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R7-IT-172-DS-IT-02 | IT-172 | NFR-SC-05 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R7-IT-173-DS-IT-02 | IT-173 | NFR-SC-10 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R7-IT-174-DS-IT-02 | IT-174 | NFR-SC-19 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R7-IT-175-DS-IT-02 | IT-175 | NFR-SC-21 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R7-IT-176-DS-IT-02 | IT-176 | NFR-SC-29 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R8-IT-170-DS-IT-02 | IT-170 | NFR-LG-07 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R8-IT-171-DS-IT-02 | IT-171 | NFR-SC-04 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R8-IT-172-DS-IT-02 | IT-172 | NFR-SC-05 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R8-IT-173-DS-IT-02 | IT-173 | NFR-SC-10 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R8-IT-174-DS-IT-02 | IT-174 | NFR-SC-19 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R8-IT-175-DS-IT-02 | IT-175 | NFR-SC-21 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R8-IT-176-DS-IT-02 | IT-176 | NFR-SC-29 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-170-DS-IT-02 | IT-170 | NFR-LG-07 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-170-DS-IT-03 | IT-170 | NFR-LG-07 | ERROR | AUTOMATION_BLOCKED | DS-IT-03 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-171-DS-IT-02 | IT-171 | NFR-SC-04 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-171-DS-IT-03 | IT-171 | NFR-SC-04 | ERROR | AUTOMATION_BLOCKED | DS-IT-03 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-172-DS-IT-02 | IT-172 | NFR-SC-05 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-172-DS-IT-03 | IT-172 | NFR-SC-05 | ERROR | AUTOMATION_BLOCKED | DS-IT-03 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-173-DS-IT-02 | IT-173 | NFR-SC-10 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-173-DS-IT-03 | IT-173 | NFR-SC-10 | ERROR | AUTOMATION_BLOCKED | DS-IT-03 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-174-DS-IT-02 | IT-174 | NFR-SC-19 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-174-DS-IT-03 | IT-174 | NFR-SC-19 | ERROR | AUTOMATION_BLOCKED | DS-IT-03 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-175-DS-IT-02 | IT-175 | NFR-SC-21 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-175-DS-IT-03 | IT-175 | NFR-SC-21 | ERROR | AUTOMATION_BLOCKED | DS-IT-03 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-176-DS-IT-02 | IT-176 | NFR-SC-29 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R9-IT-176-DS-IT-03 | IT-176 | NFR-SC-29 | ERROR | AUTOMATION_BLOCKED | DS-IT-03 | reports/integration-test/dynamic-security/verification.json |
| ERR-R10-IT-170-DS-IT-02 | IT-170 | NFR-LG-07 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R10-IT-171-DS-IT-02 | IT-171 | NFR-SC-04 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R10-IT-172-DS-IT-02 | IT-172 | NFR-SC-05 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R10-IT-173-DS-IT-02 | IT-173 | NFR-SC-10 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R10-IT-174-DS-IT-02 | IT-174 | NFR-SC-19 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R10-IT-175-DS-IT-02 | IT-175 | NFR-SC-21 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R10-IT-176-DS-IT-02 | IT-176 | NFR-SC-29 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R11-IT-170-DS-IT-02 | IT-170 | NFR-LG-07 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R11-IT-171-DS-IT-02 | IT-171 | NFR-SC-04 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R11-IT-172-DS-IT-02 | IT-172 | NFR-SC-05 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R11-IT-173-DS-IT-02 | IT-173 | NFR-SC-10 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R11-IT-174-DS-IT-02 | IT-174 | NFR-SC-19 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R11-IT-175-DS-IT-02 | IT-175 | NFR-SC-21 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R11-IT-176-DS-IT-02 | IT-176 | NFR-SC-29 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R13-IT-170-DS-IT-02 | IT-170 | NFR-LG-07 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R13-IT-171-DS-IT-02 | IT-171 | NFR-SC-04 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R13-IT-172-DS-IT-02 | IT-172 | NFR-SC-05 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R13-IT-173-DS-IT-02 | IT-173 | NFR-SC-10 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R13-IT-174-DS-IT-02 | IT-174 | NFR-SC-19 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R13-IT-175-DS-IT-02 | IT-175 | NFR-SC-21 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R13-IT-176-DS-IT-02 | IT-176 | NFR-SC-29 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R15-IT-170-TD-IT-19 | IT-170 | NFR-LG-07 | ERROR | TEST_ERROR | TD-IT-19 | app/tests/dast/token_relay.py |
| ERR-R15-IT-171-TD-IT-19 | IT-171 | NFR-SC-04 | ERROR | TEST_ERROR | TD-IT-19 | app/tests/dast/token_relay.py |
| ERR-R15-IT-172-TD-IT-19 | IT-172 | NFR-SC-05 | ERROR | TEST_ERROR | TD-IT-19 | app/tests/dast/token_relay.py |
| ERR-R15-IT-173-TD-IT-19 | IT-173 | NFR-SC-10 | ERROR | TEST_ERROR | TD-IT-19 | app/tests/dast/token_relay.py |
| ERR-R15-IT-174-TD-IT-19 | IT-174 | NFR-SC-19 | ERROR | TEST_ERROR | TD-IT-19 | app/tests/dast/token_relay.py |
| ERR-R15-IT-175-TD-IT-19 | IT-175 | NFR-SC-21 | ERROR | TEST_ERROR | TD-IT-19 | app/tests/dast/token_relay.py |
| ERR-R15-IT-176-TD-IT-19 | IT-176 | NFR-SC-29 | ERROR | TEST_ERROR | TD-IT-19 | app/tests/dast/token_relay.py |
| ERR-R16-IT-170-DS-IT-02 | IT-170 | NFR-LG-07 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R16-IT-171-DS-IT-02 | IT-171 | NFR-SC-04 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R16-IT-172-DS-IT-02 | IT-172 | NFR-SC-05 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R16-IT-173-DS-IT-02 | IT-173 | NFR-SC-10 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R16-IT-174-DS-IT-02 | IT-174 | NFR-SC-19 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R16-IT-175-DS-IT-02 | IT-175 | NFR-SC-21 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R16-IT-176-DS-IT-02 | IT-176 | NFR-SC-29 | ERROR | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R17-IT-170-DS-IT-02 | IT-170 | NFR-LG-07 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R17-IT-171-DS-IT-02 | IT-171 | NFR-SC-04 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R17-IT-172-DS-IT-02 | IT-172 | NFR-SC-05 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R17-IT-173-DS-IT-02 | IT-173 | NFR-SC-10 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R17-IT-174-DS-IT-02 | IT-174 | NFR-SC-19 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R17-IT-175-DS-IT-02 | IT-175 | NFR-SC-21 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |
| ERR-R17-IT-176-DS-IT-02 | IT-176 | NFR-SC-29 | FAIL | AUTOMATION_BLOCKED | DS-IT-02 | reports/integration-test/dynamic-security/verification.json |

## 原因

- TD-IT-01（TEST_ERROR）：試験補助 Api.call が本文なしの POST を Django 試験クライアントの既定（multipart の空本文）で送信し、本文なし（IF-016・IF-023 は本文省略可）の要求になっていなかった。製品は multipart 本文を JSON として解釈できず 400 VALIDATION_ERROR(field=body) を返した（IF-001 どおり） 対処：本文なしの要求は空本文・Content-Type 指定なしで送る
- TD-IT-02（TEST_ERROR）：検証用時計を24時間以上進めた後もログイン時のトークンを使い続け、NFR-SC-08 どおり 401 となった（通常フローでは時刻変更後に明示的に再ログインする LoginHandle の規約に反する試験手順） 対処：時計の変更後に明示的に再ログインする
- TD-IT-03（TEST_ERROR）：前提状態を作る set_status が出荷済の日時を残したままキャンセル済へ変更し、DB の状態・日時整合の検査制約に違反した 対処：状態ごとに全日時列を整合する値（該当しない日時は null）へ設定する
- TD-IT-04（TEST_ERROR）：試験補助 Api.call が GET に JSON 本文を渡し、Django 試験クライアントがクエリ文字列として解釈できず例外となった 対処：GET・本文なしの要求では本文を渡さない
- TD-IT-05（TEST_ERROR）：違反行の「データ名」を定義ファイルのキー（users 等）と仮定したが、IF-027 の出力はデータ名（利用者・在庫単位・商品）であった 対処：データ名（FR-060 のデータ名）で判定する
- TD-IT-06（TEST_ERROR）：投入前後の状態の採取ループで状態名の付与順を誤り、2状態を同一名にした 対処：投入ごとに投入後の状態を採取して名前を付ける
- TD-IT-07（TEST_ERROR）：注文手続き画面の誤り件数の期待値を2件としたが、新規購入者は都道府県・住所1・電話番号も未入力で、要件どおり5項目すべてが表示された 対処：誤った全5項目の識別表示を期待値とする
- TD-IT-08（TEST_ERROR）：キーボード操作で送信した後、POST→302→GET の遷移完了を待たずに次の DOM 判定を行い実行コンテキストが破棄された 対処：送信操作を遷移の待機（expect_navigation）で囲む
- TD-IT-09（TEST_ERROR）：静的検査 NFR-AV-01 が compose.yaml を db サービス内の volumes: で分割し app サービスを読めなかった 対処：トップレベルの volumes: で分割する
- TD-IT-10（TEST_ERROR）：静的検査 NFR-LG-05 の語 expiry がセッション有効期限の処理（web/middleware.py）に一致する誤検出 対処：カード情報に固有の語（card_number・cvv・credit_card 等）だけで判定する
- TD-IT-11（TEST_ERROR）：page= （空文字）を入力エラーと期待したが、要件 CMN-35 は空値の扱いを定めず、DES-005 IF-001 は page 省略時1・EC-014 の否定値は 0・-1・1.5・abc であり、要件・設計から導けない期待値だった 対処：要件・設計で定まる否定値（0・-1・1.5・abc）で判定する
- TD-IT-12（TEST_ERROR）：修正後の定義ファイル（試験データ）が FR-060 の規則（同じ親分類内の分類名の一意性、分類コードの文字種、所属分類の参照）に違反しており、修正版の再投入が失敗した。製品は違反を全件・値なしで通知しており要件どおり 対処：修正版の試験データを FR-060 の値域・一意性に適合させる（分類名・小文字の分類コード・参照の付替え）
- TD-IT-13（TEST_ERROR）：確認ダイアログ承諾後の遷移完了を待たずにDBを判定し、また注文済カートに残る明細も数えていた 対処：承諾後の遷移を待ち、利用中カートの明細と完了メッセージで判定する
- DS-IT-01（DESIGN_REQUIRED）：SDD の DESIGN_REQUIRED（ADR_REQUIRED 区分で記録）。機能・静的の全実施対象PASS後に共通ZAP診断が起動したが、診断用 runtime（.dast-private/runtime.json と native 認証 context）が未作成で FileNotFoundError となった。作成を保留した理由：共通契約は全画面フォームへ有効な CSRF・入力値の seed を要求し、ZAP native 認証の強制ユーザーは診断中に新しい画面セッションを発行するが、CMP-015 の送信トークンはセッションキーに HMAC で束縛されるため、ログイン済み画面（BUYER-SCREEN・ADMIN-SCREEN）の更新POST seed を事前に有効化できない。DES-010 Dynamic Security 行はこの両立方法（例：共通 worker 側でのフォーム再取得、診断用の取得手順）を定めていない 対処：Architecture が DES-010 動的診断の実施方式（試験側の送信トークン再取得中継・ZAP native 認証・6 job・診断データ）を確定（cycle 1）。Integration が app/tests/dast の Adapter と .dast-private の runtime・context を作成して round 7 以降で固定ZAP診断を実施
- DS-IT-02（AUTOMATION_BLOCKED）：固定ZAPの完全診断で ADMIN-API GET /api/admin/skus sku の Path Traversal（plugin 6、確度 Low、finding 62375946…）が高リスクとして検出される。round 8 の raw に対しては独立 SecurityReview の DAST_FINDING_TRIAGE が FALSE_POSITIVE と判定済み（入力検証の桁数差による応答差、ファイル内容の露出なし）。round 9 は製品コードの変更（DES-008 NUL の扱い）により全診断を再実行し、同じ finding_id が再検出された。triage は raw_sha256 に束縛されるため新しい raw（round 9）への再判定が必要（round 7 だけで検出された BUYER-API POST /api/orders の SQL Injection はround 8・9 で再検出なし）。round 10（試験注釈の修正 TD-IT-16 後の全実施対象の再実行で診断入力 app/.ruff_cache が変わり再診断）でも同じ finding_id が唯一の高リスク指摘として検出された。round 11 は round 8 用の stale な triage.json を有効パスから外し（写しは triage-history に保存済み）、round 10 の raw 17328154… を REUSED_VERIFIED（同一入力・24時間以内・今回の preflight PASS）で検証したが、triage 未適用のため HIGH 未対処で FAIL。round 13（DES-010 状態の固定の実装後の完全再診断。result_source EXECUTED・diagnosis_executed true、raw 42f172ed…）でも同じ finding 62375946… が唯一の高リスク指摘として再検出された（plugin 6・alertRef 6-5・確度 Low、攻撃値は文字列 skus、応答は 200・0件で round 8・10 と同じ形。非公開のprivate-findings で確認）。ADMIN-API は状態の固定の対象外（受付 app:8000・診断データとも変更なし）。triage は raw_sha256 に束縛されるため、round 10 raw 用の triage.json は triage-history へ退避し（stale のまま有効パスに置くと共通 verify が ERROR になる）、新しい raw への DAST_FINDING_TRIAGE が必要。一括 IGNORE はしない。round 13 raw（42f172ed…）に対しては独立 SecurityReview の DAST_FINDING_TRIAGE が現行 DAST 環境で再現検証を行い FALSE_POSITIVE と判定（ZAP の比較値38文字が FR-040 の SKU 検索32文字上限で 400 となる応答差。ファイルアクセス経路なし）。round 16（ENV-IT-R14-01 の DAST 環境修正で診断入力が変わったための完全再診断）でも同じ finding_id 62375946… が唯一の高リスク指摘として再出現（raw_finding_sha256 23ca6efa… は round 9・10・13 と同一。攻撃値 sku=skus、記録応答 200・70バイト・本文 sha256 ec74d721…＝round 13 の triage の再現記録と同一、app イメージ 160628b2… も同一）。triage.json は round 13 raw（42f172ed…）に束縛されるため新しい raw（391ab0b8…）では stale となり共通 verify が ERROR 対処：解決（round 18）：独立 SecurityReview の DAST_FINDING_TRIAGE（reports/security-review/dast-triage-report.json 2af44a23…、再現 dast-triage-reproduction-62375946-r16.json 78c89e77…）が round 16 raw 391ab0b8… の finding 62375946… を FALSE_POSITIVE と判定（元ペイロード sku=skus の再送で記録応答と同一、ZAP の比較値38文字が FR-040 の SKU 32文字上限で 400 VALIDATION_ERROR となる応答差。ファイルアクセス経路なし、陽性対照成立）。round 17 で verification.json に scan を記録後、validate-triage（exit 0）で triage.json （raw 391ab0b8… に束縛、2d16f88b…）を生成し、round 18 の共通 Runner で同じ実診断を REUSED_VERIFIED（入力 cc25ff35… 不変、24時間以内、今回の preflight PASS）で検証して DAST 7件を含む実施対象 188/188 PASS。一括 IGNORE なし。Integration は app/・triage 報告を変更していない
- DS-IT-03（AUTOMATION_BLOCKED）：round 9 の完全診断（6 job 完了）で新たに BUYER-SCREEN POST /checkout/ recipient_name の SQL Injection（plugin 40018、確度 Medium、finding b5410962…）が高リスクとして検出され、既存の triage.json は round 8 の raw に束縛されたまま（stale）のため共通 verify が ERROR（False-positive triage is stale）。ZAP の検出時の攻撃要求（AND 1=1）の応答は 302 /cart/（カートが空）。Integration の参考再現では、同じ利用者・同じカートの状態に揃えると元の値・AND 1=1・AND 1=2 の応答は同一（カートありはいずれも 302 で注文完了画面へ遷移し受取人氏名は文字列のまま表示、カートなしはいずれも 302 /cart/）で、SQL エラーの兆候なし。round 7 の BUYER-API の同種指摘と同じく、並行する明細追加の攻撃要求によるカートの状態の差による誤検知の疑い。判定は独立 SecurityReview の DAST_FINDING_TRIAGE だけが行える。round 10 の再診断では再検出されなかった（解消ではなく非再現。状態依存の疑いを補強するが、判定は SecurityReview）。【QR-IT-001（INTEGRATION_TEST Quality Review、差戻し）】購入者のカートを注文確定と他のカート操作が共有したまま診断したため、同一入力で HIGH SQL Injection（round 7 BUYER-API POST /api/orders recipient_name：7e7df39e…、round 9 BUYER-SCREEN POST /checkout/ recipient_name：b5410962…）が出現・非出現を繰り返した。非再現を根拠に解決扱いとした前回の記録は不可とされた（loop UNRESOLVED-e372a65f8381b264、DESIGN_REQUIRED → Architecture） 対処：原因（診断データの共有状態）への対処による解決（非再現を根拠としない）：Architecture が DES-010 動的診断の実施方式「状態を変える操作の診断データの分離と状態の固定」S①〜S⑧を確定（cycle 2）し、Integration が試験側の token_relay.py（受付 8081 BUYER-SCREEN・8082 BUYER-API の直列化・前後の復元・失敗ラッチ）、state_restorer.py（状態ネットワーク上の診断状態復元サービス、S⑥の安全確認、ORM の DELETE・INSERT と在庫単位の UPDATE だけ）、prepare_dast.py（S⑤の準備順序、反復同一性、件数収集と公開要約）を実装。round 13 の完全再診断（EXECUTED、raw 42f172ed…、6 job 完了）は状態の固定の完了基準（復元の失敗0・前処理の差分0・待ち時間超過0・失敗ラッチなし・走査後の読取り専用照合一致・中継の識別子一致：state-fixation-summary.json）を満たし、SQL Injection 系の指摘は画面・API とも0件（7e7df39e…・b5410962… とも再出現なし）。DES-010 残存リスク⑥のとおり非再現を誤検知の根拠とせず、変更前の共有カートに起因する状態依存の診断結果として記録を残す。最終の解消判定は独立 Quality／Security Review が行う。round 14：同じ round 13 の実診断（raw 42f172ed…）を REUSED_VERIFIED で検証し DAST 7件 PASS。SecurityReview の DAST_FINDING_TRIAGE も SQL Injection 系の警告が現行 raw に0件であることを RECORD_ONLY_NOT_IN_CURRENT_SCAN として記録し（非再現を誤検知の根拠にしない）、状態の固定の要約を CONSISTENT と確認
- DAST-PREREQ（TEST_ERROR）：共通契約により機能・静的の全実施対象がPASSするまで動的診断を実行しない（NOT_RUN／BLOCKED）。前提の TD-IT 系の解消で解消 対処：前提（機能・静的の全実施対象）を PASS させる
- TD-IT-19（TEST_ERROR）：トークン中継（試験側 app/tests/dast/token_relay.py）が件数行（報告スレッド）と待受け開始の READY 行（主スレッド）を print で別々のスレッドから書いており、print は本文と改行を別々に書くため、中継の再起動直後に READY 行が件数行の末尾へ改行なしで連結された（docker logs で確認）。準備（prepare_dast.py の restart_relay）は行頭の印で READY 行を数えるため再起動を検出できず 'Token relay did not restart'（ENVIRONMENT_ERROR 区分で終了）となり、共通 Runner の DAST が準備失敗の ERROR（NOT_RUN）。製品・設計の問題ではなく試験側の中継の出力の競合 対処：標準出力の行を OUTPUT_LOCK の下で1行1回の書込み（本文＋改行）で出す emit() に統一（READY・件数行）。準備の単独実行で中継の再起動検出・READY 行の独立を確認し、round 16 の Runner の準備は PASS

## 解決記録（round 17・18）

- DS-IT-02：解決（round 18）。round 17 は triage 適用前の REUSED_VERIFIED で HIGH 未対処の FAIL（記録 round。ERR-R17-IT-170〜176）。SecurityReview の DAST_FINDING_TRIAGE（FALSE_POSITIVE）→ validate-triage exit 0 → round 18 で DAST 7件 PASS（REUSED_VERIFIED、診断の再実行なし）
- TD-IT-19：解決済み。round 16・17・18 の準備（中継再起動の検出）PASS、再発なし
- ENV-IT-R14-01（配置の指紋の非決定性、環境）：解決。round 18 後の読取り専用の再確認25回で input_state・配置の指紋とも全一致（deterministic true）
- SEC-DAST-TRIAGE-PROC-02（validate-triage の前提：verification.json の scan キー）：round 17 の verify で解消
