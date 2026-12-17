---
name: integration-test
description: >
  要件定義成果物、要件の明示的な制約、Production Codeを基に
  結合試験ケースを生成・実行するためのSkill。
  AI生成ケースと外部持込ケースを明確に区別し、
  Required Coverageとの差分からケースの抜け漏れを分析する。
  外部ケースは意味を変更せず取り込み、
  AIケース・外部ケースそれぞれの試験結果、
  不具合原因、不具合数、不具合箇所、Coverage差分を
  reports/integration-test配下へ出力する。
user-invocable: false
disable-model-invocation: false
---

## 比較実験の試験実施範囲（優先適用）

`docs/requirements/test-execution-scope-policy.json` で本モードを指定した場合、`docs/ai-sdlc/experiment-execution-scope.md` の契約を優先する。性能・耐久・負荷・運用系の実測は全要件のケース設計・トレースを残して実施対象外とし、結果はEXCLUDED（実行なし）で記録する。機能・静的品質／セキュリティ・トレーサビリティを維持する。NFR分類名による一括除外をしない。本文・例の全件実施／全スイート／full_suiteは「全実施対象」を意味し、対象外の長時間fixture・大規模データ準備を開始条件にしない。

プロジェクト用policyと生成scope JSONがない他実験では除外モードを有効にしない。今回の業務要件・Steering・個別NFR IDを共通Agentへ持ち込まない。Requirementsはプロジェクト用policyと要件からscopeを生成・検証し、Unit／Integrationは計画の各ケースにcategory・basis_requirement_id・reasonを追加する。実施対象だけを `.github/run_scoped_tests.py` の明示ノード／実検査コマンドで実行する。除外ケースを収集するpytest全体実行は禁止。修正前の初回round=1後と完了時の項目表JSONに全計画PASS率・実施対象PASS率・除外数を記録する。途中の除外変更・初回結果の上書きは禁止。

品質／セキュリティ報告・試験証跡・Agent返却には共通のexecution_scope参照を含める。Integration証跡はRunnerのcase_results・execution_summaryをそのまま保持する。対象外をAUTOMATION_BLOCKEDや修正失敗にせず、対象内の不合格・未実施は既存のGateと原因別3回修正を継続する。完了はEXPERIMENT_EXECUTION_TARGETS内の完了と明示し、全NFR達成としない。既存の工程条件・ID・参照表・親子Agent返却・人レビュー記録・受入データ隔離は維持する。



# Integration Test Skill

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
# SDDの入力・証跡契約

期待値は要件本文・UC/AC・明示制約から導出します。実装の現在の挙動を正解と仮定しません。
互換欄related_adrはPlan・case_results・traceabilityですべてnullとし、空配列や架空IDを渡しません。
親のrun_idを継承し、初回実施後のexecution_round=1を修正前に固定します。追加実行は2以降です。
--repo-rootはSDDリポジトリのルートを指定します。省略時は現在ディレクトリです。
SDDの実フォルダーに旧ADDR/ADR成果物やADDR引渡しが存在すれば混用を拒否します。確定した11設計書は必須入力です。
C12のFR全件検査と、実行直後のJUnit hash記録・同条件--no-write監査を省略しません。
Requirementsで承認・固定したexpected-fr.txtと注釈の対象を照合し、漏れは親へ返します。
初回/完了のsnapshotとindex、Validatorの結果はworkflow_profile=SPEC_DRIVEN_DESIGNを保持します。

# 確定設計からの実行

開始前にvalidate_design.py --check-gateを確認し、registryの11正本・Task・manifestとGateを読みます。
構造・参照の不足はDESIGN_REQUIREDとして親へ返し、設計/要件/期待値を自身で修正しません。
この配布物の実効Policyでは設計工程は必須です。ADDRだけを対象外とします。


## 共通DAST契約

`docs/ai-sdlc/unified-dynamic-security.md` を優先適用する。新しい比較条件のTool/Setting/Target/Rerun契約、native再認証、同一Runの実診断／証跡再利用の区別、両PASS率と親返却を維持する。詳細は同文書と共通Runner/Validatorを使用し、独自の診断経路へ置換しない。


## 共通の試験基盤と監査入力

`docs/ai-sdlc/common-test-foundation.md` を優先適用する。実行入力・原本JUnit・機械事実・Agent判断・現在の全正本packetを束縛し、独立検査と研究対象の生成能力・工程差を維持する。
