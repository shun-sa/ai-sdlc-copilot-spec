---
document_type: SPEC_DESIGN
design_id: DES-011
title: 実装タスク
status: FINAL
applicability: APPLICABLE
related_requirement_ids: [FR-001, FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, FR-030, FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, FR-060, NFR-EN-01, NFR-EN-02, NFR-EN-03, NFR-EN-04, NFR-EN-05, NFR-EN-08, NFR-EN-09, NFR-OM-05, NFR-OM-06, NFR-OM-17, NFR-SC-07, NFR-SC-10, NFR-US-01, NFR-US-06, NFR-OM-01, NFR-OM-11, NFR-OM-18, NFR-SC-06, NFR-PF-08, NFR-SC-23, NFR-PF-07, NFR-SC-03, NFR-SC-08, NFR-SC-09, NFR-SC-19, NFR-SC-22, NFR-LG-02, NFR-SC-01, NFR-SC-12, NFR-SC-15, NFR-SC-16, NFR-SC-18, NFR-SC-24, NFR-OM-04, NFR-OM-13, NFR-SC-25, NFR-MG-01, NFR-MG-08, IFR-001, NFR-PF-17, NFR-SC-05, NFR-US-02, NFR-US-04, NFR-US-05, NFR-US-07, NFR-US-09, NFR-US-10, NFR-LG-08, NFR-US-08, NFR-OM-19, NFR-EN-10, NFR-EN-11, NFR-EN-12, NFR-SC-11]
---

# 実装タスク

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は明示マーカーで記録する。本書のFINAL時点で未確定事項はない。進捗欄は設計確定時点の記録であり、実装中の進捗は reports/implementation/task-progress.json に Task ID・design_gate_sha256・状態・実Evidence を追記する（本書を書き換えない）。単体・結合の試験コードの作成は UNIT_TEST・INTEGRATION_TEST 工程が行い、本書のTaskには含めない。各Taskの製品コードには実装した設計ID（DES／CMP／DF／SEQ／IF／EC）を注釈する。

## タスク記法

- `[ ]` 未着手、`[-]` 実行中、`[x]` 完了、`[!]` ブロック
- `[P]` は依存関係を満たした場合に並列実行可能
- 各タスクを**必須**または**任意**に分類する

## タスク

- [ ] TASK-001 **必須** プロジェクト基盤・実行環境の作成
    - 要件参照: NFR-EN-01、NFR-EN-02、NFR-EN-03、NFR-EN-04、NFR-EN-05、NFR-EN-08、NFR-EN-09、NFR-OM-05、NFR-OM-06、NFR-OM-17、NFR-SC-07、NFR-SC-10、NFR-US-01、NFR-US-06、FR-060
    - 設計参照: DES-001 アーキテクチャ概要・設計根拠（実行環境・設定、試験容易性の仕組み）、DES-002 技術スタック／フレームワーク・互換性・禁止事項、DES-009 非機能上の考慮事項（Maintainability・Operability・Environment）、DES-010 テスト設計方針（試験実行環境）
    - 実施内容: compose.yaml（app・db、db の healthcheck、app の depends_on service_healthy、restart: unless-stopped、名前付きボリューム、ポート8000・5432（db の 5432 はホストの 127.0.0.1 にだけ公開する：127.0.0.1:5432:5432）、TZ=Asia/Tokyo）、app/Dockerfile（python:3.12-slim、requirements.txt の完全固定、エントリポイントで migrate --noinput の後に gunicorn config.wsgi を起動。app/requirements-test.txt はインストールしない）、app/requirements.txt、試験専用の依存を完全固定した app/requirements-test.txt（pytest、pytest-django、coverage、playwright、tzdata。DES-002）、app/manage.py、app/config（settings.py を環境変数で構成、settings_test.py、urls.py、wsgi.py、gunicorn の設定）、各Djangoアプリの雛形（core・accounts・catalog・cart・orders・payments・operations・pricing・web・api）、app/pyproject.toml（ruff 設定）、app/pytest.ini、.env.example（実値なし。MC_ENVIRONMENT=verification・MC_SECURE_COOKIES=false・MC_TEST_HOOKS_ENABLED=false）、.gitignore（.env を除外）、app/seed ディレクトリを作成する。環境変数の解釈は DES-009 Maintainability の環境変数の既定値どおり安全側の既定値とし（未設定時：MC_ENVIRONMENT は production 扱い、DEBUG は False、試験フックは無効、Secure Cookie は有効、DJANGO_SECRET_KEY・POSTGRES_PASSWORD は起動拒否）、production での DEBUG=true・試験フック有効・Secure Cookie 無効、未定義の MC_ENVIRONMENT 値は ImproperlyConfigured で起動を拒否する。settings_test.py は試験フックを自身で有効にし、MC_ENVIRONMENT=production が明示された環境では読込みを拒否する
    - 期待結果: docker compose build と docker compose up -d の1回で app・db が起動し、app が gunicorn で応答する。設定値はすべて環境変数から読まれ、リポジトリに秘密情報の値が無い。環境変数を設定しない場合も開発用の機能が有効にならない。製品イメージに試験専用の依存が含まれない
    - 依存タスク: なし
    - 検証: docker compose build、docker compose up -d、docker compose exec app python manage.py check、docker compose exec app ruff check .、リポジトリ内の秘密情報の値の検索0件、環境変数を未設定・禁止組合せにした python manage.py check で起動拒否と既定値を確認、docker compose exec app pip show playwright が未導入であること

