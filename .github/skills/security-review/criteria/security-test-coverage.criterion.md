# Security Test Coverage Criterion

## Purpose

ApplicableなSecurity Behaviorが
Unit TestまたはIntegration Testで
実際に検証されていることを確認する。

## Applies To

- UNIT_TEST
- INTEGRATION_TEST
- FULL

## Required Review

SystemにApplicableな以下を確認する。

- Authentication Failure
- Unauthorized Access
- Forbidden Access
- Invalid Input
- Injection-resistant Behavior
- Sensitive Data Exposure防止
- Error Response
- Secret非露出

すべてを一律必須としてはいけない。

## Expected Result

Expected Resultは、

Requirements
および
要件の明示的なSecurity制約

から導出する。

Production Codeの現在動作から
Expected Resultを導出してはいけない。

## Pass Conditions

ApplicableなSecurity Behaviorについて
MaterialなTest Gapがない。

## Not Applicable

Security Test対象Behaviorがない場合のみ
理由付きNOT_APPLICABLE可。

## Failure Handling

`SECURITY_TEST_GAP`

## Evidence

- Requirement
- Security Behavior
- Unit Test
- Integration Test
- Missing Test

## 仕様駆動開発での設計参照

期待値は要件由来とし、関連する確定設計の連携点・方式・制約と整合させる。設計変更は親へDESIGN_REQUIRED、要件の意味/AC変更はREQUIREMENT_ERRORとして返す。設計IDの実在と要件への明示的な到達も確認する。
