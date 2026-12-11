# Dependency and Configuration Security Criterion

## Purpose

Dependency利用およびConfigurationによって
Security Controlが弱体化していないことを確認する。

## Applies To

- IMPLEMENTATION
- UNIT_TEST
- INTEGRATION_TEST
- FULL

## Required Review

以下を確認する。

- Production Security Controlを無効化していない
- Debug Security Bypassが残っていない
- Test用BypassがProductionへ混入していない
- Environment依存Security設定が不適切にHard Codeされていない
- Dependency利用が要件の明示的な制約と矛盾しない

## Pass Conditions

MaterialなSecurity Configuration Riskがない。

## Not Applicable

対象Configuration / Dependencyがない場合は
理由付きNOT_APPLICABLE可。

## Failure Handling

`DEPENDENCY_CONFIGURATION_ISSUE`

## Evidence

- Configuration
- Dependency
- File
- Risk

## 仕様駆動開発での設計参照

期待値は要件由来とし、関連する確定設計の連携点・方式・制約と整合させる。設計変更は親へDESIGN_REQUIRED、要件の意味/AC変更はREQUIREMENT_ERRORとして返す。設計IDの実在と要件への明示的な到達も確認する。