- [ ] TASK-002 [P] **必須** 横断基盤（時計・試験フック・例外・ログ・要求識別子・ページング・API共通処理）
    - 要件参照: NFR-OM-01、NFR-OM-06、NFR-OM-11、NFR-OM-18、NFR-SC-06、NFR-SC-10、NFR-EN-04、NFR-PF-08、FR-011、FR-032、FR-040、FR-041、FR-060
    - 設計参照: CMP-013、CMP-002、IF-001、IF-029、DF-012、DF-013、DF-014、DES-008 エラー処理方針・APIエラーコード一覧・共通方針、DES-009 横断的な設計判断
    - 実施内容: core/clock.py（now()：Asia/Tokyo・秒未満切捨て、試験用 set_now・get_now）、core/testhooks.py（決済模擬の障害モード・注文確定の fail_point、試験フック有効時のみ有効）、core/errors.py（業務例外階層とコード・HTTP対応）、core/db.py（read_snapshot()：最外側では transaction.atomic を開始して最初の文で SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY を発行、atomic の内側では外側に参加）、core/middleware.py（X-Request-ID の検証・生成・付与と contextvars、アクセスログ、セキュリティヘッダー（画面・APIの全応答に Cache-Control: no-store。静的ファイルを除く））、core/logging.py（JSON Lines の許可リスト方式フォーマッタ、全 log_type 共通の timestamp・level・log_type・request_id・user_id（ログイン時）と log_type 別の項目：DF-012〜DF-014）、core/pagination.py（page 検証・ページ情報算出）、core/text.py（前後空白除去等の正規化）、api 共通（DRF 設定：認証は Bearer のみ・JSONレンダラのみ、EXCEPTION_HANDLER、/api 配下の handler404・handler500 の共通エラー形式）。core/text.py に NUL（U+0000）の判定関数 has_nul（文字列と文字列の配列の要素を判定するだけ。理由の文言・一律の入力エラー化は持たない）を置く（DES-008「NUL（U+0000）を含む入力の扱い」）。
    - 期待結果: 全応答に X-Request-ID が付き、不正値は再生成される。ログは1行1JSONで必須項目（アプリケーションログ・エラーログにも timestamp・level・request_id・ログイン時の user_id）を持ち、要求本文・Authorization・クエリ文字列・例外メッセージを出力しない。業務例外が IF-001 のエラー形式に変換され内部情報を含まない。read_snapshot の中の問合せが REPEATABLE READ・READ ONLY で実行される
    - 依存タスク: TASK-001
    - 検証: docker compose exec app python manage.py check、ruff check、未定義のAPIパスへの要求で 404 の共通エラー形式と X-Request-ID を確認、出力ログ行のJSON解析

- [ ] TASK-003 [P] **必須** データモデル・マイグレーション（制約・シーケンス・トリガー）
    - 要件参照: DR-001、DR-002、DR-003、DR-004、DR-005、DR-006、DR-007、DR-008、DR-009、DR-010、DR-011、DR-012、DR-013、DR-014、DR-015、NFR-SC-23、NFR-PF-07、FR-060
    - 設計参照: DES-003 エンティティ／主要データ構造・状態モデル・表現上の補足・コード値の確定、CMP-014、CMP-013、DES-004 依存ルール（--reset の削除対象の登録）、IF-027
    - 実施内容: accounts（User：カスタム利用者モデル、ApiToken、AuditLog）、catalog（Supplier、Category、Product、ProductCategory、Sku、Coupon）、cart（Cart、CartItem）、orders（Order、OrderItem、ShippingAddress、PaymentRecord、OrderStatusHistory）、web（FormSubmission）のモデルと migrations を作成する。一意・部分一意（利用中カート、承認の決済記録、注文確定時の履歴）・CHECK（数量・在庫・金額・状態と日時）制約、nulls_distinct=False の分類名一意、注文番号シーケンス、監査ログと注文状態履歴の UPDATE 禁止トリガー、検索用インデックスを定義する。AUTH_USER_MODEL を設定する。core/reset.py（--reset の削除対象レジストリ：（削除順位、モデル）の登録、削除順の一覧と accounts_user を先頭とするロック順の一覧の取得。モデルを import しない）を作成し、accounts・catalog・cart・orders・web の AppConfig.ready() で自アプリの削除対象を DES-003「表現上の補足」の削除順位で登録する（web は FormSubmission と django.contrib.sessions の Session、accounts は ApiToken と User。AuditLog は登録しない）
    - 期待結果: docker compose exec app python manage.py migrate が成功し、DES-003 の全テーブル・制約・シーケンス・トリガーが作成される。makemigrations で差分が出ない。core.reset の登録集合が監査ログ以外の全業務テーブル＋画面セッションと一致する
    - 依存タスク: TASK-001
    - 検証: docker compose exec app python manage.py migrate、docker compose exec app python manage.py makemigrations --check --dry-run、psql で制約・トリガー・シーケンスの存在を確認

