---
document_type: SPEC_DESIGN
design_id: DES-001
title: システムアーキテクチャ
status: FINAL
applicability: APPLICABLE
related_requirement_ids: [FR-001, FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, FR-030, FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, FR-060, IFR-001, NFR-EN-01, NFR-EN-02, NFR-EN-03, NFR-EN-05, NFR-EN-08, NFR-EN-09, NFR-SC-02, NFR-SC-03, NFR-SC-05, NFR-SC-07, NFR-SC-08, NFR-SC-09, NFR-PF-07, NFR-PF-16, NFR-PF-17, NFR-OM-05, NFR-OM-06, NFR-OM-17, NFR-US-10, NFR-US-07, NFR-US-01, NFR-SC-19, NFR-SC-18, NFR-SC-24, NFR-SC-10, NFR-SC-06, NFR-OM-01, NFR-OM-11, NFR-OM-18, NFR-SC-22, NFR-OM-04, NFR-SC-15]
---

# システムアーキテクチャ

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は明示マーカーで記録する。本書のFINAL時点で未確定事項はない（要件側の仮決めは reports/requirements/input-mapping.md 5章の内容を前提として適用し、要件の意味は変更しない）。

## アーキテクチャ概要

- アーキテクチャスタイル: 単一Djangoプロジェクト（app/）のモジュラーモノリス。提示層（画面SSR：CMP-001、Web API：CMP-002）→ アプリケーションサービス層（CMP-003、CMP-005、CMP-006、CMP-008、CMP-009、CMP-011）→ ドメイン規則（金額計算 CMP-007、注文状態遷移表）→ 永続化（Django ORM／PostgreSQL：CMP-014）のレイヤード構成とし、横断機能（CMP-004 アクセス制御、CMP-012 監査ログ、CMP-013 横断基盤、CMP-015 二重送信ガード）を各層から利用する。決済サービス（模擬）はPort/Adapterで分離した同一プロセス内コンポーネント（CMP-010）とする。各コンポーネントの責務と依存は DES-004 を正本とする。
- システム境界: 来訪者・購入者・管理者が利用する画面14種（SCR-001〜SCR-010、SCR-101〜SCR-103、SCR-901）、同じ機能を提供するWeb API 24操作（ベースパス /api、管理者用 /api/admin。契約は DES-005 の IF-001〜IF-025）、運用者がappコンテナ内で実行する初期データ一括投入コマンド（FR-060、IF-027）、本システム内の決済サービス（模擬）への決済要求（IFR-001、IF-026）。メール送信・配送業者・会計・実在の決済サービスとは接続しない（external_interface_requirements.md 1.3）。FR-026 は独立した入口を持たず、カート系・注文確定の処理から呼び出す。
- 技術アプローチ／パターン: 画面とWeb APIは同一のアプリケーションサービス関数を直接呼び出し、業務規則・判定順序・通知内容を共有する（画面がHTTP経由でAPIを呼ぶ構成にはしない）。画面はDjangoテンプレートのSSRと同梱の最小JavaScript（確認ダイアログ・二重送信抑止）、APIはDjango REST Frameworkの APIView と共通例外ハンドラで構成する。更新処理は明示的な transaction.atomic 境界・行ロック（SELECT FOR UPDATE）・DB制約で逐次実行と同じ結果を保証し、照会処理は REPEATABLE READ の読取り専用トランザクションで単一時点のデータを返す（DES-009、DES-006、本書 設計根拠「照会の一貫性」）。
- 対象プラットフォーム: Docker Compose の2サービス（app：Python 3.12・Django 5.2 LTS・gunicorn、ポート8000／db：PostgreSQL 16、ポート5432、名前付きボリューム）。タイムゾーン Asia/Tokyo、文字コード UTF-8。利用端末はPCの Google Chrome・Microsoft Edge 最新版、画面幅1280px以上（技術の正本は DES-002）。
- 主要なアーキテクチャ制約: 外部インターネット・外部CDNに依存しない（NFR-EN-05）。秘密情報は環境変数で与え、.env はリポジトリに含めない（NFR-SC-07）。本番基盤固有の機能に依存しない（NFR-EN-03）。Django付属の開発用サーバーを使わない（NFR-EN-08）。実在の決済サービス・外部APIへの接続処理を実装しない（IFR-001）。要件にない機能（機能要件 2.3 の対象外機能）を実装しない。検証用の時計変更・障害注入は検証環境の設定でのみ有効化し、本番設定では起動時に無効を強制する（NFR-OM-06、NFR-OM-17）。
- 関連要件ID: 機能要件定義書 FR-001〜FR-060（expected-fr.txt の26件）、外部IF要件 IFR-001、非機能要件 NFR-EN-01・NFR-EN-02・NFR-EN-03・NFR-EN-05・NFR-EN-08・NFR-EN-09・NFR-SC-02・NFR-SC-03・NFR-SC-05・NFR-SC-07・NFR-SC-08・NFR-SC-09・NFR-PF-07・NFR-PF-16・NFR-PF-17・NFR-OM-05・NFR-OM-06・NFR-OM-17・NFR-US-10、受領済みプロジェクト指定（inputs/minicommerce/provided-project-constraints.md 2章）。

