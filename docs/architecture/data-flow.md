---
document_type: SPEC_DESIGN
design_id: DES-007
title: データフロー設計
status: FINAL
applicability: APPLICABLE
related_requirement_ids: [FR-001, FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, FR-030, FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, FR-060, IFR-001, NFR-SC-06, NFR-SC-22, NFR-SC-24, NFR-OM-01, NFR-OM-11, NFR-OM-18, NFR-SC-01, NFR-SC-08, NFR-SC-09, NFR-SC-19, NFR-SC-23, NFR-SC-04, NFR-SC-05, NFR-LG-01, NFR-OM-04, NFR-OM-13, NFR-SC-10]
---

# データフロー設計

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は明示マーカーで記録する。本書のFINAL時点で未確定事項はない。各データの項目は DES-003、要求・応答の項目は DES-005 を正本とする。

## データフロー

```mermaid
flowchart LR
  Browser["ブラウザ（フォーム・HTML）"]
  Client["Web API 利用者（JSON）"]
  OperatorFile["運用者の定義ファイル（UTF-8 JSON）"]
  WEB["CMP-001 画面提示層"]
  API["CMP-002 Web API提示層"]
  ACC["CMP-003 会員・認証"]
  CAT["CMP-005 カタログ"]
  CART["CMP-006 カート"]
  PRICE["CMP-007 金額計算"]
  ORD["CMP-008 注文"]
  PAYS["CMP-009 支払"]
  GW["CMP-010 決済サービス（模擬）"]
  SEED["CMP-011 初期データ一括投入"]
  AUD["CMP-012 監査ログ記録"]
  CORE["CMP-013 横断基盤（X-Request-ID・ログ）"]
  DB[("PostgreSQL：業務データ・監査ログ・セッション・トークン")]
  STDOUT["標準出力（JSON Linesログ）"]
  Browser -->|"DF-001 DF-002 DF-004"| WEB
  Client -->|"DF-001 DF-002 DF-004"| API
  WEB --> ACC
  API --> ACC
  WEB --> CAT
  API --> CAT
  WEB --> CART
  API --> CART
  WEB --> ORD
  API --> ORD
  WEB --> PAYS
  API --> PAYS
  ACC -->|"DF-001 DF-002"| DB
  ACC -->|"DF-003"| AUD
  CAT -->|"DF-005"| DB
  CART -->|"DF-006"| PRICE
  CART -->|"DF-006"| DB
  ORD -->|"DF-007 DF-009 DF-010"| DB
  ORD -->|"DF-007"| PRICE
  PAYS -->|"DF-008 決済要求"| GW
  GW -->|"DF-008 決済応答"| PAYS
  PAYS -->|"DF-008"| DB
  OperatorFile -->|"DF-011"| SEED
  SEED -->|"DF-011"| DB
  SEED -->|"DF-003"| AUD
  AUD -->|"DF-003"| DB
  CORE -->|"DF-012 DF-013 DF-014"| STDOUT
  DB -->|"DF-005 DF-006 DF-010 照会結果"| WEB
  DB -->|"DF-005 DF-006 DF-010 照会結果"| API
```

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831526&cot=14)*