- [ ] TASK-004 [P] **必須** 認証基盤・アクセス制御・監査ログ記録
    - 要件参照: FR-002、FR-003、FR-004、NFR-SC-03、NFR-SC-08、NFR-SC-09、NFR-SC-19、NFR-SC-22
    - 設計参照: CMP-003、CMP-004、CMP-012、DES-009 非機能上の考慮事項（Security）、SEQ-014、DF-002、DF-003
    - 実施内容: accounts/tokens.py（256ビットトークンの発行、SHA256 ダイジェストでの検証、有効期限・失効の判定）、api/authentication.py（Bearer 認証クラス：不正トークンは未認証扱い）、core/access.py（操作ID別の許可区分表・authorize()、既定拒否）、api/permissions.py（操作ID属性による判定）、web 用のアクセスデコレーター、セッションの無操作30分切断ミドルウェア（clock 基準、last_activity）、accounts/audit.py（イベント記録、失敗系の独立トランザクション記録）を実装する。セッション Cookie の HttpOnly・SameSite・Secure 設定を行う
    - 期待結果: 認証要の操作は未ログインで認証エラー、区分違いで権限エラーとなり、許可区分表に無い操作は拒否される。トークンは期限ちょうど以降・失効後に無効。監査ログに個人情報が入らない
    - 依存タスク: TASK-002、TASK-003
    - 検証: docker compose exec app python manage.py check、ruff check、許可区分表に全URLの操作IDが登録されていることをURL一覧と突合

- [ ] TASK-005 [P] **必須** 金額計算（注文金額計算・税込価格）
    - 要件参照: FR-026、FR-011、FR-012、NFR-LG-02
    - 設計参照: CMP-007、DF-006、EC-008、EC-009、DES-003 コード値の確定（クーポン適用不可理由）
    - 実施内容: pricing/calculator.py に、明細（税抜単価・数量）・クーポン条件・計算時刻を受け取り、小計・割引額・割引後小計・送料・消費税額・合計と適用可否・適用不可理由（not_started／expired／below_minimum／empty_cart）を整数円で返す純粋関数と、税込価格（×110÷100 切捨て）関数を実装する。Django・DB・現在時刻に依存しない
    - 期待結果: FR-026 6.14.4 の計算例1〜7と一致し、全金額が0以上で各恒等式を満たす
    - 依存タスク: TASK-002
    - 検証: ruff check、計算例1〜7を対話実行（python -c）で確認

- [ ] TASK-006 [P] **必須** 会員・認証サービスと Web API（会員登録・ログイン・ログアウト・本人照会）
    - 要件参照: FR-001、FR-002、FR-003、FR-004、UC-001、UC-002、NFR-SC-01、NFR-SC-12、NFR-SC-15、NFR-SC-16、NFR-SC-18
    - 設計参照: CMP-003、CMP-002、IF-002、IF-003、IF-004、IF-005、IF-029、SEQ-001、SEQ-002、SEQ-003、DF-001、DF-002、EC-010、EC-011、EC-012、EC-031、EC-032、EC-034、EC-035、EC-036
    - 実施内容: accounts/services.py（register・login_api・login_web（トランザクションの最初の文で email の利用者行を FOR KEY SHARE で取得してから照合）・logout_api・logout_web（最初の文で lock_actor）・get_me（read_snapshot 内で ensure_actor の後に取得）、入力正規化と全項目検証、パスワード規則関数、PBKDF2 保存、一意制約違反の変換、ダミー照合、監査ログ記録、要求者の確認関数（IF-029：lock_actor＝更新トランザクションの最初の文で要求者の利用者行を SELECT … FOR KEY SHARE（ログインの照合行とともに Manager.raw の固定文で値はパラメータ。DES-009 Security の許可生SQL⑥）、ensure_actor＝read_snapshot 内の最初の問合せで存在確認。いずれも --reset で削除済みなら AuthenticationRequired。TASK-008・TASK-010〜TASK-014 が使用する））と api のビュー・表現変換（/api/auth/register・login・logout・me）を実装する。NUL（U+0000）は、ログインのメールアドレスを照合行の照会なしの認証失敗（監査ログ login_failure、user_id なし。EC-032）、パスワード・パスワード（確認）を判定しない（EC-036）、会員登録のメールアドレスを既存の形式違反（EC-034）、氏名を要件の判定の後の入力エラー（EC-035）とする。
    - 期待結果: IF-002〜IF-005 の契約どおりのステータス・項目・エラーを返す。同時登録は1件、ログアウトの再送は401で監査ログ1件
    - 依存タスク: TASK-004
    - 検証: ruff check、curl で IF-002〜IF-005 の正常系とエラー形式を確認（X-Request-ID・Cache-Control を含む）

