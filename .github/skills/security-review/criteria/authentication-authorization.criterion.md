# Authentication and Authorization Criterion

## Purpose

Protected ResourceへのAccessが
RequirementsおよびArchitectureに従って
適切に認証・認可されていることを確認する。

## Applies To

- REQUIREMENTS
- IMPLEMENTATION
- UNIT_TEST
- INTEGRATION_TEST
- FULL

## Required Review

以下を確認する。

- Authentication Requirementが明確
- Protected ResourceがAuthenticationなしで利用できない
- Authentication Failureが適切
- AuthenticationとAuthorizationを混同していない
- Resource Access前にAuthorizationされる
- 他User ResourceへのUnauthorized Accessを防止する
- Role / Permission BoundaryがRequirementと一致する
- Deny Behaviorが必要に応じてTestされている

## Pass Conditions

ApplicableなAuthentication / Authorization Boundaryに
Materialな欠落がない。

## Not Applicable

Authentication / Authorizationを必要としないSystemの場合は
理由付きNOT_APPLICABLE可。

## Failure Handling

- AUTHENTICATION_ISSUE
- AUTHORIZATION_ISSUE

## Evidence

- Requirement
- 要件の明示的な制約
- File / Symbol
- Test Case
- 問題となるAccess Flow

## 仕様駆動開発での設計参照

期待値は要件由来とし、関連する確定設計の連携点・方式・制約と整合させる。設計変更は親へDESIGN_REQUIRED、要件の意味/AC変更はREQUIREMENT_ERRORとして返す。設計IDの実在と要件への明示的な到達も確認する。
