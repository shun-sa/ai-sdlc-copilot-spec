---
name: quality-review
description: >
  Requirements、Implementation、
  Unit Test、Integration Test成果物を対象として、
  構造チェックでは判定できない意味的品質をレビューするSkill。
  Requirementとの整合性、設計妥当性、実装の過不足、
  Testの有効性、工程間の意味的矛盾を評価する。
user-invocable: false
disable-model-invocation: false
---

# 仕様駆動開発プロファイル

`.github/workflow-profile.json` はSPEC_DRIVEN_DESIGN、condition_id=SDDです。
Requirements → Architecture → Implementation → Unit Test → Integration Test → FULLを親が制御します。
設計工程は添付由来の11正本を作成し、方式・理由・制約も各設計書へ記録します。ADDR工程は起動しません。
`docs/ai-sdlc/spec-driven-design.md` と実効Policyを使用します。品質・安全性・試験閾値を下げません。
実効Policyはworkflow_profile.effective_policy(root, policy, kind)で取得します。
構造Validator、独立Quality/Security/Traceability、設計Gateを経て実装へ渡します。
設計が不足・矛盾する場合はDESIGN_REQUIREDとして親へ返し、Architectureが修正します。
要求の意味・権限・AC・スコープの問題はREQUIREMENT_ERRORとしてRequirementsへ返します。
同じrun_id、初回失敗0＋最大3修正、未解決継続と品質FAILの区別を維持します。
検査Agentは正本を修正せず、専門Agentは他Agentを呼びません。再委譲・無効化は親だけが行います。
Report JSONへworkflow_profile: SPEC_DRIVEN_DESIGNを記入します。
ARCHITECTURE以降のQuality/Security Reportはdesign_manifest_sha256も保持します。
コードはDES/CMP/DF/SEQ/IF/ECの実在設計IDを注釈し、設計中の明示参照から要件へ戻れるようにします。
テストは検証対象の要件IDを必ず直接注釈し、関連設計IDも併記します。設計IDだけで要件検証を代替しません。
結合Planのrelated_adrはnull、related_design_idsは実在設計IDの配列です。
C02/C03/C09だけをADDR固有の対象外とし、C04・C12を含む他検査を維持します。
Human Acceptanceの準備・承認・凍結・開発終了後の公開と実行は従来どおりです。
# Purpose

このSkillは、
SDLC成果物の意味的品質を
独立してレビューするために使用します。

成果物を修正するSkillではありません。


# Policy

以下を唯一の合否基準として使用してください。

`.github/skills/quality-review/policy/quality-review-policy.yaml`


# Criteria

以下のDirectoryから、
Policyで指定されたすべてのCriterionを読み込んでください。

`.github/skills/quality-review/criteria/`

Criterionの追加・削除によって
Review観点を変更できる構造とします。


# Output

以下を生成してください。

`reports/quality-review/quality-review-report.json`

`reports/quality-review/quality-review-report.md`


# Procedure

## Step 1. Audit Scopeを確認する

以下のいずれかを取得してください。

- REQUIREMENTS
- ARCHITECTURE
- IMPLEMENTATION
- UNIT_TEST
- INTEGRATION_TEST
- FULL


## Step 2. Policyを読み込む

`quality-review-policy.yaml`

を読み込みます。


## Step 3. Criteriaを読み込む

Policyで指定されたPatternに一致する
Criterionをすべて読み込んでください。


## Step 4. Requirementsを読み込む

以下を読み込んでください。

`docs/requirements/requirements.md`

`docs/requirements/features/`

Requirementsを
Expected BehaviorのSource of Truthとして扱います。


## Step 5. Requirements Qualityを評価する

ScopeがREQUIREMENTS以上の場合、
Requirements Criterionを評価してください。


## Step 7. Architecture Qualityを評価する

ARCHITECTURE以降はarchitecture-qualityをApplicableとし、11設計書の方式・根拠・整合・Task依存を独立評価します。REQUIREMENTS時点では工程前の理由付きNOT_APPLICABLEです。

## Step 8. Production Codeを確認する

ScopeがIMPLEMENTATION以上の場合、
Production Codeを読み込んでください。