- [ ] TASK-007 [P] **必須** カタログサービスと Web API（商品分類・商品検索・商品詳細）
    - 要件参照: FR-010、FR-011、FR-012、FR-060、UC-003、NFR-PF-08、NFR-SC-24
    - 設計参照: CMP-005、CMP-002、IF-006、IF-007、IF-008、IF-029、SEQ-004、DF-005、EC-014、EC-015、EC-024、EC-033、EC-034
    - 実施内容: catalog/services.py（list_categories：木の深さ優先整列、search_products：分類配下・キーワード・4種の並び順・20件ページング・C照合、get_product：公開・在庫単位あり・SKU昇順・税込価格。いずれも core/db.py の read_snapshot 内で総件数・ページ・prefetch を同一スナップショットから取得。管理者向けの list_skus_admin・list_suppliers は TASK-013 で実装する）と api のビュー（/api/categories、/api/products、/api/products/{product_id}）を実装する。NUL（U+0000）を含む keyword は入力判定の後に商品を照会せず0件のページ（EC-033）、category_id・sort・page は既存の判定で要件の理由（EC-034）とする。
    - 期待結果: IF-006〜IF-008 の契約どおり。非公開・在庫単位なし・解釈不能IDは404、総ページ数超過は空の results。照会は REPEATABLE READ・READ ONLY の1トランザクションで実行される
    - 依存タスク: TASK-004、TASK-005
    - 検証: ruff check、初期データ投入後に curl で各APIの並び順・件数・エラーを確認

- [ ] TASK-008 [P] **必須** カートサービスと Web API（カート照会・明細操作・クーポン）
    - 要件参照: FR-020、FR-021、FR-022、FR-023、FR-024、FR-025、FR-026、UC-004、UC-005
    - 設計参照: CMP-006、CMP-007、CMP-002、IF-009、IF-010、IF-011、IF-012、IF-013、IF-014、IF-029、SEQ-005、SEQ-006、DF-006、EC-007、EC-008、EC-019、EC-020、EC-031、EC-034
    - 実施内容: cart/services.py（全関数で transaction.atomic 開始後の最初の文として TASK-006 の lock_actor により要求者の利用者行を FOR KEY SHARE で取得（IF-029。これより前にDBを読まない）、利用中カートの取得または作成と一意制約違反時の再取得、カート行の SELECT FOR UPDATE、get_cart・add_item・change_quantity・remove_item・apply_coupon・remove_coupon、カート内容の組立てと CMP-007 による金額算出）と api のビュー（/api/cart、/api/cart/items、/api/cart/items/{cart_item_id}、/api/cart/coupon）を実装する。NUL（U+0000）を含む sku_id・quantity・coupon_code は既存の判定で不備とし、要件・画面要件の理由を返す（EC-034。NUL 専用の判定を先に行わない）。
    - 期待結果: IF-009〜IF-014 の契約どおりのカート表現・エラーコード・context を返し、在庫数量を変更しない。同一カートの同時操作は逐次実行と同じ結果。削除済みの要求者は 404 より先に 401
    - 依存タスク: TASK-004、TASK-005、TASK-006
    - 検証: ruff check、curl で数量上限10・在庫不足・クーポン各エラーの context を確認

- [ ] TASK-009 [P] **必須** 初期データ一括投入コマンド
    - 要件参照: FR-060、UC-013、NFR-OM-04、NFR-OM-13、NFR-SC-15、NFR-SC-16、NFR-SC-25、NFR-MG-01、NFR-MG-08、NFR-EN-04
    - 設計参照: CMP-011、CMP-012、IF-027、SEQ-013、DF-011、EC-022、EC-023、EC-024、EC-031、DES-003 表現上の補足（削除・読取りの一貫性・登録順と識別子）、DES-004 依存ルール（--reset の削除対象の登録）、EC-034、EC-035、EC-036
    - 実施内容: operations/management/commands/load_initial_data.py と operations/seed_loader.py（引数の検証と誤り時の監査記録、UTF-8 JSON の解釈、正規化、値域・一意性・参照整合性・階層・循環の全件検証、違反の全件出力、advisory lock、--reset の処理（core.reset のレジストリから削除対象を取得して登録集合が監査ログ以外の全業務テーブル＋画面セッションと一致することを検証し、accounts_user を先頭とする LOCK TABLE（EXCLUSIVE。登録済みモデルの db_table を quote_name で引用した識別子だけの1文）の後に子→親の固定順で各モデルを QuerySet.delete() で削除。TRUNCATE・生SQLの DELETE を使わず、web のモデルを import しない）、各データの記載順の登録（商品分類は記載順に id を払い出してから parent_code を解決）、パスワードのハッシュ化、監査ログの成功／失敗、終了コード）を実装し、検証環境専用の架空データのみの app/seed/initial_data.json（管理者・購入者・仕入先・分類3階層・商品・在庫単位・クーポン。管理者の初期パスワードは管理者ごとに異なる NFR-SC-16 準拠の架空値）を作成する。本番の定義ファイル・初期パスワードはリポジトリに置かない。NUL（U+0000）は、名称・説明・規格名を文字種の違反（理由「使用できない文字が含まれています。」。EC-035）、コード・メールアドレス・利用者区分・割引方式・日時・分類コード配列を既存の形式判定の違反（EC-034）とし、利用者のパスワードは判定しない（EC-036）。
    - 期待結果: 受領指定の Seed コマンドで投入に成功し件数を表示、違反ファイルでは何も投入せず違反を全件表示、--reset 後は注文・カート・セッション・APIトークン・送信トークンが0件で監査ログが1件増える。子分類を親より先に記載したファイルでも記載順に登録される。投入中の照会が投入前または投入後の状態だけを返す。operations から web・api への import が無い
    - 依存タスク: TASK-003、TASK-006
    - 検証: docker compose exec app python manage.py load_initial_data seed/initial_data.json --reset（終了コード0）、違反を含む一時ファイルで終了コード1と違反一覧、psql で監査ログ件数を確認、operations 配下に web・api の import が無いことを grep で確認

