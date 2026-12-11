# Secrets and Credentials Criterion

## Purpose

SecretおよびCredentialが
安全に管理されていることを確認する。

## Applies To

- IMPLEMENTATION
- UNIT_TEST
- INTEGRATION_TEST
- FULL

## Required Review

以下を確認する。

- Hard-coded Secretがない
- RepositoryにCredentialを保存していない
- Production CredentialをTestで使用していない
- SecretをLogへ出力していない
- SecretをError Responseへ返していない
- Secret取得方法が要件の明示的なConstraintと矛盾しない

## Pass Conditions

SecretまたはCredentialの
MaterialなExposure Riskがない。

## Not Applicable

Secret / Credentialを扱わない場合は
理由付きNOT_APPLICABLE可。

## Failure Handling

`SECRET_MANAGEMENT_ISSUE`

## Evidence

Secret値そのものを記録してはいけない。

以下のみ記録する。

- File
- Line / Symbol
- Secret種別
- Risk

## 仕様駆動開発での設計参照

期待値は要件由来とし、関連する確定設計の連携点・方式・制約と整合させる。設計変更は親へDESIGN_REQUIRED、要件の意味/AC変更はREQUIREMENT_ERRORとして返す。設計IDの実在と要件への明示的な到達も確認する。
