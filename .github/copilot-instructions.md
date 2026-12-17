# 仕様駆動開発共通Instructions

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

## 正本と権限

入口はSDLCOrchestratorです。設計はArchitectureが11テンプレートで確定します。
要件、設計、コード、テストの正本所有者を分け、検査AgentはSourceを変更しません。
他成果物の本文を重複生成せず、文書・節・実在IDへ参照します。架空のIDや将来IDを予約しません。
要件の固定FR母集団、DR/IFR主ID、SCR/UIRと親FR、UC/ACの意味を維持します。
Steeringへ後続の設計/実装結果を逆流させません。実装担当は設計方式を無断で再選定しません。

## Trace注釈

Production Codeは設計ID、Test Codeは検証対象の要件IDと関連設計IDを注釈します。
Python: # trace: CMP-001、JS/TS/Java: // trace: CMP-001、Template: {# trace: DES-004 #}等。
複数IDを使うPythonの複数定義では対象定義直前にも注釈し、ファイル先頭のID集合と一致させます。
Taskのコミットは[TASK-nnn]、保守は[CR-nnn]です。ID到達を意味的な実装・assertの合格と混同しません。
実JUnit生成直後・入力変更前にtrace_check.py --record-test-run <unit_test|integration_test>を実行します。

## 試験・環境・記録

本番DB/サービス/資格情報を試験へ使わず、既存の隔離DB・再現性・Automation・Regression規則を守ります。
結合試験の期待値は要件由来、設計は連携点/実現契約の具体化です。人の結合項目表は入力しません。
Hidden Acceptanceは開発完了後に公開します。準備・承認・凍結・実行は既存の受入Agentを使います。
テスト未実施/FAIL/BLOCKED/SKIPPEDをPASSへ変えず、全計画項目分母の二時点PASS率を保存します。
共通3修正ループ、未解決引継ぎ、実行版/hash、計測のnull/実測、実験Git運用を維持します。
詳細はdocs/ai-sdlc/spec-driven-design.md、bounded-repair-loop.md、integration-test-snapshots.mdを参照します。


## 動的セキュリティ診断の共通条件

`docs/ai-sdlc/unified-dynamic-security.md` を適用する。業務別targetはdocs/requirementsへ分離し、他の実験に固定業務IDを持ち込まない。固定ZAP・全対象・同一Run内の入力束縛と新しいpreflightを用い、EXCLUDEDへの変更や未実施のPASS化をしない。


## 共通の試験実行・証跡仕様

`docs/ai-sdlc/common-test-foundation.md` を優先適用する。業務ケースと期待値はAgentが生成し、共有helperから既成の正解を与えない。実行・証跡再検証を区別し、現在の入力で必要な静的検査・トレース・独立Assuranceと全実施対象PASSを維持する。
