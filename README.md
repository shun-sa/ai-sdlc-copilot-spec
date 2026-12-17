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


---

# MiniCommerce 検証環境・運用手順（app/）

<!-- trace: DES-002, DES-009, DES-010, IF-027 -->

MiniCommerce は app/ 配下の単一 Django プロジェクト（Python 3.12・Django 5.2 LTS・Django REST Framework・PostgreSQL 16）です。
Docker Compose の app・db の2サービスで動作し、画面（http://localhost:8000/）と Web API（http://localhost:8000/api/...）を提供します。
本環境は稼働確認専用です。決済・出荷は模擬であり、実際の支払・商品発送は行いません。

## 1. .env の作成

`.env` はリポジトリに含めません（`.gitignore` で除外）。`.env.example` を複製して空欄の値を設定します。

```text
copy .env.example .env        # Windows（macOS/Linux は cp .env.example .env）
python -c "import secrets; print(secrets.token_urlsafe(50))"   # DJANGO_SECRET_KEY に設定する値を生成
python -c "import secrets; print(secrets.token_urlsafe(24))"   # POSTGRES_PASSWORD に設定する値を生成
```

## 2. 構築・起動・停止

| 目的 | コマンド（リポジトリルートで実行） | 備考 |
| --- | --- | --- |
| 構築 | `docker compose build` | 依存の取得はこの時だけ外部へ接続する |
| 起動 | `docker compose up -d` | db の healthcheck 完了後に app が起動し、起動時に migrate（冪等）と静的ファイル収集を行ってから gunicorn を起動する |
| DB 初期化（Migrate） | `docker compose exec app python manage.py migrate` | 起動時にも実行される |
| 初期データ一括投入 | `docker compose exec app python manage.py load_initial_data seed/initial_data.json --reset` | 4章を参照 |
| 静的解析 | `docker compose exec app ruff check .` | 指摘0件が完了条件 |
| 停止 | `docker compose down` | DB のデータ（名前付きボリューム pgdata）は残る |
| DB ごと破棄 | `docker compose down -v` | 検証環境を作り直す場合のみ |

起動後、http://localhost:8000/ で商品一覧画面が表示されます。db のポート 5432 はホストのループバック（127.0.0.1）にだけ公開します。

## 3. 環境変数

設定値はすべて環境変数で与えます。未設定・空の場合は安全側の既定値を使い、禁止組合せでは起動を拒否します（ImproperlyConfigured）。

| 変数 | 用途 | 未設定時の既定値 | 起動を拒否する条件 |
| --- | --- | --- | --- |
| DJANGO_SECRET_KEY | Django の秘密鍵 | なし | 未設定 |
| DJANGO_ALLOWED_HOSTS | 受け付けるホスト名（カンマ区切り） | 空（全ホストを拒否） | － |
| DJANGO_DEBUG | デバッグ表示 | false | production で true |
| POSTGRES_DB／POSTGRES_USER | DB 名・DB 利用者 | minicommerce | － |
| POSTGRES_PASSWORD | DB パスワード | なし | 未設定 |
| DB_HOST／DB_PORT | DB の接続先 | localhost／5432（compose では db／5432） | － |
| MC_ENVIRONMENT | 実行環境の区分（production／verification／test） | production | 左記以外の値 |
| MC_TEST_HOOKS_ENABLED | 試験フック（時計の上書き・決済模擬の障害・注文確定途中の障害） | false | production で true |
| MC_SECURE_COOKIES | Cookie の Secure 属性 | true | production で false |
| GUNICORN_WORKERS／GUNICORN_THREADS | gunicorn のワーカー数・スレッド数 | 2／4 | － |
| PAYMENT_GATEWAY_CLASS | 決済ゲートウェイの実装クラス | payments.mock.MockPaymentGateway | － |

production（未設定を含む）では SECURE_SSL_REDIRECT・HSTS を有効にします。HTTP の検証環境は `.env` で `MC_ENVIRONMENT=verification`、`MC_SECURE_COOKIES=false` を明示します。
`DJANGO_ALLOW_ASYNC_UNSAFE` は製品設定・compose.yaml・.env.example・Dockerfile に含めず、ブラウザを使う結合試験の実行時の環境変数にだけ設定します。

## 4. 初期データ一括投入（FR-060）

```text
docker compose exec app python manage.py load_initial_data seed/initial_data.json [--reset]
```

- 位置引数は定義ファイル1件、オプションは `--reset`（監査ログ以外の全データを削除してから投入）のみです。
- 終了コード：成功 0、失敗 1、引数の誤り 2。成功・失敗とも監査ログ（initial_data_load）を1件記録します。違反は「データ名 行番号 項目名 理由」で全件表示し（値は表示しない）、何も投入しません。
- 定義ファイルは UTF-8（BOM 付き可）の JSON で、トップレベルのキーは users・suppliers・categories・products・skus・coupons です（docs/architecture/interface-contract.md IF-027）。
- 同梱の `app/seed/initial_data.json` は検証環境専用の架空データです。管理者の初期パスワードは管理者ごとに異なる架空の値です。**本番の管理者アカウント作成に流用しないでください。** 本番用の定義ファイルと初期パスワードは運用者がリポジトリ外で作成・保管し、リポジトリ・コンテナイメージ・ログに含めません。
- `--reset` は検証環境の初期化専用です。本番環境では実行しません。

