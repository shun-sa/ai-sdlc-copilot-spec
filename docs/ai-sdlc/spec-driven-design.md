# 仕様駆動開発・11設計書プロセス

## 適用範囲

profile=SPEC_DRIVEN_DESIGN、condition_id=SDDを固定します。設計を持つプロセスです。除外工程はADDRだけです。
工程コードARCHITECTUREを設計工程として再利用し、他の工程コードや戻り回数・実測仕様を変えません。
Excelの成果物一覧は対応整理に使用します。設計正本の範囲はユーザーが選択したZIPの11種類を優先します。
独立したSystem Test工程、別名のADDR/判断Agent、追加の人手設計レビューは新設しません。

## 正本と設計判断

Requirementsは要求・UC/AC・承認済み制約と固定FR母集団の正本です。
Architectureは11正本へ方式・境界・契約・構造・データ/状態・Error・非機能・Test Strategy・Taskを記録します。
内部方式は要件の範囲内で選択します。選択理由/代替案/影響は既存欄へ記載し、別のADDR文書やIDを要求しません。
要求の意味・権限・外部契約・受入条件が不明なら、対象と影響を親へ返します。
Steeringは事前提供・承認済み前提だけです。新しい設計/実装判断を追記しません。
他成果物が正本の本文を重複せず、成果物名・節・実在IDで参照します。

## テンプレート・ID

registryは.github/skills/architecture/policy/spec-design-policy.jsonです。11出力を必ず作成します。
元テンプレートの見出し・表列を維持し、次のメタデータを追加します。

```yaml
document_type: SPEC_DESIGN
design_id: DES-001
title: システムアーキテクチャ
status: FINAL
applicability: APPLICABLE
related_requirement_ids: [FR-001]
```

文書IDはDES-001〜011、個別要素は元のCMP/DF/SEQ/IF/EC/TASKです。
主IDのないデータモデル・非機能等はDES文書IDを使います。要件主IDDR/IFR/SCR/UIRは改番しません。
非該当を許す文書だけNOT_APPLICABLEと具体的なreasonを付け、固定見出しと非該当理由を残します。
未確定は[NEEDS CLARIFICATION]で記録し、FINALのPASSにはしません。必要なテンプレート行/図だけを展開します。

## Manifest契約

reports/architecture/design-manifest.jsonは次の形です。以下は構造例であり、実データ/実hashへ置換します。

```json
{
  "version": 3,
  "stage": "FINAL",
  "workflow_profile": "SPEC_DRIVEN_DESIGN",
  "run_id": "RUN-001",
  "source_revision": "実際の入力版",
  "sources": [{"path": "docs/requirements/expected-fr.txt", "sha256": "実SHA-256"}],
  "artifacts": [{
    "artifact_id": "DES-001",
    "path": "docs/architecture/system-architecture.md",
    "template": "system-architecture",
    "sha256": "実SHA-256",
    "template_sha256": "実テンプレートSHA-256",
    "related_requirement_ids": ["FR-001"],
    "related_addr_ids": []
  }]
}
```

sourcesは要件全Markdown・expected-fr.txt・存在するSteeringを漏れなく登録します。
artifactsはregistryと同じ11件で、メタデータの要件ID・登録template・実hashと一致させます。
設計成果物のIDから実在する要件/設計/Taskへ明示参照し、全対象FRを設計とTaskの両方へ対応させます。

## 実装引渡し

1. validate_design.py --stage finalで構造・参照・Task依存/Wave・FR網羅を検査します。
2. ARCHITECTURE ScopeでQuality/Security/Traceabilityを独立実行し、各ValidatorとTrace no-writeも完了します。
3. Quality/Security Reportにはworkflow_profile、audit_scope、design_manifest_sha256を記録します。
4. Validator結果は対象ReportのSHA-256も保持します。Traceの機械Report/結果も現在manifestへ結び付けます。
5. validate_design.py --write-design-gate、続けて--check-gateを実行します。
6. 親が全必須Checkと現在Sourceをloop_controlで再照合し、Implementationへ渡します。

Gateは要求・11設計・Template・Policy・分析/構造検査と独立Assuranceの固定hashを検証します。
Assuranceはgate-evidenceへ保存し、後続ScopeのReport上書きでARCHITECTUREの証拠を失いません。
design-gate.jsonとarchitecture-gate.jsonは同じ内容です。後者は既存実装引渡しパスの互換名です。
設計変更後は旧Gate/下流PASSを再利用しません。親が関連Task・実装・試験・Assuranceを無効化し再実行します。
未解決継続は品質PASS/Gate成立とは別です。依存不能範囲をBLOCKED/NOT_RUNとし、残りの検査と引継ぎを進めます。

## Taskと進捗

Taskは元テンプレートのチェックボックス、必須/任意、要件/設計参照、内容、期待結果、依存、検証を使います。
依存先は実在Taskだけ、循環/自己依存を禁止し、Waveは依存完了後です。全TaskをWave/進捗表へ一度ずつ登録します。
確定設計内の進捗は設計確定時点の記録です。実装中はreports/implementation/task-progress.jsonへ
Task ID、現在の状態、design_gate_sha256、実Evidenceを記録し、設計正本を黙って変更しません。

## トレーサビリティ

Production Codeは実在設計IDを注釈し、設計から親FRへ明示的に戻ります。Test Codeは検証対象の要件IDと設計IDを併記します。
TaskのコミットID、実JUnit生成直後の実行版記録、派生Map/表の生成→同条件no-writeを維持します。
設計別design-indexを生成し、要件表にも設計IDを表示します。ADDR別の表を新Runで作成しません。
ADDR固有C02/C03/C09だけ除外し、Task根拠C04と全FRのコード到達/逆引きC12は維持します。
C12と表の一致は構文的な到達検査です。実装/Assertionが要件本文に一致するかは独立Quality/Securityも実物を読みます。

## テスト戦略と既存工程

UnitはUNIT_TEST、Integration/ContractはINTEGRATION_TESTで実行します。
System種別のシナリオはIntegrationで実際にE2E実行可能ならその証跡を参照します。独立したSystem工程は追加しません。
FULLは検査工程です。System/Non-Functionalの実行を代替せず、未実行は理由付き未実行です。
非機能の実行可能な検査は既存Unit/Integration/Quality/Securityで扱い、閾値を緩和しません。
人の受入・Hidden Acceptanceは開発終了後に別途実行し、設計時のテスト期待値/ケース生成に使用しません。
結合項目はAI INITIAL/GAP_FILLのみ。初回実施後と完了時のJSON/実測PASS率を比較し、全計画項目を分母に含めます。

## 計測と比較

主区間は最初のARCHITECTUREから最後の有効なINTEGRATION_TEST終了です。condition_id=SDDで記録します。
ADDRだけをnull/EXCLUDED_BY_PROFILEとし、設計・実装・試験の時間やトークンを0で補いません。
同じ要件版・FR対象/対象外・モデル・予算・品質/試験/受入条件で他条件と比較します。
既存Runのprofileを途中で切り替えません。条件IDを研究用に変更する場合は固定profile定義を変更し、新Runから適用します。
旧設計/ADDR内部資材は互換回帰試験用です。生の共通Policyを手作業で工程定義と見なさず、必ず実効Policy/CLIを使います。