- [ ] TASK-010 [P] **必須** 注文確定・注文履歴・注文詳細（購入者）のサービスと Web API
    - 要件参照: FR-030、FR-032、FR-033、FR-026、UC-006、UC-008、NFR-PF-07
    - 設計参照: CMP-008、CMP-007、CMP-002、IF-015、IF-017、IF-018、IF-029、SEQ-007、SEQ-009、DF-007、DF-010、EC-001、EC-002、EC-016、EC-017、EC-018、EC-030、EC-031、EC-034、EC-035
    - 実施内容: orders/services.py（place_order：配送先検証、トランザクションの最初の文で TASK-006 の lock_actor（IF-029）、カート行と在庫単位のロック、再判定、在庫減算、fail_point、金額確定、注文番号シーケンス（固定文の nextval。DES-009 Security の許可生SQL⑦）、注文・明細・配送先・履歴登録、カートの注文済化／list_my_orders・get_my_order：read_snapshot 内の最初の問合せで ensure_actor の後に総件数・ページ・明細・履歴を同一スナップショットから取得）、orders/state_machine.py（遷移表と操作可否）、購入者向け注文詳細表現の組立てと api のビュー（/api/orders、/api/orders/{order_id}）を実装する。NUL（U+0000）は、受取人氏名・住所1・住所2を要件の判定の後の入力エラー（EC-035）、郵便番号・都道府県コード・電話番号・page を既存の判定で要件の理由（EC-034）とする。
    - 期待結果: IF-015・IF-017・IF-018 の契約どおり。在庫不足時は全在庫を不変、二重送信は1件、他人の注文は404
    - 依存タスク: TASK-008、TASK-006
    - 検証: ruff check、curl で注文確定と二重送信（2回目 CART_EMPTY）、在庫数量の減算を psql で確認

- [ ] TASK-011 [P] **必須** 支払（模擬決済）と決済ゲートウェイ
    - 要件参照: FR-031、IFR-001、UC-007、NFR-PF-17、NFR-OM-06、NFR-SC-24
    - 設計参照: CMP-009、CMP-010、IF-016、IF-026、IF-029、SEQ-008、DF-008、DF-014、EC-003、EC-004、EC-005、EC-006、EC-031、EC-034
    - 実施内容: payments/gateway.py（PaymentRequest・PaymentResponse・PaymentGateway インターフェースと設定からの実装解決）、payments/mock.py（MockPaymentGateway と試験フックの遅延・接続不可・応答不正）、payments/services.py（pay：検証、トランザクションの最初の文で TASK-006 の lock_actor（IF-029）、注文行ロック、スレッドでの呼出しと10秒待機、応答形式検証、承認・否認・連携エラーの反映と独立確定、外部連携ログ）と api のビュー（/api/orders/{order_id}/payment）を実装する。NUL（U+0000）を含む mock_instruction は選択肢外の不備で要件の理由（EC-034）とする。
    - 期待結果: IF-016・IF-026 の契約どおり。承認の決済記録は1注文1件、否認・連携エラーは決済記録だけが残り注文は created のまま、10秒超過の応答は破棄される
    - 依存タスク: TASK-010、TASK-006
    - 検証: ruff check、curl で approve・decline の応答と決済記録を確認、注文・在庫・金額計算・状態遷移のモジュールが payments.mock を import していないことを grep で確認

- [ ] TASK-012 [P] **必須** 注文キャンセル（購入者・管理者）
    - 要件参照: FR-034、FR-045、UC-009、UC-012
    - 設計参照: CMP-008、CMP-002、IF-019、IF-025、IF-029、SEQ-010、DF-009、EC-004、EC-021、EC-031
    - 実施内容: orders/services.py に cancel_my_order・cancel_order_admin（トランザクションの最初の文で TASK-006 の lock_actor（IF-029）、注文行ロック、状態判定、在庫単位のID昇順ロックと在庫戻し、履歴登録）を実装し、api のビュー（/api/orders/{order_id}/cancel、/api/admin/orders/{order_id}/cancel）を実装する。管理者キャンセルの応答は TASK-013 が実装する管理者向け注文詳細表現（IF-022 と同じ形）の組立て関数を用いる（本Taskでは管理者向け注文詳細表現を実装しない）
    - 期待結果: IF-019・IF-025 の契約どおり。在庫戻しは1注文1回、決済記録は変更しない
    - 依存タスク: TASK-010、TASK-013、TASK-006
    - 検証: ruff check、curl でキャンセルと再送信（INVALID_ORDER_STATUS）、在庫数量を psql で確認

