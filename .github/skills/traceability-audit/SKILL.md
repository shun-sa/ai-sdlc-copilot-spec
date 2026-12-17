---
name: traceability-audit
description: 正本IDとtrace注釈から仕様駆動開発の追跡性を検証し、派生Mapと表を生成する。
user-invocable: false
---

## 比較実験の試験実施範囲（優先適用）

`docs/requirements/test-execution-scope-policy.json` で本モードを指定した場合、`docs/ai-sdlc/experiment-execution-scope.md` の契約を優先する。性能・耐久・負荷・運用系の実測は全要件のケース設計・トレースを残して実施対象外とし、結果はEXCLUDED（実行なし）で記録する。機能・静的品質／セキュリティ・トレーサビリティを維持する。NFR分類名による一括除外をしない。本文・例の全件実施／全スイート／full_suiteは「全実施対象」を意味し、対象外の長時間fixture・大規模データ準備を開始条件にしない。

プロジェクト用policyと生成scope JSONがない他実験では除外モードを有効にしない。今回の業務要件・Steering・個別NFR IDを共通Agentへ持ち込まない。Requirementsはプロジェクト用policyと要件からscopeを生成・検証し、Unit／Integrationは計画の各ケースにcategory・basis_requirement_id・reasonを追加する。実施対象だけを `.github/run_scoped_tests.py` の明示ノード／実検査コマンドで実行する。除外ケースを収集するpytest全体実行は禁止。修正前の初回round=1後と完了時の項目表JSONに全計画PASS率・実施対象PASS率・除外数を記録する。途中の除外変更・初回結果の上書きは禁止。

品質／セキュリティ報告・試験証跡・Agent返却には共通のexecution_scope参照を含める。Integration証跡はRunnerのcase_results・execution_summaryをそのまま保持する。対象外をAUTOMATION_BLOCKEDや修正失敗にせず、対象内の不合格・未実施は既存のGateと原因別3回修正を継続する。完了はEXPERIMENT_EXECUTION_TARGETS内の完了と明示し、全NFR達成としない。既存の工程条件・ID・参照表・親子Agent返却・人レビュー記録・受入データ隔離は維持する。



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

# Source and Scope

生Policyは共通検証の互換定義です。実行時には固定SDDプロファイルの実効Policyを自動適用します。
要件の主ID、DES-001〜011とCMP/DF/SEQ/IF/EC、TASK、ACを正本から抽出します。
主ID列のない設計はDES文書IDを使います。設計正本のrelated_requirement_idsも実在確認します。
要件→設計→コード、Task→要件/設計、テスト→要件の明示参照のみを辿り、推測でリンクしません。
コード注釈例は# trace: CMP-001、テスト例は# trace: FR-001, CMP-001です。
Pythonの複数定義は定義ごとの注釈も整合させます。JS/TS/Java等は現スキャナのファイル単位です。
include/excludeを実際の言語/配置に合わせ、検査対象外を網羅済みと扱いません。

## Checks

C01=実在/重複ID・設計baseline・設計Gate、C04=Taskの根拠、C05/C06=注釈、C07=テストの要件、
C08=コミットTASK/CR、C10=要件のテスト、C11=派生物の再生成一致、C12=固定FR全件のコード到達と逆引きです。
C02/C03/C09はADDR固有でEXCLUDED_BY_PROFILE。設計工程・C04・C12は除外しません。
ARCHITECTUREでは設計構造とTask参照、IMPLEMENTATION以降は設計Gateも検証します。
expected-fr.txtはRequirementsが正本FR全件を対象/承認理由付き対象外として固定します。Map/注釈から分母を作りません。

```text
python .github/skills/traceability-audit/scripts/trace_check.py --scope <SCOPE>
python .github/skills/traceability-audit/scripts/trace_check.py --scope <SCOPE> --no-write
python .github/skills/traceability-audit/scripts/trace_check.py --record-test-run unit_test
python .github/skills/traceability-audit/scripts/trace_check.py --record-test-run integration_test
```

--record-test-runは実JUnit生成直後・入力変更前に担当テストAgentが実行します。
--commitsを付けた場合、生成とno-writeで同じ範囲を指定します。C08のTASK/CRを維持します。
要件表、要件確認結果、design-index、trace-map.json、traceability-report.json/.mdは毎回正本から再生成します。
ARCHITECTURE Report/validation-resultはdesign_manifest_sha256で現在版に結び付けます。
最終FULLでは全対象FRのコード到達100%、要件assertとJUnit/実行版の整合、未解決事項を確認します。
ID到達だけでコード/Assertionの意味的な正しさを保証せず、Quality/Securityが実物を独立確認します。


## 共通DAST契約

`docs/ai-sdlc/unified-dynamic-security.md` を優先適用する。新しい比較条件のTool/Setting/Target/Rerun契約、native再認証、同一Runの実診断／証跡再利用の区別、両PASS率と親返却を維持する。詳細は同文書と共通Runner/Validatorを使用し、独自の診断経路へ置換しない。


## 共通の試験基盤と監査入力

`docs/ai-sdlc/common-test-foundation.md` を優先適用する。実行入力・原本JUnit・機械事実・Agent判断・現在の全正本packetを束縛し、独立検査と研究対象の生成能力・工程差を維持する。
