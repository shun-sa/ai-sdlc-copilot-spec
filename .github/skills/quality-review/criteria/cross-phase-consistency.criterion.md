# Cross Phase Consistency Criterion

## Purpose

SDLC工程を進む過程で、
Requirementの意味や期待Behaviorが
変質していないことを確認する。

## Applies To

- IMPLEMENTATION
- UNIT_TEST
- INTEGRATION_TEST
- FULL

## Required Review

以下を意味的に比較する。

Requirements
→ 確定設計（11正本）
→ Implementation
→ Unit Test
→ Integration Test

以下を確認する。

- 要件・確定設計の明示的な制約とImplementationが矛盾しない
- RequirementとImplementationが矛盾しない
- RequirementとUnit Test Expected Resultが矛盾しない
- RequirementとIntegration Test Expected Resultが矛盾しない
- Unit TestとIntegration Testで同一Behaviorの期待値が矛盾しない

## Example

Requirement:

数量は1〜10

Implementation:

1〜20を許可

Unit Test:

20を正常扱い

この場合、
ID上Traceabilityが成立していてもFAIL。

## Pass Conditions

対象ScopeまでのArtifactで、
同一Behaviorの意味が一貫している。

## Not Applicable

REQUIREMENTS単独ScopeではNOT_APPLICABLE。

## Failure Handling

`CROSS_PHASE_CONSISTENCY_ISSUE`

Recommended Routeは、
矛盾を最初に発生させた
最上流工程とする。

## Evidence

- Requirement
- 要件の明示的な制約
- Implementation
- Test
- 各Artifactの期待Behavior
- Root Cause

## 仕様駆動開発での設計参照

期待値は要件由来とし、関連する確定設計の連携点・方式・制約と整合させる。設計変更は親へDESIGN_REQUIRED、要件の意味/AC変更はREQUIREMENT_ERRORとして返す。設計IDの実在と要件への明示的な到達も確認する。