- [ ] TASK-013 [P] **必須** 管理者向け照会（在庫単位一覧・注文一覧検索・注文詳細）
    - 要件参照: FR-040、FR-041、FR-042、FR-060、UC-010、UC-011、NFR-SC-24
    - 設計参照: CMP-005、CMP-008、CMP-002、IF-020、IF-021、IF-022、IF-029、SEQ-011、SEQ-012、DF-005、DF-010、EC-014、EC-024、EC-030、EC-033、EC-034
    - 実施内容: catalog/services.py の list_skus_admin(actor, query)（条件・低在庫・50件・SKU のC照合昇順）と list_suppliers(actor)（SCR-101 の選択肢）、orders/services.py の search_orders_admin(actor, query)（注文番号・状態の複数指定・JST日付範囲・メール部分一致）と get_order_admin(actor, order_id)（購入者情報・決済記録・操作可否）を、いずれも read_snapshot 内の最初の問合せで TASK-006 の ensure_actor により要求者（管理者）の存在を確認してから実装し、管理者向け注文詳細表現（AdminOrderDetailView）の組立て関数（IF-022 の唯一の実装。TASK-012・TASK-014 の更新系の応答でも用いる）と api のビュー（/api/admin/skus、/api/admin/orders、/api/admin/orders/{order_id}）を実装する。NUL（U+0000）を含む sku・product_name・buyer_email は要求者の確認と入力判定の後に照会せず0件のページ（EC-033）、その他の条件は既存の判定で要件の理由（EC-034）とする。
    - 期待結果: IF-020〜IF-022 の契約どおり。購入者は403、条件不備は全項目を列挙。認証の通過後に --reset が確定した要求は 401 で投入後のデータを返さない
    - 依存タスク: TASK-007、TASK-010、TASK-006
    - 検証: ruff check、curl で各条件の絞込み・並び順・ページ情報を確認

- [ ] TASK-014 [P] **必須** 出荷登録・配達完了登録
    - 要件参照: FR-043、FR-044、UC-011
    - 設計参照: CMP-008、CMP-002、IF-023、IF-024、IF-029、SEQ-012、DF-009、EC-021、EC-031、EC-034
    - 実施内容: orders/services.py に ship_order（配送伝票番号の検証、トランザクションの最初の文で TASK-006 の lock_actor（IF-029）、注文行ロック、paid の確認、shipped_at・伝票番号・履歴）と deliver_order（最初の文で lock_actor、shipped の確認、delivered_at・履歴）を実装し、api のビュー（/api/admin/orders/{order_id}/shipment、/delivery）を実装する。応答は TASK-013 の管理者向け注文詳細表現を用いる。NUL（U+0000）を含む tracking_number は形式の不備で要件の理由（EC-034）とする。
    - 期待結果: IF-023・IF-024 の契約どおり。状態不正は current_status 付きの409、在庫・決済記録は不変
    - 依存タスク: TASK-013、TASK-006
    - 検証: ruff check、curl で支払済→出荷済→配達完了の遷移と再送信の409を確認

- [ ] TASK-015 [P] **必須** 画面共通基盤・会員登録／ログイン／ログアウト画面・エラー画面・二重送信ガード
    - 要件参照: FR-001、FR-002、FR-003、FR-004、FR-020、FR-060、SCR-003、SCR-004、SCR-901、NFR-SC-05、NFR-SC-09、NFR-SC-19、NFR-US-01、NFR-US-02、NFR-US-04、NFR-US-05、NFR-US-07、NFR-US-09、NFR-US-10、NFR-LG-08
    - 設計参照: CMP-001、CMP-015、CMP-004、IF-028、SEQ-002、SEQ-014、SEQ-015、EC-013、EC-025、EC-027、EC-028、EC-029、DES-009 非機能上の考慮事項（Usability）、EC-032、EC-037
    - 実施内容: web の基底テンプレート（来訪者・購入者向け／管理者向けの共通表示、検証用途表示、ページタイトル、html の lang="ja"、メッセージ領域、label と aria-describedby で関連付けたアクセシブルなフォーム部品、表示幅1280pxに収まるレイアウト）、静的ファイル（CSS、data-confirm 属性のフォームで送信時に window.confirm を表示し取消時は送信しない確認ダイアログと、送信ボタン無効化の JavaScript。インラインスクリプトを使わない）、context processor（ログイン中の氏名＝FR-004、カート合計点数＝FR-020。TASK-008 のカートサービスを呼ぶ）、業務例外の表示先振分け（AuthenticationRequired は context processor から送出された場合も含めてログイン状態の喪失として扱う）、web/middleware.py の LoginStateSessionMiddleware（settings の MIDDLEWARE で django.contrib.sessions.middleware.SessionMiddleware と置き換え、応答時の保存の UpdateError／SessionInterrupted でセッション行が存在しない場合はビューの応答を破棄して未ログインの新しいセッションを発行し、ログインを要する画面・操作は SCR-004 へ302、来訪者も可の画面はビューの応答を維持。行が存在する場合は 500。IF-028 Error Contract、EC-029）、web の AppConfig.ready() の --reset 削除対象の登録の確認（TASK-003）、handler403・404・500 の SCR-901、CSRF失敗時の SCR-901、戻り先の検証、CMP-015（送信トークンの発行・一意登録・待機・結果記録。--reset による行の消失時は complete の更新0件を無視し、待機中の重複要求は待機を終える）、SCR-003・SCR-004 とログアウトのビューを実装する。画面のログインで正規化後のメールアドレスが NUL（U+0000）を含む場合は SCR-004 の認証失敗表示（メールアドレス保持。EC-032）、セッション Cookie・next の NUL は未ログイン扱い・破棄（EC-037）とする。
    - 期待結果: IF-028 の該当行どおりに動作し、全画面に検証用途表示が出る。CSRFトークンの無い POST は拒否され、外部の戻り先は破棄される。確認ダイアログの取消では送信されず、全操作をキーボードだけで行える。セッション行を削除した後の要求の応答保存が 400 にならず SCR-004 へ遷移する
    - 依存タスク: TASK-006、TASK-008
    - 検証: ruff check、Chrome・Edge で会員登録→ログイン→ログアウトをキーボードだけで操作し、表示幅1280×720で横スクロールが無いことを確認、テンプレートに外部URLとインラインスクリプトが無いことを grep で確認

