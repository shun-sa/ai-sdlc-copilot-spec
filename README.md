# AI SDLC Copilot — 仕様駆動開発・設計あり版

直前に確認済みのADDRありプロセスを基準に、独立ADDR工程を除き、受領した11種類の設計書をArchitectureで作成する新しい一式です。
profile=SPEC_DRIVEN_DESIGN、condition_id=SDD。既存C0/ADDRあり版とは別ディレクトリ・別Runで使います。
要求の意味・固定FR母集団・品質/安全性・Unit/Integration・受入・共通3修正・実験記録の基本仕様を維持します。

## はじめ方

1. ZIPを新しい空のフォルダーへ展開します。C0/ADDRあり版への上書き差し替え用ではありません。
2. 展開したプロジェクト直下をVS Codeで開きます。Python 3.10以降とGitを利用します。
   Git履歴は含みません。新しいリポジトリの基準を保存し、実験開始時はexperiment-git-workflow.mdのブランチ運用に従います。
3. Framework検証に必要なPyYAMLを準備し、プロファイルを確認します。

```text
python -m pip install -r requirements-framework.txt
python .github/workflow_profile.py --repo-root .
python .github/scripts/run_framework_tests.py
```

4. Requirementsの正本テンプレートへ準備済み要件・UC/AC・制約・入力対応をそろえ、全FRをexpected-fr.txtで固定します。
5. SDLCOrchestratorを入口として実行します。親がRequirements、Architecture、Implementation、Unit、Integration、FULLを制御します。
6. Human Acceptanceは開発終了後に既存の準備/実行Agentで別に扱います。開発中へHidden表を渡しません。

この配布物はプロセス・Agent/Skill・テンプレート・Validator・Frameworkテストの一式です。
業務アプリの設計・実装結果やテスト実績は含まず、実行するプロジェクトの要件から生成します。
したがって空の初期状態でプロジェクト向けvalidate_design.py等がPASSすることは想定しません。

## 工程と独立検査

```mermaid
flowchart LR
  R[Requirements] --> A[Architecture: 11設計書]
  A --> G[独立Assurance・設計Gate]
  G --> I[Implementation]
  I --> U[Unit Test]
  U --> T[Integration Test]
  T --> F[FULL Assurance]
  F --> H[開発終了後: Human Acceptance / Evaluation]
```

各工程でProducer→Validator→Quality/Security/Traceability→工程判定を実施します。
親だけが委譲・無効化・再検査を行います。専門Agent同士を直接呼び出しません。
初回失敗0＋最大3修正後の未解決継続と品質FAILを区別し、失敗をPASSへ変えません。

## 設計書

| 文書ID | 設計書 | 正本出力 |
| --- | --- | --- |
| DES-001 | システムアーキテクチャ | `docs/architecture/system-architecture.md` |
| DES-002 | 技術スタック | `docs/architecture/technology-stack.md` |
| DES-003 | データモデル | `docs/architecture/data-model.md` |
| DES-004 | コンポーネント設計 | `docs/architecture/component-design.md` |
| DES-005 | インターフェース契約 | `docs/architecture/interface-contract.md` |
| DES-006 | シーケンス図 | `docs/architecture/sequence-diagrams.md` |
| DES-007 | データフロー設計 | `docs/architecture/data-flow.md` |
| DES-008 | エラー処理設計 | `docs/architecture/error-handling.md` |
| DES-009 | 非機能設計 | `docs/architecture/non-functional-design.md` |
| DES-010 | テスト戦略 | `docs/architecture/test-strategy.md` |
| DES-011 | 実装タスク | `docs/architecture/implementation-task-list.md` |

元テンプレートの本文・見出し・固定表列を維持し、出力へ文書ID/状態/要件参照のメタデータを補います。
重要な方式・理由・制約は各設計書の既存欄で扱い、ADDRを別名で作りません。
詳細は[仕様と利用手順](docs/ai-sdlc/spec-driven-design.md)、[成果物対応表](docs/ai-sdlc/design-artifact-map.md)を参照してください。

## 維持する共通仕様

- 承認済みexpected-fr.txtを分母に、C12で全対象FRのコード到達と逆引きを検査
- DR/IFR主ID、SCR/UIRと親FR、要件・設計・TASK・実装/テストの実在参照
- 初回結合試験実施後と工程完了時のJSON項目表・実測PASS率、初回固定と完了履歴
- AI INITIAL/GAP_FILL、人の結合項目表入力の廃止、全計画項目分母の比較
- 品質・安全性・DB隔離・Automation・Regressionの閾値、共通3修正ループ
- 実JUnitと実行版hash、入力変更時の無効化と再検査、実験Git運用
- 人の受入表の準備/承認/凍結/実行と、Hidden Acceptanceの開発後隔離

## 差分と計測

ADDRのAgent/Skill入口・起動経路・request/result/handoffはありません。
要件→設計→実装の追跡へ切り替え、実装前のGateをArchitecture単独で完成させます。
C02/C03/C09だけをADDR固有の対象外とし、C04・C12は維持します。
計測開始はARCHITECTURE、ADDRの時間はnull/EXCLUDED_BY_PROFILEです。
旧設計/ADDRの内部ライブラリ・旧テンプレートとテストは共通検証の互換回帰用です。新Runの工程として使いません。

## 関連手順

- [設計・トレーサビリティ](docs/ai-sdlc/inline-traceability.md)
- [FR全件検査](docs/ai-sdlc/traceability-fr-runbook.md)
- [結合試験の二時点保存](docs/ai-sdlc/integration-test-snapshots.md)
- [共通修正ループ](docs/ai-sdlc/bounded-repair-loop.md)
- [実験計測](docs/ai-sdlc/experiment-measurement.md)
- [実験Git運用](docs/ai-sdlc/experiment-git-workflow.md)
- [人の受入表](docs/ai-sdlc/acceptance-sheet-input.md)
