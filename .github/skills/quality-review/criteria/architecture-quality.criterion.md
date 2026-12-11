# Architecture Quality Criterion

## Purpose

11設計書が要件を実装可能な形へ具体化し、方式・根拠・制約と各設計/Taskの整合を保持するか独立確認する。

## Applies To

- ARCHITECTURE
- IMPLEMENTATION
- UNIT_TEST
- INTEGRATION_TEST
- FULL

## Required Review

- 全11正本が元テンプレートの範囲と構造を守る
- 採用方式・技術・必要な代替案/理由が設計書の既存欄に明記され、暗黙の重要判断がない
- 仕様の根拠が実在し、要求/権限/ACを設計側で創作・変更していない
- 境界/依存、データ/状態、IF/Sequence/Flow、Error、非機能、テスト戦略が相互に矛盾しない
- 全対象FRが設計と必須Taskへ対応し、Task依存/Wave/完了条件/検証方法が妥当
- 非該当は理由と影響を確認し、未決を非該当・合格へ変えていない
- 後続では確定設計/Gateと実装・テストの意味的整合を確認する
- 構造Validator/Producer分析のPASSだけを意味的品質の証拠にしない

## Pass Conditions

対象Scopeまでの設計が要求を満たし、重大な曖昧さ・矛盾・根拠不足・不要な複雑さがない。

## Not Applicable

REQUIREMENTS Scopeだけは設計工程前の理由付きNOT_APPLICABLE。設計工程除外を理由にしない。

## Failure Handling

ARCHITECTURE_QUALITY_ISSUE → ARCHITECTURE。要求の問題はREQUIREMENT_QUALITY_ISSUE → REQUIREMENTS。

## Evidence

- 要件ID、設計ID/文書/節、TASK ID
- 矛盾や欠落の具体箇所、実装/テストへの影響
- design_manifest_sha256とScope
