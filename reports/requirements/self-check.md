# Agent自己確認記録（Requirements）：MiniCommerce

| 項目 | 内容 |
| --- | --- |
| run_id | SDD-MC-20261217-001 |
| workflow_profile | SPEC_DRIVEN_DESIGN |
| 実施者 | Requirements Agent（AI）。2026-12-17 |
| 位置付け | Agent の機械検証・照合の記録であり、人レビューではない。`docs/requirements/requirements_quality_checklist.md` の判定（BLOCKED：人レビュー未実施）へは転記しない。独立 Quality/Security/Traceability の判定も代替しない |
| execution_scope | `docs/requirements/test-execution-scope.json`（scope_id FUNCTIONAL_STATIC_20261215、completion_basis EXPERIMENT_EXECUTION_TARGETS） |

## 1. 機械検証

| ID | 確認内容 | コマンド・方法 | 結果 | 証跡 |
| --- | --- | --- | --- | --- |
| SC-01 | 分割要件・Steering・索引・UC参照の構造 | `python .github/skills/requirements/scripts/validate_requirements_structure.py` | PASS（exit 0） | `[PASS] Requirements structure is valid (semantic review is separate).` |
| SC-02 | 試験実施範囲の再生成と検証 | `python .github/execution_scope.py build --repo-root .` → `python .github/execution_scope.py validate --repo-root .` | PASS（exit 0） | FR/NFR 出典 hash 2件のみ更新。要件別の区分は再生成前と同一 |
| SC-03 | 動的診断対象の生成 | `python .github/dynamic_security.py build-targets` | PASS（exit 0） | reports/requirements/dynamic-security-targets.json：API 24件（起動方式「画面操作」の FR）、SCREEN 14件（SCR-001〜SCR-010、SCR-101〜SCR-103、SCR-901） |

## 2. 照合（Agent）

| ID | 観点 | 確認内容 | 結果 | 根拠・備考 |
| --- | --- | --- | --- | --- |
| SC-04 | FR母集団 | 機能要件4章の FR 26件と expected-fr.txt の実装対象26件が一致、EXCLUDE 0件 | PASS | 対象外機能は FR ID を持たない OOS-01〜OOS-16。推奨（FR-004）も対象 |
| SC-05 | 参照整合 | 全要件文書・Steering・受領入力で参照される FR・NFR・SCR・BR ID がすべて定義済み | PASS | FR 26件、NFR 115件、SCR 14件、BR 19件。未定義参照0件 |
| SC-06 | DR主行 | 2.1 の DR-001〜DR-015 の15行すべての意味・説明に関連FR | PASS（repair cycle 1 で DR-006 に FR-011・FR-020・FR-026 を追記） | 機能要件6章・データ要件9章の記載から特定（R-03、R-08。QR-REQ-002 で DR-006 の欠落を指摘され修正） |
| SC-07 | IFR主行 | IFR-001 の連携目的に関連FR（FR-031） | PASS | 既存記載。変更なし |
| SC-08 | 画面主行 | SCR 14行中13行に親FR、SCR-901 は対応FRなしの理由を記載 | PASS（SCR-901 は人レビューで適用確認が必要） | R-04。テンプレート記入ガイドどおり理由を記録 |
| SC-09 | 未決事項 | 各文書の未決事項30件すべてに仮決めID（cycle 0 の28件は ASM-REQ-01〜09、repair cycle 2 で追加の NFR NOQ-08・NOQ-09 は ASM-REQ-12・13）を付記し状態「確認中」。担当・期限は保持 | PASS | 解決済みにしていない。用語集・UC一覧・UC詳細の未決は該当なし。NFR 14章冒頭は NOQ-01〜07（実装に影響しない）と NOQ-08・09（仮決め内容で実装・試験）を区別（R-11、QR-REQ-004） |
| SC-10 | AC | UC詳細13件、AC 240件、AC ID 重複0件。AC の追加・削除・改番0件 | PASS | UC詳細を AC の正本として維持。repair cycle 1 で AC-UC-002-003 Then (b) に管理者の氏名表示の判定を追加（ASM-REQ-10 の反映、R-09） |
| SC-11 | 数値・ID保持 | 既存の数値・ACT/US/UC/AC/FR/NFR/DR/IFR/SCR/UI ID の改番・削除0件 | PASS | 変更は未決欄の追記、関連FR・親FRの明記、UI-05/UI-06、UC-002 ALT-01 Step 2・AC-UC-002-003、NFR-SC-05/13/14・VUL-06 の範囲・根拠（ASM-REQ-12・13）、改訂履歴・版のみ |
| SC-12 | Steering | 後続工程の設計ID・設計パス・コマンドの新規記載0件。8.1 は事前前提のみ | PASS | 用語ID範囲の修正、8.1 状態値、Change Notes のみ |
| SC-13 | プレースホルダ・旧系列 | 要件文書の未解決プレースホルダ0件、存在しない「FR-OUT」系列の参照0件 | PASS | R-01 |
| SC-14 | 人レビュー | 仕様品質チェックリストは総合判定 BLOCKED、PASS 0件のまま | PASS（未実施をPASSにしていない） | ASM-REQ-11 |
| SC-15 | 矛盾 | FR-004（管理者を含む全画面での氏名確認）と UI-06・UC-002 ALT-01 Step 2・AC-UC-002-003 (b) の不一致 | ASSUMPTION で解消（cycle 0 は UI-06 のみ修正し UC-002 が未反映だったため「解消」の記録は不正確。repair cycle 1 で UC-002 v1.4 に反映し、grep で「管理者向けの表示」「管理者向けの在庫単位一覧」の全出現箇所が氏名を含むことを確認） | ASM-REQ-10、R-09、QR-REQ-001（人レビューで確認が必要） |
| SC-16 | セキュリティ残存リスク | 登録済みメールアドレスの判明・試行回数制限なし・アカウントロックなし・管理者MFAなしの組合せの受容判断の記録 | ASSUMPTION で記録 | ASM-REQ-12（NFR-SC-14 根拠、NFR-SC-13 から参照）、SR-REQ-001。新機能の追加なし |
| SC-17 | CSRF 対象範囲 | NFR-SC-05・VUL-06 の対象にログイン前の会員登録・ログインが含まれるか、Web API の扱い | ASSUMPTION で明確化 | ASM-REQ-13、SR-REQ-002。DH-07 に設計引継ぎ |
| SC-18 | 文字コード | reports/requirements/*（md・json）と docs/requirements/*.md に「?」の3連続（文字化けの痕跡）・置換文字（U+FFFD）が残っていないこと。producer-result.json は Python の json.dump(ensure_ascii=False) で UTF-8（BOMなし）書込み | PASS（repair cycle 2） | R-10、QR-REQ-003 |

## 3. 機械検証の対象外として残る事項

- 要求内容の妥当性・出典の十分性・未決の重大性の最終判断は人レビュー（未実施）と独立 Assurance の対象。
- ASM-REQ-01〜ASM-REQ-13 は本来の確認先による確認待ち（状態「確認中」）。