## アーキテクチャ図

```mermaid
flowchart LR
  Visitor["来訪者・購入者・管理者（PCブラウザ）"]
  ApiClient["Web API 利用者（Bearer認証）"]
  Operator["運用者（appコンテナ内でコマンド実行）"]
  subgraph Compose["Docker Compose（検証環境）"]
    subgraph App["app サービス（gunicorn + Django 5.2）"]
      MW["CMP-013 横断基盤（X-Request-ID・JSON Linesログ・例外変換・時計）"]
      WEB["CMP-001 画面提示層（SSR・CSRF・セッション）"]
      API["CMP-002 Web API提示層（/api・/api/admin）"]
      ACL["CMP-004 アクセス制御（操作ID別方針表）"]
      GUARD["CMP-015 二重送信ガード"]
      SVC["アプリケーションサービス CMP-003・CMP-005・CMP-006・CMP-008・CMP-009"]
      PRICE["CMP-007 金額計算（FR-026）"]
      AUDIT["CMP-012 監査ログ記録"]
      PAY["CMP-010 決済サービス（模擬）IF-026"]
      SEED["CMP-011 初期データ一括投入 IF-027"]
      ORM["CMP-014 永続化（Django ORM）"]
    end
    DB[("db サービス PostgreSQL 16")]
  end
  Visitor -->|"HTTP（本番はHTTPS）画面要求・フォームPOST"| MW
  ApiClient -->|"HTTP JSON（本番はHTTPS）"| MW
  MW --> WEB
  MW --> API
  WEB --> ACL
  API --> ACL
  WEB --> GUARD
  WEB --> SVC
  API --> SVC
  SVC --> PRICE
  SVC --> AUDIT
  SVC -->|"決済要求（注文番号・金額・通貨・模擬決済指示）"| PAY
  Operator -->|"manage.py load_initial_data"| SEED
  SEED --> AUDIT
  SEED --> ORM
  SVC --> ORM
  AUDIT --> ORM
  GUARD --> ORM
  ORM --> DB
  MW -->|"stdout（JSON Lines）"| LOGS["コンテナログ（アクセス・アプリ・エラー・外部連携・ジョブ）"]
```

## 設計根拠

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831544&cot=14)*

