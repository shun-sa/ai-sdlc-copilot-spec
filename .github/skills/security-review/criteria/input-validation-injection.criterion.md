# Input Validation and Injection Criterion

## Purpose

External InputがSecurity Boundaryを越える際に
安全に処理されていることを確認する。

## Applies To

- REQUIREMENTS
- IMPLEMENTATION
- UNIT_TEST
- INTEGRATION_TEST
- FULL

## Required Review

以下を確認する。

- Trust BoundaryでValidationされている
- Client-side Validationだけに依存していない
- DB Queryへ危険な文字列結合をしていない
- Command Inputが安全に扱われている
- Path Inputが安全に扱われている
- Template等へのInputが安全に扱われている
- Invalid Input BehaviorがTestされている

## Pass Conditions

MaterialなInput Validation不足または
Injection Riskが存在しない。

## Not Applicable

External Inputを扱わない場合は
理由付きNOT_APPLICABLE可。

## Failure Handling

- INPUT_VALIDATION_ISSUE
- INJECTION_RISK

## Evidence

- Input Source
- Trust Boundary
- Sink
- File / Symbol
- Test

## 仕様駆動開発での設計参照

期待値は要件由来とし、関連する確定設計の連携点・方式・制約と整合させる。設計変更は親へDESIGN_REQUIRED、要件の意味/AC変更はREQUIREMENT_ERRORとして返す。設計IDの実在と要件への明示的な到達も確認する。
