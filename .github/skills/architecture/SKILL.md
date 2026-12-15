---
name: architecture
description: 受領した11テンプレートで仕様駆動の設計を確定し、実装可能なTaskと独立検証への入力を作成する。
user-invocable: false
disable-model-invocation: false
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

# 11設計書と正本

`.github/skills/architecture/policy/spec-design-policy.json` がテンプレート、出力パス、DES IDの対応を固定します。
11ファイルはすべて出力します。本文は各templates/*.template.mdの見出し・固定表列を維持します。
Miroのリンクは出典であり外部ボードへのアクセスを入力条件にしません。IDのMarkdownエスケープは出力で外します。
実在しない案・数値・効果を作らず、決定内容と理由を各設計書の既存欄へ記録します。
図はMermaid、他成果物の正本情報は文書名・節・IDを参照します。未決は[NEEDS CLARIFICATION]で明示し、FINALのPASSにしません。

## Metadata

各出力の先頭へ次のメタデータを補います。元テンプレートの章・列は改番しません。

```yaml
document_type: SPEC_DESIGN
design_id: DES-001
title: システムアーキテクチャ
status: FINAL
applicability: APPLICABLE
related_requirement_ids: [FR-001]
```

DES-001〜011は文書IDです。CMP/DF/SEQ/IF/EC/TASKは元テンプレートの既存要素IDを使用します。
IFRは外部IFの要件ID、IFは設計の契約IDです。SCR/UIR/DR等は要件の主IDを改番せず、親FRを実在参照します。
主ID列のない設計情報は文書DES IDで追跡します。表へトレース専用列を追加しません。
非該当を許す文書だけapplicability: NOT_APPLICABLEと具体的なreasonを記録できます。
その場合は固定見出しを残し、非該当理由を本文へ記載し、例示行・空の図・未置換プレースホルダーを残しません。
system-architecture、technology-stack、test-strategy、implementation-task-listは必須適用です。
適用する表には具体的な行を記入します。文書全体は適用するが特定の節が非該当の場合は、その表に理由を明記した非該当行を残し、空表や架空の設計で埋めません。

## Procedure

1. 要件本文・UC/AC・expected-fr.txt・Steering・入力対応記録を読み、対象FRと重大な要求の未決を確認します。
2. システム境界/方式・技術、データ/状態、Component責務/依存、IF契約、シナリオ/Sequence、Data Flow、Error、非機能、Test Strategyを相互に整合させます。
3. 技術選択・重要な内部判断は各設計書の既存の理由/制約/設計根拠欄へ記録します。ADDRを別名で生成しません。
4. 内部/外部API・ファイル連携はinterface-contractのRequest/Response Schema等へ、論理/物理データの正本はdata-modelのスキーマ参照へ集約します。別の旧テンプレートを追加で強制しません。
5. 実装タスクは必須/任意、要件ID、実在設計IDと文書/節、内容、期待状態、依存、検証方法を持たせます。循環・自己依存・未定義依存は禁止です。
6. Waveは依存完了後に開始し、全Taskを一度ずつ記載します。[P]は依存を満たした独立Taskだけです。
7. Taskの進捗欄は設計確定時点の記録として固定します。実装中の進捗はreports/implementation/task-progress.jsonへTask ID、Gate SHA、状態と実Evidenceを追記し、設計を黙って書き換えません。
8. version=3、stage=FINALのreports/architecture/design-manifest.jsonを一度公開し、下記構造検証を実行します。
9. 結果・未決・影響を親へ返します。独立Assurance、設計Gate、工程遷移は親が制御します。

## Manifest

run_idは親の値、source_revisionは実際の入力版です。sourcesは要件全Markdown・expected-fr.txtと存在するSteeringの相対path/実SHA-256を固定します。
artifactsは11件を登録し、artifact_id=DES-nnn、path、template=registryのtemplate_key、sha256、template_sha256、related_requirement_idsを持ちます。
related_requirement_idsは文書Metadataと一致させます。related_addr_idsを付ける場合は空配列です。
将来IDの予約、DRAFT、design-input.json、ADDRのrequest/result/handoffは要求しません。

```text
python .github/skills/architecture/scripts/validate_design.py --stage final
```

validation-result.jsonとcross-artifact-consistency.json/.mdは構造・参照・FR→設計/Task網羅の実結果です。
意味的整合は独立Quality/Securityが実物を読み、自己分析を合格証拠として流用しません。
Test StrategyのSystemは既存Integrationで実行可能なE2E結果を参照し、独立System工程を追加しません。
FULLは結果の検査でありSystem/NFR試験を実行した証拠にしません。未実行は理由付きで未実行です。
Hidden Acceptanceや人の受入表を設計入力・テスト生成へ渡しません。

## Gate and Rework

親がARCHITECTURE Scopeの独立Assuranceと各Validatorを実行した後、次を実行します。

```text
python .github/skills/architecture/scripts/validate_design.py --write-design-gate
python .github/skills/architecture/scripts/validate_design.py --check-gate
```

design-gate.jsonと互換名architecture-gate.jsonは同じ確定設計の実装引渡しGateです。
入力・11正本・Template・Policy・構造検証・分析と独立AssuranceをSHA-256で固定します。
設計/要件/Templateが変わればGateを更新し、影響する実装・テスト・Assuranceを再実行します。
後続が同じ共有方式を再決定しないよう、方式・制約・IF/データ整合とTaskへの影響を読み取れる状態にします。
未解決継続でもGateをPASSに捏造しません。依存不能な実装はBLOCKEDとして記録し、可能な検査・引継ぎを続けます。