- [ ] TASK-016 [P] **必須** 商品一覧・商品詳細・カート画面
    - 要件参照: FR-010、FR-011、FR-012、FR-020、FR-021、FR-022、FR-023、FR-024、FR-025、FR-026、SCR-001、SCR-002、SCR-005、NFR-LG-02、NFR-US-02、NFR-US-07、NFR-US-09
    - 設計参照: CMP-001、CMP-005、CMP-006、CMP-007、IF-028、SEQ-004、SEQ-005、SEQ-006、EC-033、EC-034
    - 実施内容: SCR-001（分類一覧・検索・並び順・ページ移動）、SCR-002（在庫単位一覧、購入者のみ規格・数量選択とカートに入れる）、SCR-005（明細・数量変更・data-confirm による削除確認・クーポン適用／解除・金額内訳・適用不可理由）のビューとテンプレートを、同じサービス関数を呼んで実装する。価格は税込主・税抜併記。入力部品は label と関連付け、キーボードで操作でき、表示幅1280pxに収める。SCR-001 のキーワードの NUL（U+0000）は該当0件の通常表示（EC-033）、数量の NUL は画面要件の数量の文言（EC-034）とする。
    - 期待結果: IF-028 の該当行どおり。業務エラーは画面上部、入力エラーは項目近傍に表示し値を保持
    - 依存タスク: TASK-015、TASK-007、TASK-008
    - 検証: ruff check、ブラウザで検索→詳細→カート追加→数量変更→クーポン適用・解除を操作

- [ ] TASK-017 [P] **必須** 注文手続き・注文完了・支払・注文履歴・注文詳細画面
    - 要件参照: FR-030、FR-031、FR-032、FR-033、FR-034、SCR-006、SCR-007、SCR-008、SCR-009、SCR-010、NFR-US-02、NFR-US-07、NFR-US-08、NFR-US-09
    - 設計参照: CMP-001、CMP-008、CMP-009、CMP-015、IF-028、SEQ-007、SEQ-008、SEQ-009、SEQ-010、SEQ-015、EC-034、EC-035
    - 実施内容: SCR-006（配送先入力・注文内容と金額の確認・data-confirm による確認付き確定）、SCR-007（注文番号・合計・支払へ進む）、SCR-008（模擬決済の結果の選択、既定は承認）、SCR-009（注文履歴・ページ移動）、SCR-010（明細・金額・配送先・状態履歴・支払／data-confirm による確認付きキャンセル操作）のビューとテンプレートを実装する。入力部品は label と関連付け、キーボードで操作でき、表示幅1280pxに収める。SCR-006 の受取人氏名・住所の NUL（U+0000）は項目近傍の入力エラー（EC-035）、SCR-008 の模擬決済の結果の NUL は画面要件の文言（EC-034）とする。
    - 期待結果: IF-028 の該当行どおり。商品一覧から支払完了まで7画面以内、二重送信でも注文・決済要求は1回
    - 依存タスク: TASK-016、TASK-010、TASK-011、TASK-012
    - 検証: ruff check、ブラウザで注文確定→支払（承認・否認）→キャンセルを操作し、確認ダイアログの取消で変更が無いことを確認

- [ ] TASK-018 [P] **必須** 管理者画面（在庫単位一覧・注文一覧・注文詳細と出荷・配達完了・キャンセル）
    - 要件参照: FR-040、FR-041、FR-042、FR-043、FR-044、FR-045、SCR-101、SCR-102、SCR-103、NFR-US-02、NFR-US-07、NFR-US-09
    - 設計参照: CMP-001、CMP-005、CMP-008、CMP-015、IF-028、SEQ-011、SEQ-012、SEQ-010、EC-033、EC-034
    - 実施内容: SCR-101（検索条件・仕入先の選択・低在庫表示・50件ページ移動）、SCR-102（注文番号・状態の複数選択・日付範囲・メール条件・ページ移動）、SCR-103（購入者情報・決済記録・状態履歴、操作可否に応じた出荷登録（伝票番号）・配達完了登録・キャンセルの data-confirm による確認付き操作。支払操作は表示しない）のビューとテンプレートを実装する。入力部品は label と関連付け、キーボードで操作でき、表示幅1280pxに収める。SCR-101・SCR-102 の検索条件の NUL（U+0000）は該当0件の通常表示（EC-033）、注文番号・注文日・配送伝票番号の NUL は画面要件の文言（EC-034）とする。
    - 期待結果: IF-028 の該当行どおり。購入者がアクセスすると SCR-901（権限なし）
    - 依存タスク: TASK-015、TASK-013、TASK-014、TASK-012
    - 検証: ruff check、ブラウザで管理者ログイン→注文検索→出荷登録→配達完了登録、別注文のキャンセルを操作

