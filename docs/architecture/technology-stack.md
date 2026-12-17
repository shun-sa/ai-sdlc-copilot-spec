---
document_type: SPEC_DESIGN
design_id: DES-002
title: 技術スタック
status: FINAL
applicability: APPLICABLE
related_requirement_ids: [FR-001, FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, FR-030, FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, FR-060, NFR-EN-01, NFR-EN-02, NFR-EN-03, NFR-EN-04, NFR-EN-05, NFR-EN-07, NFR-EN-08, NFR-EN-09, NFR-EN-10, NFR-EN-11, NFR-EN-12, NFR-SC-01, NFR-SC-11, NFR-OM-05, NFR-OM-06, NFR-US-01, NFR-US-02, NFR-US-05, NFR-US-06, NFR-US-07, NFR-US-09, NFR-LG-08, NFR-SC-15, NFR-SC-05, NFR-PF-07, NFR-PF-16, NFR-SC-08, IFR-001, NFR-SC-29]
---

# 技術スタック

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は明示マーカーで記録する。本書のFINAL時点で未確定事項はない。依存ライブラリの正確な版は実装時に app/requirements.txt で完全固定（==指定）し、本書の範囲を満たす版を選ぶ。

## 技術スタック／フレームワーク

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831554&cot=14)*

| 区分 | 技術 | Version | 用途 | 選定理由／制約 | 関連要件 |
| --- | --- | --- | --- | --- | --- |
| Language / Runtime | Python（公式コンテナイメージ python:3.12-slim） | 3.12系 | アプリケーション・管理コマンド・試験の実行環境 | 受領指定。サポート期限（2028-10）前に後継版へ更新する計画を README の運用手順に記載する | NFR-EN-01、NFR-EN-10 |
| Framework | Django | 5.2系（LTS） | 画面（テンプレートSSR）・URLルーティング・ORM・セッション・CSRF保護・パスワードハッシュ・管理コマンド | 受領指定。django.contrib.admin は導入しない（画面からのマスタ保守・管理者作成の手段を持たない）。django.contrib.auth はカスタム利用者モデルとパスワードハッシュ、django.contrib.sessions はDBセッションに用いる（SessionMiddleware は応答時の保存でセッション行が削除済みの場合に 400 を返さずログイン画面へ遷移させる派生クラス web の LoginStateSessionMiddleware に置き換える。DES-005 IF-028） | NFR-EN-09、NFR-SC-01、NFR-SC-15 |
| Framework | Django REST Framework | 3.15以上（Django 5.2対応版を固定） | Web API のビュー・Bearer認証クラス・権限クラス・例外ハンドラ・JSONレンダラ | 受領指定。既定の認証クラスはBearer用の1つのみ、既定のレンダラはJSONのみ（ブラウザ用APIビューは無効）、ページングはcore共通部品を用いる | NFR-EN-09、NFR-SC-05 |
| Storage | PostgreSQL（公式コンテナイメージ postgres:16） | 16系 | 主データストア（業務データ・監査ログ・セッション・APIトークン） | 受領指定。行ロック・部分一意インデックス・CHECK制約・シーケンス・REPEATABLE READ の読取り専用トランザクション（照会の単一スナップショット）・LOCK TABLE（初期データ一括投入の --reset 中の更新停止）を利用する。TRUNCATE は同時実行中のスナップショットから空に見える（MVCC非安全）ため業務処理では使わない。DBのタイムゾーン設定に依存せず timestamptz で保存する | NFR-EN-02、NFR-EN-04、NFR-PF-07、FR-060 |
| Storage | psycopg（psycopg[binary]） | 3.2系 | DjangoのPostgreSQLドライバー | Django 5.2 が対応するドライバー。LGPLであり非配布のサーバー利用で条件を満たす | NFR-EN-02、NFR-EN-12 |
| Framework | gunicorn | 23系 | WSGIアプリケーションサーバー（検証環境・本番で共通） | Django付属の開発用サーバーを使わない。ワーカー数・スレッド数は環境変数で変更でき、プログラム変更なしに処理能力を増強できる | NFR-EN-08、NFR-PF-16 |
| Framework | WhiteNoise | 6系（Django 5.2対応版） | 同梱静的ファイル（CSS・JavaScript）の配信 | 外部CDN・別Webサーバーなしで静的ファイルを配信できる | NFR-EN-05、NFR-US-01 |
| Test Framework | pytest、pytest-django | pytest 8系、pytest-django 4.9以上 | 単体・結合の自動試験（ファイル名 test_*.py） | 受領指定。pytest-django の試験用DB作成機能で、利用中DBとは別の使い捨てデータベースを作る。試験専用の依存として app/requirements-test.txt に固定する | NFR-OM-06 |
| Test Framework | coverage.py | 7系 | 単体試験の分岐カバレッジ計測（--branch） | 単体試験ポリシーの閾値（命令・分岐・関数・行 各80%）を計測する。共通Runnerの実行を coverage run --branch で計測する。試験専用の依存として app/requirements-test.txt に固定する | NFR-OM-06 |
| Test Framework | ruff | Python 3.12 対応版（0.8以上） | 静的解析（PEP 8 相当の規約・未使用コード等） | 受領指定。設定は app/pyproject.toml に置き、指摘0件を完了条件とする | NFR-EN-11 |
| Test Framework | Playwright for Python（PyPI パッケージ playwright。pytest-playwright は使わない） | 1.49以上（実装時点の安定版を app/requirements-test.txt で==固定） | 結合試験のブラウザ自動化。test-execution-scope.json で FUNCTIONAL に分類された画面の非機能（対応ブラウザ・対応端末・表示領域1280×720・キーボード操作・確認ダイアログ・アクセシビリティ）を実ブラウザで検証する（DES-010 の Integration / Browser） | 試験専用の依存とし、製品の app/requirements.txt と app/Dockerfile のイメージに含めない。ブラウザは試験実行ホスト（Windows 11 PC）にインストール済みの Google Chrome・Microsoft Edge 安定版を channel="chrome"／"msedge" で起動し、playwright install によるブラウザ本体の取得を行わない。Playwright のドライバーはパッケージに同梱されるため、試験の実行中に外部へ接続しない（NFR-EN-05）。Apache-2.0 ライセンス（NFR-EN-12）。共通試験基盤の browser_context が Playwright の Browser を受け取る形と一致する。pytest-playwright は CLI オプションでブラウザを選ぶ方式で、共通Runner の明示ノード実行と channel のパラメータ化を fixture で行う方式に合わないため使わない。代替案 Selenium は WebDriver の取得・版管理が必要なため採用しない | NFR-US-01、NFR-US-02、NFR-US-05、NFR-US-06、NFR-US-07、NFR-US-09、NFR-LG-08、NFR-EN-05、NFR-EN-12 |
| Test Framework | tzdata | 実装時点の版を app/requirements-test.txt で==固定 | Windows の試験実行ホストで Python の zoneinfo が Asia/Tokyo を解決するためのタイムゾーンデータ | 試験専用（Linux の app イメージはOSのタイムゾーンデータを使う）。試験と製品で同じ Asia/Tokyo の日時処理にする | NFR-EN-04 |
| Test Framework | OWASP ZAP（コンテナイメージ zaproxy/zap-stable。RepoDigest は共通契約 .github/dynamic-security-policy.json で固定） | 2.17.1（固定イメージの同梱版。authhelper add-on を含む） | 動的脆弱性診断（DES-010 の Dynamic Security）。全インストール済みルールの能動＋受動診断、native 認証（画面はフォーム認証と Cookie、API は JSON 認証と Bearer ヘッダーのセッション管理） | 共通契約で版・設定を固定し本システムでは変更しない。同梱の Anti-CSRF 機能は1要求につき既知のトークン1件だけを再取得するため、CSRF トークンと送信トークン（CMP-015）の両方を要する画面の更新POSTには使えず、試験側のDAST送信トークン再取得中継（app/tests/dast 配下。Python 標準ライブラリだけで実装し追加依存なし）で要求ごとに両トークンを再取得する。購入者の画面・API の job では、同じ中継の job 区分ごとの受付が要求を1件ずつ処理し、試験側の診断状態復元サービス（app/tests/dast 配下。構築済みの app イメージの Python と Django を流用し追加依存なし、診断専用DBだけに接続）が要求の前後でカート・注文確定の診断データを定義状態へ戻す（DES-010「テスト設計方針」の動的診断の実施方式）。製品イメージ・app/requirements.txt・app/requirements-test.txt に含めない | NFR-SC-29 |
| Runtime | Docker Compose | Compose Specification 対応版 | app・db の2サービスの構築・起動 | 受領指定。docker compose up -d の1回で両サービスを起動する。app は db の healthcheck 完了を待つ | NFR-EN-03、NFR-OM-05 |
| Frontend | HTML5・CSS・素のJavaScript（同梱ファイル） | 外部ライブラリなし | 画面の表示・確認ダイアログ・送信ボタンの無効化 | SPA・ビルド工程・外部CDNを使わない。対象ブラウザは Chrome・Edge 最新版、画面幅1280px以上 | NFR-EN-05、NFR-US-01、NFR-US-02 |