## Step 9. Implementation Qualityを評価する

Requirementと、
現在のScopeで有効な要件制約に対して、
実装内容が意味的に妥当か確認してください。

Implementation以降では、
要件の明示的な制約のみを使用してください。


## Step 10. Unit Testを確認する

ScopeがUNIT_TEST以上の場合、
Unit Test CodeとEvidenceを読み込んでください。


## Step 11. Unit Test Qualityを評価する

Expected Result、
Assertion、
Boundary、
Invalid、
Exception、
Dependency Isolation等を確認します。


## Step 12. Integration Testを確認する

ScopeがINTEGRATION_TEST以上の場合、
Integration Test Case、Code、Evidenceを読み込んでください。


## Step 13. Integration Test Qualityを評価する

Integration Point、
Business Flow、
Error Propagation、
State Transition、
AI INITIAL / GAP_FILLの意味的妥当性、初回実施後/完了時の項目表・実測PASS率・比較indexを確認します。
C12の構文的到達だけで合格にせず、実装とassertが要件本文/ACに一致することを独立検査します。
人手の結合項目表は要求しません。architecture-qualityを設計工程除外として扱いません。


## Step 14. Cross Phase Consistencyを確認する

現在のScopeまでについて、

Requirements
→ Implementation
→ Test

の意味が変化していないか確認してください。


## Step 15. Expected BehaviorのSourceを確認する

Test Expected Resultを
Production Codeから導出していないか確認してください。

Expected Resultは
Requirementsおよび明示的な要件制約から導出してください。


## Step 16. Scope Expansionを確認する

Requirementや現在のScopeで有効な要件制約に根拠のない
機能追加・Technology追加・Behavior追加がないか確認してください。


## Step 17. Complexityを確認する

Requirementを満たすために必要なComplexityか確認してください。

明確な理由のない
Over-engineeringをIssueとしてください。


## Step 18. Criteria Resultを決定する

各Criterionを、

- PASS
- NOT_APPLICABLE
- FAIL

のいずれかで評価してください。

NOT_APPLICABLEの場合は
理由を必須としてください。


## Step 19. Issueを作成する

FAILまたは品質上の問題を検出した場合、
Issueを作成してください。


## Step 20. Root Causeを特定する

問題が検出された工程ではなく、
問題が最初に作られた工程を特定してください。


## Step 21. Recommended Routeを決定する

Root Causeに応じて、

- REQUIREMENTS
- ARCHITECTURE
- IMPLEMENTATION
- UNIT_TEST
- INTEGRATION_TEST

を指定してください。


## Step 22. 同一Root Causeを集約する

同一原因による複数Issueは、
必要に応じて集約してください。

影響Artifactは失わないでください。


## Step 23. JSON Reportを生成する

以下へ生成してください。

`reports/quality-review/quality-review-report.json`


## Step 24. Markdown Reportを生成する

以下へ生成してください。

`reports/quality-review/quality-review-report.md`

最低限以下を含めてください。

- Audit Scope
- Criteria Results
- Quality Summary
- Issues
- Evidence
- Recommended Route


## Step 25. Final判定

Policyを使用して判定してください。

Applicable CriterionがFAILの場合、
または未解決Blocking Issueが存在する場合は
PASSとしてはいけません。


# Review Principles

Quality Reviewは
「もっと良くできる」という理由だけで
FAILにしてはいけません。

Requirementを満たしており、
要件の明示的な制約に従い、
不必要なRiskやComplexityがなく、
TestがBehaviorを十分に確認している場合は
PASSとしてください。


# Do Not Rewrite Requirements

RequirementsのCanonical Structureを
変更提案してはいけません。

Requirement内容自体に問題がある場合のみ
IssueとしてRequirements工程へ返してください。


# Do Not Fix

Issueを発見しても、
このSkill内で成果物を修正してはいけません。

SDLC Orchestratorへ返却してください。


# Completion

以下が完了するまで終了してはいけません。

- Policy読込
- Criteria読込
- Scopeに応じたArtifact確認
- Criteria評価
- Cross Phase確認
- Issue分類
- Root Cause判定
- Recommended Route決定
- JSON Report
- Markdown Report
