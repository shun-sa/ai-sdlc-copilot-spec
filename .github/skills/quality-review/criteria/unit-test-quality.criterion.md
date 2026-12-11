# Unit Test Quality Criterion

## Purpose

Unit TestがProduction Codeの現状確認ではなく、
Requirement Behaviorを有効に検証していることを確認する。

## Applies To

- UNIT_TEST
- INTEGRATION_TEST
- FULL

## Required Review

以下を確認する。

- Expected ResultがRequirement / 要件の明示的な制約由来
- Production CodeからExpected Resultを逆算していない
- AssertionがBehaviorを実際に検証する
- 無意味なAssertionがない
- 正常系だけに偏っていない
- 必要なBoundary Caseが存在する
- 必要なInvalid Caseが存在する
- 必要なException Caseが存在する
- Mockが対象Behaviorを隠していない
- Test間の不要な依存がない
- Regression TestがBugを再検知できる

## Pass Conditions

対象Behaviorを失敗時に確実に検出できる
意味のあるUnit Testになっている。

## Not Applicable

Unit Test対象外Requirementについては
理由付きNOT_APPLICABLE可。

## Failure Handling

Test品質問題:

`UNIT_TEST_QUALITY_ISSUE`

Assertion不足:

`INSUFFICIENT_TEST_ASSERTION`

Behavior抜け:

`MISSING_BEHAVIOR_COVERAGE`

## Evidence

- Requirement
- Test
- Expected Result
- Assertion
- Missing Behavior

## 仕様駆動開発での設計参照

期待値は要件由来とし、関連する確定設計の連携点・方式・制約と整合させる。設計変更は親へDESIGN_REQUIRED、要件の意味/AC変更はREQUIREMENT_ERRORとして返す。設計IDの実在と要件への明示的な到達も確認する。