| 設計論点 | 採用方式 | 代替案 | 採用理由 | 関連要件・制約 |
| --- | --- | --- | --- | --- |
| アプリケーション構成・モジュール分割 | app/ 配下の単一Djangoプロジェクト（config）に、core・accounts・catalog・cart・orders・payments・operations・pricing・web・api のパッケージを置くモジュラーモノリス。業務Djangoアプリ間の依存方向は DES-004 の依存ルールで固定する | ①機能別マイクロサービス ②1つのDjangoアプリに全機能を集約 | 受領指定が単一Djangoプロジェクトを要求し、業務量（注文 平均100件/日）に対して分散構成の運用負担が見合わない。②は責務境界が曖昧になり、決済差替え（NFR-PF-17）の影響範囲を限定できない | NFR-EN-01、NFR-EN-09、NFR-PF-17、Steering 5章 Repository Layout |
| 画面とAPIの業務規則の共有 | 両提示層は同一のアプリケーションサービス関数（DES-005 IF-029）を直接呼び、入力の正規化・検証・判定順序・エラー種別を共有する。画面側に業務規則を実装しない | ①画面がサーバー内部でHTTP経由のAPIを呼ぶ ②画面用・API用に個別実装 | ①は同一プロセス内で二重のシリアライズ・認証が発生し、セッション認証とBearer認証の境界が混在する。②は同一判定の保証ができない（FR-026、機能要件 7.9 の画面・API同一規則） | FR-026、FR-021〜FR-025、FR-030、Steering 5章 |
| 画面の実現方式 | Djangoテンプレートによるサーバーサイドレンダリング。CSS・JavaScriptは app 内の静的ファイルとして同梱しWhiteNoiseで配信する。JavaScriptは確認ダイアログと送信ボタン無効化に限る | ① SPAフレームワーク ②外部CDNのUIライブラリ | 受領指定がSSR・フロントビルドなしを求める。外部CDN依存は禁止（NFR-EN-05）。キーボード操作（NFR-US-07）をネイティブHTMLフォームで満たしやすい | NFR-EN-05、NFR-EN-09、NFR-US-01、NFR-US-07 |
| Web APIの実現方式 | Django REST Framework の APIView。入力は各サービスの検証関数で全項目を検証し、出力は提示用の変換関数で snake_case のJSONへ変換する。例外は共通例外ハンドラで受領指定のエラー形式へ変換する | ① DRFのModelSerializer・ViewSetで自動生成 ② Django標準ビューで独自実装 | ①は自動生成の検証メッセージ・判定順序が要件（全項目列挙、判定順 401→403→400→404→409）と一致しない。②は認証・例外・ページングの共通処理を自作する範囲が広い | NFR-EN-09、FR-001〜FR-045 の例外表、provided-project-constraints.md 2.1 |
| 画面のログイン状態 | Django標準セッション（DB保存、Cookie は HttpOnly・SameSite=Lax、本番は Secure）。ログイン時にセッションキーを再生成し、無操作30分は検証用時計を基準とするミドルウェアで切断する。SessionMiddleware は保存失敗時の扱いを定めた派生クラス（本表「ログイン状態の喪失時の画面応答」）に置き換える | ①署名付きCookieセッション ②画面でもBearerトークンを使用 | ①はサーバー側でログアウト・切断を強制できない。②はスクリプトからトークンを参照できる保存方法になりやすい（NFR-SC-19） | FR-002、FR-003、NFR-SC-09、NFR-SC-19 |
| Web APIのログイン状態 | ログイン時に256ビットの暗号学的乱数トークンを発行し、サーバー側はSHA256ダイジェストのみを保持する。有効期限は発行から24時間、ログアウトで失効時刻を記録する。DRFの認証クラスはBearerヘッダー用の1つだけを登録する | ① JWT（自己完結型トークン） ② DRF標準TokenAuthentication | ①はログアウト時の即時無効化に失効リストが必要になり利点がない。②は期限を持たず、トークン平文をDBに保持し、多重ログインを扱えない | FR-002、FR-003、NFR-SC-08、NFR-SC-18 |
| 認可の判定位置 | 操作ID（FR番号）ごとの許可区分表を core/access.py に1つだけ置き、API はDRFの権限クラス、画面はビューデコレーターがこの表で 401／403 を判定する。所有者の判定は各サービスの検索条件（購入者IDで絞り込み）で行い、不一致は対象なしとする。表に無い操作は拒否する | ①各ビューに個別に条件を記述 ②画面の表示制御のみ | ①は判定漏れを静的に検出できない。②は直接要求で回避できる。単一の表を用いると全URLが表に登録済みかを試験で網羅確認できる | NFR-SC-03、NFR-SC-24、FR-031、FR-033、FR-034 |
| 他サイトからの要求の対策 | 画面の全POSTフォーム（会員登録・ログインを含む）にDjango標準のCSRF保護（CsrfViewMiddleware）を適用する。更新操作はPOSTのみとしGETでは実行しない。APIはBearerヘッダー認証のみでCookieを認証に使わないため対象外とし、API配下でセッション認証を受け付けない | ① APIにもCSRFトークンを要求 ② SameSite属性のみで防御 | ①はヘッダー認証のAPIでは攻撃経路がなく利用者負担だけが増える。②は旧ブラウザ・同一サイト内の経路で不十分 | NFR-SC-05 |
| トランザクション・同時実行制御 | 更新系のサービス関数は PostgreSQL の READ COMMITTED と SELECT FOR UPDATE による行ロックを用いる。ロック順序は要求者の利用者行（FOR KEY SHARE）→カート→在庫単位（ID昇順）、要求者の利用者行→注文→在庫単位（ID昇順）に固定する。利用中カート1件・承認の決済記録1件・メールアドレス一意等はDB制約でも保証する。照会系のサービス関数は core/db.py の read_snapshot()（REPEATABLE READ・READ ONLY の読取り専用トランザクション）の中で実行し、総件数（COUNT）・ページ（LIMIT/OFFSET）・関連の一括取得（prefetch）を同じスナップショットから返す（照会の一貫性の行を参照） | ① SERIALIZABLE分離レベルと再試行 ②バージョン列による楽観ロック | ①は直列化失敗時の再試行で応答が業務エラーと異なる経路になる。②は競合を専用エラーで返すことになり、競合専用エラーを設けない要件（機能要件 7.4）に反する | FR-021〜FR-025、FR-030、FR-031、FR-034、FR-043〜FR-045、NFR-PF-07、FR-060 |
| 照会の一貫性（初期データ一括投入との同時実行） | ①照会系サービス関数（IF-029 の get_me、list_categories、search_products、get_product、list_skus_admin、list_suppliers、list_my_orders、get_my_order、search_orders_admin、get_order_admin）は read_snapshot() の最初の文で SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY を発行し、関数内の全問合せを1つのスナップショットで実行する。ログインを要する照会（管理者向けの list_skus_admin・list_suppliers・search_orders_admin・get_order_admin を含め、全て actor を受け取る）はスナップショット内の最初の問合せで要求者の利用者行の存在を確認し、--reset で削除済みなら認証エラーとする。既に atomic ブロックの内側（更新系サービスの応答組立て）で呼ばれた場合は外側のトランザクションに参加する ②初期データ一括投入（IF-027）は全件を1トランザクションで確定し、--reset では LOCK TABLE（EXCLUSIVE モード：読取りは妨げず更新・行ロックを待たせる。accounts_user を先頭にロック）で対象テーブルの更新を止めてから、子→親の固定順の DELETE で削除する。TRUNCATE は使わない ③ログインを要する更新系サービス関数とログイン・ログアウトは、トランザクションの最初の文で要求者（ログインは照合対象）の利用者行を FOR KEY SHARE で取得し（投入中はここで投入の確定を待つ。Django ORM の select_for_update は FOR KEY SHARE を生成できないため、accounts.services の固定文を Manager.raw で実行し、利用者ID・メールアドレスはパラメータで渡す：DES-009 Security の許可生SQL⑥）、--reset で削除済みなら認証エラーとする。この文より前にDBを読まないため、削除済みの要求者は対象なし・業務エラーより先に認証エラーになる ④画面の要求で応答時のセッション保存が削除済みのセッションに当たった場合は、Django 標準の 400 ではなくログイン状態の喪失として SCR-004 へ遷移させる（本表「ログイン状態の喪失時の画面応答」） | ① READ COMMITTED のまま照会（文ごとにスナップショットが変わり、COUNT とページ・関連取得が投入の前後に分かれる） ②照会と投入を共有／排他の advisory lock で相互排他（照会が投入の完了まで待たされ、REPEATABLE READ と併用するとロック待ちの前にスナップショットが確定して効果がない） ③ SERIALIZABLE（読取り専用でも直列化失敗と再試行が起こり得る） ④--reset で TRUNCATE（MVCC非安全で、開始済みのスナップショットからは削除後の空テーブルが見え、投入途中の状態を返し得る） ⑤更新系の要求者の確認を最初の業務行（カート行・注文行）のロックの直後に行う（ロック前に在庫単位等を読む関数では削除済みの要求者に 404 を返し得る。またログインを要する更新が業務テーブルを先にロックすると、投入のテーブルロックとの取得順が逆転してデッドロックし得る） | FR-060 6.26.9「投入中の照会は投入前または投入後のいずれかの状態を返す」を、照会を待たせずに満たす。REPEATABLE READ の読取り専用トランザクションは更新しないため直列化失敗が起きず、再試行の経路を持たない。DELETE はMVCCで削除前の行を既存スナップショットに残すため、投入の確定前に開始した照会は投入前、投入確定後に開始した照会は投入後の状態だけを読む。EXCLUSIVE ロックは更新中の要求の確定を待ってから削除を始め、削除中に開始した更新は投入の確定後の状態で判定されるため、逐次実行と同じ結果になる。ログインを要する更新・ログインは全て accounts_user の行ロックを最初に取り、投入は accounts_user を最初にロックするため、両者の間でロック取得順が逆転せずデッドロックが起きない。管理者向け照会も要求者を確認するため、削除前のログイン状態の管理者に投入後の利用者情報を返さない | FR-060、FR-002、FR-003、FR-004、FR-010、FR-011、FR-012、FR-032、FR-033、FR-040、FR-041、FR-042 |
| ログイン状態の喪失時の画面応答 | Django の SessionMiddleware を派生クラス web/middleware.py の LoginStateSessionMiddleware に置き換え、応答時のセッション保存が更新0件で失敗し（UpdateError／SessionInterrupted）、かつ当該セッション行が存在しない場合（--reset によるセッション削除、同じセッションの別要求によるログアウト）は、ビューの応答を破棄して未ログインの新しいセッションを発行し、ログインを要する画面・操作は SCR-004（認証エラーの文言、next は元画面のGETパス）へ302、来訪者も可の画面はビューの応答を維持する。サービスの AuthenticationRequired（要求者の利用者行の削除）も同じ扱いとする。行が存在する保存失敗（DB障害）は 500 とする（DES-005 IF-028、EC-029） | ① Django 標準のまま（SessionInterrupted による 400 Bad Request。IF-028 に定義のない応答で、照会は投入前・投入後のどちらの画面でもなく、更新は認証エラーにならない） ②最終操作時刻をセッション外で管理（署名付きCookie は利用者が古い値を再送して無操作切断を回避でき、別テーブルは同じく --reset で削除されるため保存失敗の扱いが移るだけ） ③ --reset で django_session を削除しない（セッション内の利用者IDの不存在で未ログイン扱いにできるが、APIトークンは削除するのに画面のログイン状態だけ残り扱いが分かれ、同じセッションの並行ログアウト時の 400 も残る） ④保存失敗時に投入前の内容の画面を返し Cookie だけ削除する（ログインを要する画面で削除済みのログイン状態に対して個人情報を含む応答を返し、EC-024 の認証エラー（SCR-004）と一致しない） | 投入の確定を待った応答を、逐次実行で投入の後に処理した場合（削除前のログイン状態は認証エラー＝SCR-004）と同じにし、400 という要件に無い応答をなくす。最終操作時刻の保存（無操作30分切断、NFR-SC-09）はサーバー側のセッションのまま維持できる。保存失敗後に行の有無を確認するため、DB障害を認証エラーと誤認しない | FR-060、FR-003、FR-020〜FR-045、NFR-SC-09 |
| --reset の削除対象の所有と依存 | 削除対象テーブルの所有アプリ（accounts・catalog・cart・orders・web）が AppConfig.ready() で core.reset のレジストリへ（削除順位、モデル）を登録し、CMP-011 はレジストリから得たモデルを accounts_user 先頭の LOCK TABLE（登録済みモデルの db_table を接続の quote_name で引用した固定の識別子のみの文）でロックし、削除順に ORM（QuerySet.delete()）で削除する。登録集合が全対象と一致することを実行時に検証する（DES-004 依存ルール） | ① operations が web の FormSubmission を直接 import して削除（業務アプリから web への依存禁止に反する） ② web_formsubmission を生SQLの DELETE で削除（生SQLを固定文に限る DES-009 Security の方針に反し、テーブル名の変更に追随しない） ③画面送信トークンのモデルを core へ移す（二重送信防止は画面提示層の責務であり、CMP-013 にDBの所有を持ち込むことになる） | 依存ルール（業務アプリから web・api への依存禁止、operations への依存禁止）と生SQLの限定を同時に満たし、削除対象の追加漏れを実行時の一致検証と単体試験で検出できる | FR-060、NFR-OM-04、NFR-SC-04 |
| 決済サービス（模擬）の連携方式 | 決済要求を PaymentGateway インターフェース（IF-026）で抽象化し、既定実装 MockPaymentGateway を同一プロセスで呼ぶ。呼出しは専用スレッドで実行し、応答待ちを10秒で打ち切る。自動再送しない。実装クラスは設定値で切替え、注文・在庫・金額・状態遷移の処理は変更不要とする | ①模擬機能を別コンテナのHTTPサービスにする ②支払処理内に模擬判定を直接記述 | ①はCompose構成が app・db の2サービスという指定に反する。②は実決済への差替え時に注文処理の変更が必要になる | IFR-001、FR-031、NFR-PF-17、NFR-EN-05 |
| エラー処理の統一 | 業務例外階層（DES-008）を各サービスが送出し、API は共通エラー形式、画面は項目近傍・画面上部・SCR-901 へ振り分ける。内部情報は応答に含めずエラーログへ記録する | 各ビューで個別に変換 | 判定順序と通知内容を画面・APIで一致させ、内部情報の露出（NFR-SC-10）を一箇所で防ぐため | NFR-SC-10、FR-001〜FR-060 の例外表 |
| ログ出力方式 | 標準loggingのJSON Lines形式（1行1イベント、UTF-8）を標準出力へ出す。項目は許可リスト方式で出力し、要求本文・Authorizationヘッダー・検索条件を出力しない。監査ログはDBへ別に記録する | ①ファイル出力 ②外部ログサービスへ送信 | コンテナ実行で収集手段を本番基盤へ委ねられ、外部接続を必要としない（NFR-EN-05）。許可リスト方式で禁止項目の混入を防ぐ（NFR-SC-06） | NFR-OM-01、NFR-OM-11、NFR-OM-18、NFR-SC-06、NFR-SC-22 |
| 試験容易性の仕組み | 業務処理の現在時刻は core/clock.py の now() からのみ取得し、試験時のみ設定できる上書き値を持つ。決済模擬の遅延・接続不可・応答不正と、注文確定途中の障害は core/testhooks.py の設定で注入する。いずれも試験フックが有効な場合（MC_TEST_HOOKS_ENABLED=true かつ MC_ENVIRONMENT が production 以外、または試験設定 config.settings_test）だけ機能し、MC_ENVIRONMENT 未設定は production とみなして有効化を起動時に拒否する（既定値は DES-009 Maintainability の環境変数の既定値） | ①試験コードでdatetimeを全体置換 ②試験専用のビルドを作成 | 全体置換は製品の時刻処理と試験の時刻が乖離しやすい。専用ビルドは同一構成の再現性を損なう。共通試験基盤の ClockController（明示的なgetter／setter）と整合させる | NFR-OM-06、NFR-OM-17 |
| 画面の二重送信防止 | 更新フォームごとにワンタイムの送信トークンを発行し、POST受付時にDBの一意制約で1回だけ処理する（CMP-015）。処理中の重複要求は先行要求の完了を待って同じ結果画面へ誘導する。クライアント側でも送信ボタンを無効化する | ① JavaScriptのボタン無効化のみ ②セッション内フラグ | ①はブラウザ操作・直接送信で回避できる。②はセッション保存が並行要求で原子的でない | NFR-US-10、FR-001〜FR-003、FR-021〜FR-025、FR-030、FR-031、FR-034、FR-043〜FR-045 |
| 実行環境・設定 | compose.yaml に app・db の2サービスを定義し、db の healthcheck 完了後に app を起動する。設定値は環境変数（.env から読込み）で与え、.env.example は実値を持たない。環境変数が未設定の場合は安全側の既定値（DEBUG 無効、試験フック無効、Secure Cookie 有効、MC_ENVIRONMENT 未設定は production 扱い、秘密鍵・DBパスワードは既定値なしで起動拒否）とする（DES-009 Maintainability の環境変数の既定値）。app は gunicorn で起動する | ① Django開発用サーバーで起動 ②設定値をsettings.pyへ直書き ③未設定時に開発向けの既定値（DEBUG 有効等）を使う | NFR-EN-08 で開発用サーバーは本番禁止であり、検証環境も同じ構成にして差異を減らす。直書きは秘密情報の混入と環境差の変更にプログラム変更が必要になる。③は本番で環境変数を設定し忘れた場合に開発用の機能が有効になる（非機能要件 8.2 のセキュリティ設定の不備） | NFR-OM-05、NFR-OM-17、NFR-SC-07、NFR-SC-10、NFR-EN-03、NFR-EN-08 |
| 初期データ一括投入の起動手段 | Django管理コマンド load_initial_data（UTF-8のJSON定義ファイル、--reset 任意）。画面・APIのURLには登録しない | ①管理画面からのアップロード ② SQLスクリプト | 画面・APIから起動させない要件を満たし、検証・監査ログ・全件取消を業務ルールとして実装できる。SQLでは違反の全件列挙・監査ログ記録が困難 | FR-060、NFR-OM-04、NFR-SC-15 |
| 処理能力の増強 | アプリは状態を持たない（ログイン状態・カートはDB保持）。gunicorn のワーカー数を環境変数で変更し、appのレプリカ追加でも利用者の状態を失わない | プロセス内メモリにセッション・カートを保持 | 構成追加のみで2倍の業務量へ対応できる（NFR-PF-16）。メモリ保持は増強時に状態を失う | NFR-PF-16 |