## 互換性・禁止事項

- 依存ライブラリは app/requirements.txt に完全固定（==指定）し、docker compose build 時にのみ取得する。起動・動作・自動試験の実行時に外部へ接続しない（NFR-EN-05）。
- 試験専用の依存（pytest、pytest-django、coverage.py、Playwright for Python、tzdata）は app/requirements-test.txt に完全固定（==指定）して分離し、試験実行ホストの仮想環境へ導入するときだけ取得する。app/Dockerfile はこのファイルをインストールせず、製品イメージに試験専用の依存・ブラウザを含めない。ruff は受領指定の Lint コマンド（docker compose exec app ruff check .）を app コンテナで実行するため app/requirements.txt に含め、試験実行ホストにも同じ版が導入される。
- AGPL・ライセンス不明の依存を追加しない。依存一覧とライセンスを README に記載する（NFR-EN-12）。リリース前に依存ライブラリを既知脆弱性情報と照合し CVSS 7.0以上を0件にする（NFR-SC-11。結果は静的セキュリティ検査として記録する）。
- 外部CDN・Webフォント・外部画像・外部スクリプトを画面から参照しない。テンプレート・静的ファイルに http:// または https:// で始まる外部URLを記述しない（NFR-EN-05、画面要件 2.5）。
- Django付属の開発用サーバー（runserver）を compose.yaml・Dockerfile の起動コマンドに使わない（NFR-EN-08）。
- django.contrib.admin・ブラウザ用のDRF APIビュー（BrowsableAPIRenderer）・DRFのSessionAuthentication／TokenAuthentication を有効にしない（NFR-SC-15、NFR-SC-05、NFR-SC-08）。
- 特定のサーバーOS固有の機能に依存しない（NFR-EN-07）。コンテナ内のタイムゾーンは TZ=Asia/Tokyo、Django は TIME_ZONE='Asia/Tokyo'・USE_TZ=True、DBクライアント文字コードは UTF-8 とする（NFR-EN-04）。
- パスワードハッシュはDjango標準の PBKDF2PasswordHasher（ソルト付き、Django 5.2 既定の反復回数）を第一とし、試験設定でも高速化のための弱いハッシュへ置き換えない（NFR-SC-01）。
- 実在の決済サービスのSDK・HTTPクライアントを依存に含めない（IFR-001）。
- 採用製品のサポート期限（Django 5.2 LTS 2028-04、Python 3.12 2028-10、PostgreSQL 16 2028-11）を README の運用手順に記載し、期限前に後継版へ更新する（NFR-EN-10。更新作業自体は将来運用）。