| Flow ID | データ | 入力元 | 出力先 | 契機 | 変換・処理 | 整合性／順序制約 | 関連要件 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DF-001 | 会員登録情報（メールアドレス・パスワード・氏名） | SCR-003 フォーム／IF-002 要求本文 | accounts_user | 会員登録の送信 | 前後空白除去、email 英小文字化、全項目検証、パスワードを PBKDF2 ハッシュへ変換（平文は保持しない）、role=buyer、registered_at=clock.now() | email 一意制約。パスワード・メールアドレス・氏名をログへ出力しない | FR-001、DR-001、NFR-SC-01、NFR-SC-06 |
| DF-002 | 認証情報とログイン状態（APIトークン・画面セッション） | SCR-004 フォーム／IF-003 要求本文、Authorization ヘッダー、セッションCookie | accounts_apitoken、django_session、応答本文（トークン平文は発行時の1回のみ） | ログイン・ログアウト・認証要の各要求 | email 正規化と、トランザクションの最初の文で照合対象の利用者行を FOR KEY SHARE で取得してからの照合。API はトークン平文を生成し SHA256 ダイジェストだけを保存。検証時は受信トークンのダイジェストで検索し期限・失効を判定。画面はセッションキーを再生成し last_activity を保存（応答時。保存時にセッション行が削除済みなら DES-005 IF-028 のログイン状態の喪失として未ログインの新しいセッションへ切り替える） | 1ログイン1トークン。失効は条件付き更新で1回。トークン・Cookie値をログへ出力しない。--reset で削除された利用者へトークン・セッションを発行しない（EC-031） | FR-002、FR-003、FR-004、NFR-SC-08、NFR-SC-09、NFR-SC-19 |
| DF-003 | 監査イベント（ログイン成功・失敗・ログアウト・初期データ一括投入） | CMP-003、CMP-011 | accounts_auditlog | 各イベントの発生時 | event_type・result・user_id（特定できない場合 NULL）・detail（投入件数のみ）を組み立てて追記 | 成功系は業務処理と同一トランザクション、失敗系は独立トランザクションで先に確定。メールアドレス・パスワード・トークン・個人情報を含めない。更新しない | FR-002、FR-003、FR-060、DR-015、NFR-SC-22、NFR-SC-23 |
| DF-004 | 画面フォーム・API要求の入力値 | ブラウザ／API 利用者 | IF-029 のサービス関数 | 全要求 | 提示層は生の値を dict で渡すだけ。正規化（前後空白除去：半角・全角スペース・タブ・改行）と検証はサービスが行う。CSRFトークン・送信トークンは画面提示層で検証して除去する | 検証は判定順 401→403→400→404→409 に従う。検証前の値で業務データを更新しない。NUL（U+0000）を含む値は DB の問合せ・登録に渡さない（DES-008、EC-032〜EC-037） | FR-001〜FR-045、NFR-SC-04、NFR-SC-05 |
| DF-005 | 商品分類・商品・在庫単位の照会結果 | catalog_* テーブル | SCR-001・SCR-002・SCR-101／IF-006〜IF-008・IF-020 | 一覧・詳細・在庫単位一覧の照会 | 分類の木の深さ優先整列、公開・在庫単位ありの絞込み、最低税抜価格の集計と税込価格（×110÷100 切捨て）の算出、在庫有無・低在庫の導出、ページング | 来訪者・購入者へ非公開商品と仕入先情報を返さない。並び順はコードポイント順・id で一意に決める。1回の照会の総件数・ページ・関連・集計は read_snapshot（REPEATABLE READ・READ ONLY）の同一スナップショットから求め、初期データ一括投入の実行中も投入前または投入後の一方だけを返す。管理者向けの在庫単位一覧・仕入先一覧はスナップショット内の最初の問合せで要求者の存在を確認する（EC-030） | FR-010、FR-011、FR-012、FR-040、FR-060、NFR-SC-24 |
| DF-006 | カート内容と金額内訳 | cart_cart・cart_cartitem・catalog_sku・catalog_coupon | SCR-005・SCR-006・共通表示（合計点数）／IF-009〜IF-014 | カート照会・カート操作 | 明細ごとに現在の税抜単価・明細金額・在庫数量を付与し、CMP-007 で小計・割引額・割引後小計・送料・消費税額・合計とクーポン適用可否・理由を算出 | カート行ロック下で更新。照会時点の価格と clock.now() で算出し、DBへ金額を保存しない | FR-020〜FR-026 |
| DF-007 | 注文（注文・注文明細・配送先・状態履歴）と在庫引当 | 利用中カート、配送先入力、在庫単位、クーポン | orders_* テーブル、catalog_sku.stock_quantity（減算）、cart_cart.status | 注文確定 | 配送先の正規化（郵便番号・電話番号のハイフン除去）、再判定、在庫減算、確定時刻で金額確定、注文番号採番、カート明細・在庫単位・商品の値を注文明細へ複写（line_no＝追加順）、クーポン内容を注文へ複写 | 1トランザクション（全成功か無変更）。ロック順 要求者の利用者行（FOR KEY SHARE）→カート→在庫単位（ID昇順）。Σ明細金額＝小計 | FR-030、FR-026、DR-010、DR-011、DR-012、DR-014 |
| DF-008 | 決済要求・決済応答・決済記録 | 注文（注文番号・合計）、模擬決済指示 | CMP-010、orders_paymentrecord、orders_order（paid）、orders_orderstatushistory | 支払 | 要求は注文番号・決済金額（注文の合計）・通貨 JPY・模擬決済指示だけで構成。応答の形式検証、承認は決済記録・支払済・履歴、否認・連携エラーは決済記録のみ | 個人情報を決済要求に含めない。承認の決済記録は1注文1件。否認・連携エラーの記録は業務エラー応答前にコミット | FR-031、IFR-001、DR-013、NFR-SC-24 |
| DF-009 | 注文状態の変更（キャンセル・出荷・配達完了）と在庫戻し | 注文、配送伝票番号、ログイン中の利用者 | orders_order、orders_orderstatushistory、catalog_sku.stock_quantity（キャンセル時に加算） | キャンセル・出荷登録・配達完了登録 | 遷移表による状態判定、日時の記録、キャンセル時は注文明細の数量を在庫へ加算 | 要求者の利用者行（FOR KEY SHARE）・注文行のロック後に判定。在庫戻しは1注文1回。決済記録は変更しない | FR-034、FR-043、FR-044、FR-045、DR-014 |
| DF-010 | 注文一覧・注文詳細の照会結果 | orders_* テーブル、accounts_user（管理者向けのみ） | SCR-007〜SCR-010・SCR-102・SCR-103／IF-017・IF-018・IF-021・IF-022 | 注文の照会、更新系の応答 | 購入者向けは本人の注文だけを返し決済記録・実行者IDを除外。管理者向けは購入者情報・決済記録・実行者IDを付与。操作可否を状態から導出 | 他の購入者の注文は存在しない場合と同じ扱い。個人情報は本人と管理者だけに返す。照会は read_snapshot の同一スナップショットで総件数・ページ・明細・履歴・決済記録を返し、購入者向け・管理者向けとも最初の問合せで要求者の利用者行の存在を確認する（投入後のスナップショットで削除前の要求者へ購入者情報を返さない。EC-030） | FR-032、FR-033、FR-041、FR-042、FR-060、NFR-SC-24、NFR-LG-01 |
| DF-011 | 初期データ（利用者・仕入先・商品分類・商品・在庫単位・クーポン） | 運用者が指定する定義ファイル | catalog_*・accounts_user（--reset 時は監査ログ以外の業務テーブルを事前に削除）、標準出力・標準エラー | 運用者のコマンド実行 | UTF-8 JSON 解釈、正規化、全件検証、業務キーによる参照の解決、パスワードのハッシュ化、各データを定義ファイルの記載順に登録（商品分類は記載順に id を払い出してから親を解決し、親が後に記載されていても記載順）、件数の集計 | 1トランザクション（全件取消し）。--reset の削除は、core.reset のレジストリに所有アプリが登録した削除対象を accounts_user を先頭に LOCK TABLE（EXCLUSIVE）した後に、子→親の固定順に ORM で DELETE（TRUNCATE は使わない）。違反通知に項目の値を含めない。同時実行は advisory lock で直列化。照会からは投入前か投入後の状態だけが見える | FR-060、NFR-OM-04、NFR-OM-13 |
| DF-012 | アクセスログ | 全HTTP要求 | 標準出力（JSON Lines） | 応答の送信時に1件 | timestamp（+09:00）、level、log_type=access、request_id、method、path（クエリ文字列を除く）、status、user_id（ログイン時）、duration_ms を許可リストで出力 | 要求本文・Authorization ヘッダー・Cookie・クエリ文字列・メールアドレス等を出力しない | NFR-OM-01、NFR-OM-11、NFR-SC-06 |
| DF-013 | アプリケーションログ・エラーログ・ジョブ実行ログ | サービス・例外ハンドラ・CMP-011 | 標準出力（JSON Lines） | 処理の開始・終了、業務エラー等の応答時、システムエラー・連携エラー・DB接続断の発生時、投入の実行ごと | 全種別に共通して timestamp（+09:00）、level、log_type、request_id、user_id（ログイン時。未ログイン・ジョブは null）を許可リストで出力する。log_type=application は加えて処理名・結果・エラー種別、log_type=error は加えてエラー種別（システムエラー・決済サービスとの連携エラー・DB接続断）と例外の種類と発生箇所（モジュール・関数・行）のみ（例外メッセージ・項目値・SQLのパラメータは出力しない）、log_type=job は加えて投入件数・違反のデータ名・行番号・項目と理由（値は出力しない） | 全行に request_id（ジョブは実行ごとの識別子）を付ける。user_id は利用者IDの整数のみで、メールアドレス・氏名等を出力しない | NFR-OM-01、NFR-OM-11、NFR-OM-18、NFR-SC-06、NFR-SC-10 |
| DF-014 | 外部連携ログと要求の識別子 | CMP-009、X-Request-ID ヘッダー | 標準出力（JSON Lines）、応答ヘッダー X-Request-ID | 決済要求の送信時・応答受信時（タイムアウト・応答不正を含む）、全要求 | log_type=integration に timestamp（+09:00）、level、request_id、order_number、amount、currency、result、transaction_ref（承認時）、duration_ms を出力。request_id は受信値を検証して引継ぐか生成し、contextvars で同一要求のすべてのログへ伝播する | 1件の支払要求に関するアクセス・アプリケーション・エラー・外部連携ログを request_id で抽出できる | IFR-001、FR-031、NFR-OM-18 |
