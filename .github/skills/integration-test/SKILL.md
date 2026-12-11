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