## 5. 自動試験（試験実行環境）

単体・結合試験は Windows 11 PC のホスト上の Python 3.12 仮想環境で、共通 Runner により実施対象だけを実行します。

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r app/requirements.txt -r app/requirements-test.txt
.venv\Scripts\python -c "import playwright, django"
docker compose up -d db
python .github/run_scoped_tests.py --repo-root . --kind unit --spec reports/unit-test/scoped-command-spec.json
python .github/run_scoped_tests.py --repo-root . --kind integration --spec reports/integration-test/scoped-command-spec.json
```

- 依存の取得（pip install）は導入時だけ外部へ接続し、試験の実行中は外部へ接続しません。
- ブラウザは試験実行ホストにインストール済みの Google Chrome・Microsoft Edge 安定版を Playwright の channel="chrome"／"msedge" で起動します（`playwright install` は不要）。
- 試験設定は `config.settings_test`（`app/pytest.ini`）です。試験フックを自身で有効にし、`MC_ENVIRONMENT=production` が明示された環境では読込みを拒否します。DB の接続情報は環境変数（POSTGRES_DB・POSTGRES_USER・POSTGRES_PASSWORD・DB_HOST・DB_PORT）で与え、pytest-django が利用中DBとは別の試験用データベースを作成・破棄します。
- Windows のホストから compose の db へ接続する場合は `DB_HOST=127.0.0.1` を指定します（`localhost` は IPv6 の ::1 へ先に接続を試みて接続が遅くなるため）。
- 製品の app イメージには試験専用の依存（app/requirements-test.txt）を導入しません。

## 6. 保存期間経過データの手動削除（年1回）

アプリは自動削除の機能を持ちません。運用者が年1回、次の SQL を db コンテナで実行します（基準日は実行日。監査ログ・注文状態履歴の UPDATE は禁止されていますが DELETE は可能です）。

```text
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

```sql
BEGIN;
-- 注文関連（注文日時から7年：RET-10〜RET-14）
DELETE FROM orders_orderstatushistory WHERE order_id IN (SELECT id FROM orders_order WHERE ordered_at < now() - interval '7 years');
DELETE FROM orders_paymentrecord     WHERE order_id IN (SELECT id FROM orders_order WHERE ordered_at < now() - interval '7 years');
DELETE FROM orders_shippingaddress   WHERE order_id IN (SELECT id FROM orders_order WHERE ordered_at < now() - interval '7 years');
DELETE FROM orders_orderitem         WHERE order_id IN (SELECT id FROM orders_order WHERE ordered_at < now() - interval '7 years');
DELETE FROM orders_order             WHERE ordered_at < now() - interval '7 years';
-- 注文済カート（注文済日時から1年：RET-08・RET-09。利用中のカートは削除しない）
DELETE FROM cart_cartitem WHERE cart_id IN (SELECT id FROM cart_cart WHERE status = 'ordered' AND ordered_at < now() - interval '1 year');
DELETE FROM cart_cart     WHERE status = 'ordered' AND ordered_at < now() - interval '1 year';
-- 監査ログ（発生日時から1年：RET-15）
DELETE FROM accounts_auditlog WHERE occurred_at < now() - interval '1 year';
COMMIT;
```

## 7. リリース・切戻し・サポート期限

- リリース：`docker compose build` → `docker compose up -d`（起動時の migrate は冪等）。依存は完全固定のため、パッチ適用はイメージの再構築で行います。
- 切戻し：更新前のイメージと DB バックアップで戻します（バックアップ方式は本番基盤の選定後に決定）。
- サポート期限：Django 5.2 LTS 2028-04、Python 3.12 2028-10、PostgreSQL 16 2028-11。期限前に後継版へ更新します（更新作業は将来の運用）。

## 8. 依存ライブラリとライセンス

| 区分 | ライブラリ | 版 | ライセンス |
| --- | --- | --- | --- |
| 製品 | Django | 5.2.20 | BSD-3-Clause |
| 製品 | djangorestframework | 3.18.3 | BSD-3-Clause |
| 製品 | psycopg／psycopg-binary | 3.2.13 | LGPL-3.0-only（非配布のサーバー利用） |
| 製品 | gunicorn | 23.0.0 | MIT |
| 製品 | whitenoise | 6.12.0 | MIT |
| 製品（静的解析） | ruff | 0.17.7 | MIT |
| 製品（間接） | asgiref 3.14.0／sqlparse 0.6.1 | － | BSD-3-Clause／BSD |
| 試験専用 | pytest | 8.4.2 | MIT |
| 試験専用 | pytest-django | 4.11.1 | BSD-3-Clause |
| 試験専用 | coverage | 7.10.7 | Apache-2.0 |
| 試験専用 | playwright | 1.66.0 | Apache-2.0 |
| 試験専用 | tzdata | 2026.6 | Apache-2.0 |
| 試験専用（間接） | pluggy／iniconfig／packaging／Pygments／greenlet／typing_extensions／colorama | － | MIT／MIT／Apache-2.0 OR BSD-2-Clause／BSD-2-Clause／MIT AND PSF-2.0／PSF-2.0／BSD |

AGPL・ライセンス不明の依存は含みません。リリース前に依存ライブラリを公開脆弱性情報（pip-audit／OSV）と照合し、CVSS 7.0 以上を0件にします。