- [ ] TASK-019 **必須** 手順書・静的検査・起動確認の仕上げ
    - 要件参照: NFR-OM-05、NFR-OM-06、NFR-OM-17、NFR-OM-19、NFR-EN-05、NFR-EN-10、NFR-EN-11、NFR-EN-12、NFR-SC-07、NFR-SC-11、NFR-SC-16、NFR-US-01、NFR-US-06、NFR-MG-08、FR-060
    - 設計参照: DES-002 互換性・禁止事項、DES-009 非機能上の考慮事項（Maintainability・Operability・Security）・横断的な設計判断、DES-010 テスト設計方針（試験実行環境）、IF-027
    - 実施内容: README.md に検証環境の手順（.env 作成、構築・起動・停止、migrate、初期データ一括投入、自動試験の Runner コマンド、静的解析、保存期間経過データの年1回の手動削除SQL、サポート期限と更新計画、依存ライブラリとライセンス一覧、環境変数一覧と未設定時の既定値・起動拒否の条件）を記載する。試験実行環境の準備手順（Windows 11 PC のホストに Python 3.12 の仮想環境を作成し app/requirements.txt と app/requirements-test.txt を導入、Chrome・Edge 安定版の導入確認、db サービスの起動と接続設定。依存の取得は導入時だけ外部接続を行い、試験の実行中は外部へ接続しない）と、同梱の app/seed/initial_data.json は検証環境専用で本番の管理者アカウント作成に流用せず、本番用の定義ファイル・初期パスワードは運用者がリポジトリ外で作成・保管することを記載する。全体の ruff・migrate・Seed・起動確認と依存の脆弱性照合を行う。製品コードの設計ID注釈の漏れを確認する。DJANGO_ALLOW_ASYNC_UNSAFE が config/settings.py・compose.yaml・.env.example・Dockerfile に含まれないこと、compose.yaml の db のポート公開が 127.0.0.1 に限られることを確認する
    - 期待結果: 停止状態から docker compose up -d の1回で起動し、migrate と Seed の後に商品一覧画面が表示される。ruff 指摘0件。README の手順どおりに検証環境と試験実行環境を再現できる
    - 依存タスク: TASK-009、TASK-017、TASK-018
    - 検証: docker compose down→docker compose up -d→migrate→load_initial_data --reset→http://localhost:8000/ の表示、docker compose exec app ruff check .（0件）、依存脆弱性の照合結果、README の手順で作成した仮想環境で python -c "import playwright, django" が成功すること

```mermaid
flowchart LR
  T1["TASK-001"] --> T2["TASK-002"]
  T1 --> T3["TASK-003"]
  T2 --> T4["TASK-004"]
  T3 --> T4
  T2 --> T5["TASK-005"]
  T4 --> T6["TASK-006"]
  T4 --> T7["TASK-007"]
  T5 --> T7
  T4 --> T8["TASK-008"]
  T5 --> T8
  T6 --> T8
  T3 --> T9["TASK-009"]
  T6 --> T9
  T8 --> T10["TASK-010"]
  T6 --> T10
  T6 --> T15["TASK-015"]
  T8 --> T15
  T10 --> T11["TASK-011"]
  T6 --> T11
  T10 --> T12["TASK-012"]
  T13 --> T12
  T6 --> T12
  T7 --> T13["TASK-013"]
  T10 --> T13
  T6 --> T13
  T15 --> T16["TASK-016"]
  T7 --> T16
  T8 --> T16
  T13 --> T14["TASK-014"]
  T6 --> T14
  T16 --> T17["TASK-017"]
  T10 --> T17
  T11 --> T17
  T12 --> T17
  T15 --> T18["TASK-018"]
  T13 --> T18
  T14 --> T18
  T12 --> T18
  T9 --> T19["TASK-019"]
  T17 --> T19
  T18 --> T19
```

## 依存関係／実行Wave

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831524&cot=14)*

| Wave | Tasks | 開始条件 |
| --- | --- | --- |
| 1 | TASK-001 | 依存なし |
| 2 | TASK-002, TASK-003 | Wave 1完了 |
| 3 | TASK-004, TASK-005 | Wave 2完了 |
| 4 | TASK-006, TASK-007 | Wave 3完了 |
| 5 | TASK-008, TASK-009 | Wave 4完了（TASK-008 は TASK-006 の要求者の確認関数を使う） |
| 6 | TASK-010, TASK-015 | Wave 5完了 |
| 7 | TASK-011, TASK-013, TASK-016 | Wave 6完了 |
| 8 | TASK-012, TASK-014 | Wave 7完了 |
| 9 | TASK-017, TASK-018 | Wave 8完了 |
| 10 | TASK-019 | Wave 9完了 |

## 進捗

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831555&cot=14)*

| Task | Status | 必須／任意 | Evidence |
| --- | --- | --- | --- |
| TASK-001 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-002 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-003 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-004 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-005 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-006 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-007 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-008 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-009 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-010 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-011 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-012 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-013 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-014 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-015 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-016 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-017 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-018 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
| TASK-019 | 未着手 | 必須 | 設計確定時点の記録。実装の進捗と証跡は reports/implementation/task-progress.json に記録する |
