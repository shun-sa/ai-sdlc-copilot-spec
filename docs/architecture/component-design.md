---
document_type: SPEC_DESIGN
design_id: DES-004
title: コンポーネント設計
status: FINAL
applicability: APPLICABLE
related_requirement_ids: [FR-001, FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, FR-030, FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, FR-060, IFR-001, SCR-001, SCR-002, SCR-003, SCR-004, SCR-005, SCR-006, SCR-007, SCR-008, SCR-009, SCR-010, SCR-101, SCR-102, SCR-103, SCR-901, NFR-SC-03, NFR-SC-05, NFR-SC-06, NFR-SC-08, NFR-SC-09, NFR-SC-10, NFR-SC-19, NFR-SC-22, NFR-PF-17, NFR-OM-01, NFR-OM-06, NFR-OM-18, NFR-US-09, NFR-US-10, NFR-US-01, NFR-US-02, NFR-US-05, NFR-US-07, NFR-LG-08, NFR-SC-01, NFR-SC-12, NFR-SC-16, NFR-SC-18, NFR-OM-04, NFR-OM-13, NFR-SC-23, NFR-OM-17, NFR-EN-04, NFR-EN-02]
---

# コンポーネント設計

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は明示マーカーで記録する。本書のFINAL時点で未確定事項はない。コンポーネント間の呼出し契約は DES-005（IF-026、IF-027、IF-029）、データの所有は DES-003 を正本とする。

## コンポーネントと責務

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831546&cot=14)*

| Component ID | コンポーネント | 責務 | 入力 | 出力 | 依存先 | 関連要件 |
| --- | --- | --- | --- | --- | --- | --- |
| CMP-001 | 画面提示層（app/web：views・templates・static・context_processors・middleware） | 画面14種（SCR-001〜SCR-010、SCR-101〜SCR-103、SCR-901）のSSR、フォームの受付、CSRF保護の適用、セッションによる画面ログイン状態の開始・終了、無操作30分の切断、ログイン状態の喪失時の応答（サービスの認証エラーと、応答時のセッション保存でセッション行が存在しない場合に、400 を返さず未ログインの新しいセッションへ切り替えて SCR-004 へ遷移する。web/middleware.py の LoginStateSessionMiddleware が Django の SessionMiddleware を置き換える。DES-005 IF-028、EC-029）、戻り先の検証、エラー種別ごとの表示先（項目近傍・画面上部・SCR-901）への振分け、共通表示（来訪者・購入者向け／管理者向け、検証用途表示、ログイン中の氏名、カート合計点数）、確認ダイアログ（取消できない操作とカート明細削除）。業務規則を持たない | HTTP要求（GET・フォームPOST）、セッション、IF-029 のサービス応答・業務例外 | HTML応答、302リダイレクト、セッション更新、フラッシュメッセージ | CMP-003、CMP-004、CMP-005、CMP-006、CMP-008、CMP-009、CMP-013、CMP-015 | SCR-001〜SCR-010、SCR-101〜SCR-103、SCR-901、FR-001〜FR-045、NFR-SC-05、NFR-SC-09、NFR-SC-19、NFR-US-01、NFR-US-02、NFR-US-05、NFR-US-07、NFR-US-09、NFR-LG-08 |
| CMP-002 | Web API提示層（app/api：urls・views・authentication・permissions・presenters・exception_handler） | /api・/api/admin の24操作（IF-002〜IF-025）の受付、Bearerトークンの認証、操作ID別の権限判定、JSON要求本文の取得、IF-029 のサービス呼出し、応答の snake_case JSON への変換、成功ステータス（201／204／200）の決定、業務例外の共通エラー形式への変換 | HTTP要求（JSON）、Authorization ヘッダー | JSON応答（IF-001 の共通契約） | CMP-003、CMP-004、CMP-005、CMP-006、CMP-008、CMP-009、CMP-013 | FR-001〜FR-045、NFR-SC-03、NFR-SC-08、NFR-SC-10 |
| CMP-003 | 会員・認証サービス（app/accounts：services・tokens・validators） | 会員登録（入力正規化・検証・重複判定・ハッシュ保存）、ログイン（トランザクションの最初の文で照合対象の利用者行を FOR KEY SHARE で取得してから照合・APIトークン発行・画面ログインの開始・監査記録）、ログアウト（APIトークン失効・画面セッション終了・監査記録）、ログイン利用者情報照会、Bearerトークンの検証（有効期限・失効）、要求者の確認関数（lock_actor：更新用の FOR KEY SHARE 取得。ログインの照合行と同じく Manager.raw の固定文で値はパラメータ（DES-009 Security の許可生SQL⑥）、ensure_actor：照会のスナップショット内の存在確認。--reset で削除済みなら認証エラー。DES-005 IF-029） | 登録・ログイン入力、トークン平文、ログイン中の利用者 | 利用者情報、トークンと有効期限、業務例外 | CMP-012、CMP-013、CMP-014 | FR-001、FR-002、FR-003、FR-004、NFR-SC-01、NFR-SC-08、NFR-SC-12、NFR-SC-16、NFR-SC-18 |
| CMP-004 | アクセス制御（app/core/access.py、API権限クラス、画面デコレーター） | 操作ID（FR番号・画面ID）ごとの許可区分表（来訪者可／購入者のみ／管理者のみ／ログイン者全員）を唯一の判定源として、未ログイン→認証エラー、区分違い→権限エラーを判定する。表に無い操作は拒否する。所有者判定はサービスへ委ね、本コンポーネントでは行わない | 操作ID、要求の利用者（未ログイン／buyer／admin） | 許可、または認証エラー・権限エラーの例外 | CMP-013 | NFR-SC-03、FR-003、FR-004、FR-020〜FR-045 |
| CMP-005 | カタログサービス（app/catalog：services・queries） | 商品分類の木構造の深さ優先順の整列、公開商品の検索（分類配下・キーワード・4種の並び順・20件ページング）、商品詳細（SKU昇順・税込価格・在庫有無）、管理者向け在庫単位一覧（条件・低在庫・50件ページング）、仕入先一覧（SCR-101 の選択肢）。いずれの照会も CMP-013 の read_snapshot（REPEATABLE READ・READ ONLY）の中で総件数・ページ・関連を同じスナップショットから取得する。管理者向けの照会（在庫単位一覧・仕入先一覧）は actor を受け取り、スナップショット内の最初の問合せで CMP-003 の ensure_actor により要求者の存在を確認する | 検索条件、商品ID、ログイン中の管理者（管理者向け照会） | 一覧・詳細の結果、業務例外（入力エラー・対象なし・認証エラー） | CMP-003（要求者の確認関数）、CMP-007（税込価格の計算関数）、CMP-013、CMP-014 | FR-010、FR-011、FR-012、FR-040 |
| CMP-006 | カートサービス（app/cart：services） | 利用中カートの取得または作成、明細追加（合算数量・上限10・在庫判定）、数量変更、削除、クーポン適用・解除、カート内容（明細・合計点数・クーポン・金額）の組立て。カート行のロックで同一カート操作を直列化する | ログイン中の購入者、在庫単位ID・数量・カート明細ID・クーポンコード | カート内容、業務例外 | CMP-003（要求者の確認関数）、CMP-007、CMP-013、CMP-014 | FR-020、FR-021、FR-022、FR-023、FR-024、FR-025、FR-026 |
| CMP-007 | 金額計算（app/pricing：calculator） | 小計・割引額・割引後小計・送料・消費税額・合計と、クーポン適用可否・適用不可理由を整数円で算出する純粋関数。税込価格（税抜×110÷100 切捨て）の算出関数を提供する。DBアクセス・現在時刻取得を行わず、計算時刻は引数で受け取る | 明細（税抜単価・数量）の列、クーポン条件、計算時刻 | 金額内訳と適用可否 | なし | FR-026、FR-011、FR-012、FR-020〜FR-025、FR-030 |
| CMP-008 | 注文サービス（app/orders：services・state_machine・queries） | 注文確定（入力検証・カートと在庫単位のロック・再判定・在庫引当・金額確定・注文番号採番（シーケンスの固定文 nextval。DES-009 Security の許可生SQL⑦）・注文・明細・配送先・履歴登録・カートの注文済化）、注文履歴一覧・注文詳細（購入者本人の絞込み）、購入者・管理者キャンセル（在庫戻し）、管理者の注文検索・詳細・出荷登録・配達完了登録。状態遷移は遷移表（機能要件 8.1）で一元判定する。注文履歴一覧・注文詳細・管理者の注文検索・詳細の照会は CMP-013 の read_snapshot の中で実行して最初の問合せで要求者の存在を確認し（ensure_actor）、更新系はトランザクションの最初の文で要求者の利用者行を FOR KEY SHARE で取得する（lock_actor。--reset で削除済みなら認証エラー） | ログイン中の利用者、配送先入力、注文ID、検索条件、配送伝票番号 | 注文詳細内容・一覧、業務例外 | CMP-003（要求者の確認関数）、CMP-007、CMP-013、CMP-014 | FR-030、FR-032、FR-033、FR-034、FR-041、FR-042、FR-043、FR-044、FR-045 |
| CMP-009 | 支払サービス（app/payments：service） | 支払の判定（模擬決済指示の検証・注文の所有と状態）、注文行ロック下での決済要求の1回送信、10秒の応答待ち、応答の形式検証、結果の反映（承認：決済記録・支払済・履歴、否認・連携エラー：決済記録のみを確定）、外部連携ログ・エラーログの出力 | ログイン中の購入者、注文ID、模擬決済指示 | 注文詳細内容、業務例外（決済否認・外部連携エラー等） | CMP-003（要求者の確認関数）、CMP-008（注文詳細の組立て・状態遷移表）、CMP-010、CMP-013、CMP-014 | FR-031、IFR-001、NFR-PF-17 |
| CMP-010 | 決済サービス（模擬）ゲートウェイ（app/payments：gateway・mock） | 決済要求インターフェース（IF-026）の定義と既定実装。模擬決済指示どおり承認（取引参照番号「MOCK-」＋英数字16文字・処理日時）または否認（否認理由 DECLINED・処理日時）を即時返す。検証環境の試験フックが有効な場合に限り、遅延・接続不可・応答不正を返す | 決済要求（注文番号・決済金額・通貨・模擬決済指示） | 決済応答 | CMP-013（時計・試験フック） | IFR-001、FR-031、NFR-OM-06 |
| CMP-011 | 初期データ一括投入（app/operations：management/commands/load_initial_data・seed_loader） | 定義ファイルの読込み・解釈（UTF-8 JSON）、正規化、値域・一意性・参照整合性・階層の全件検証、違反の全件通知、--reset による監査ログ以外の全削除（core.reset の削除対象レジストリに各所有アプリが登録したモデルを、accounts_user を先頭とする LOCK TABLE の EXCLUSIVE モードで更新を止めてから子→親の固定順に ORM で DELETE）、記載順の登録（商品分類は記載順に id を払い出してから親を解決）、監査ログの成功／失敗記録、終了コード | コマンド引数、定義ファイル | 標準出力（成功・件数）、標準エラー（違反一覧）、終了コード、DB更新 | CMP-003（パスワード規則・ハッシュ）、CMP-012、CMP-013、CMP-014 | FR-060、NFR-OM-04、NFR-OM-13 |
| CMP-012 | 監査ログ記録（app/accounts：audit） | ログイン成功・失敗・ログアウト・初期データ一括投入を accounts_auditlog へ1件ずつ追記する。メールアドレス・パスワード・トークン・個人情報を受け取らない引数設計とする。失敗系の記録は呼出し元の業務トランザクションと独立に確定できる関数を提供する | イベント種別、対象利用者ID（任意）、結果、詳細（件数のみ） | 監査ログ行 | CMP-013、CMP-014 | FR-002、FR-003、FR-060、NFR-SC-22、NFR-SC-23 |
| CMP-013 | 横断基盤（app/core：middleware・logging・errors・clock・testhooks・pagination・text・db） | X-Request-ID の検証・生成・応答付与、アクセスログ・アプリケーションログ・エラーログ・外部連携ログ・ジョブ実行ログのJSON Lines出力（許可リスト方式）、業務例外階層と画面・API共通の分類、現在時刻（Asia/Tokyo・秒切捨て）と試験用上書き、試験フック（決済模擬の障害・注文確定途中の障害）、ページ番号の検証とページ情報の算出、前後空白除去等の文字列正規化と NUL（U+0000）の判定関数（core/text.py の has_nul：文字列と文字列の配列の要素を判定するだけで、入力区分ごとの扱い・理由の文言は各サービスが DES-008「NUL（U+0000）を含む入力の扱い」に従って持つ）、セキュリティヘッダー付与（画面・APIの全応答に Cache-Control: no-store）、--reset の削除対象レジストリ（core/reset.py：各アプリが登録した（削除順位、モデル）を保持し、削除順と accounts_user を先頭とするロック順の一覧を返す）、照会用の読取り専用スナップショット read_snapshot()（core/db.py：最外側では atomic を開始して最初の文で SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY を発行し、atomic の内側では外側のトランザクションに参加する）、環境変数の解釈と安全側の既定値・禁止組合せでの起動拒否 | HTTP要求・応答、ログ事象、設定値 | ログ行、応答ヘッダー、現在時刻、ページ情報、読取り専用トランザクション | なし（Django設定のみ） | NFR-OM-01、NFR-OM-06、NFR-OM-17、NFR-OM-18、NFR-SC-06、NFR-SC-10、NFR-EN-04、FR-060 |
| CMP-014 | 永続化（各アプリの models・migrations、PostgreSQL 16） | DES-003 のテーブル・制約・シーケンス・トリガーの定義と、ORMによる参照・更新。行ロック（select_for_update）と transaction.atomic の利用はサービス側で宣言する。ORM で表現できない文（FOR KEY SHARE、シーケンス採番、テーブルロック等）は DES-009 Security の許可生SQL一覧の固定文に限る | ORM問合せ | 行データ、制約違反例外 | PostgreSQL（db サービス） | DR-001〜DR-015、NFR-EN-02 |
| CMP-015 | 二重送信ガード（app/web：submission_guard） | 画面の更新フォームへのワンタイム送信トークンの埋込み、POST受付時の一意登録（PROCESSING）、処理完了時の結果（遷移先・メッセージ）の記録（DONE）、処理中の重複要求の待機と結果画面への誘導 | フォームの送信トークン、セッションキー | 処理許可／重複判定、結果の遷移先 | CMP-013、CMP-014 | NFR-US-10、FR-001〜FR-003、FR-021〜FR-025、FR-030、FR-031、FR-034、FR-043〜FR-045 |

## コンポーネント間連携

```mermaid
flowchart LR
  WEB["CMP-001 画面提示層"]
  API["CMP-002 Web API提示層"]
  ACL["CMP-004 アクセス制御"]
  GUARD["CMP-015 二重送信ガード"]
  ACC["CMP-003 会員・認証サービス"]
  CAT["CMP-005 カタログサービス"]
  CART["CMP-006 カートサービス"]
  PRICE["CMP-007 金額計算"]
  ORD["CMP-008 注文サービス"]
  PAYS["CMP-009 支払サービス"]
  GW["CMP-010 決済サービス（模擬）ゲートウェイ"]
  SEED["CMP-011 初期データ一括投入"]
  AUD["CMP-012 監査ログ記録"]
  CORE["CMP-013 横断基盤"]
  DBL["CMP-014 永続化"]
  WEB --> ACL
  API --> ACL
  WEB --> GUARD
  WEB --> ACC
  WEB --> CAT
  WEB --> CART
  WEB --> ORD
  WEB --> PAYS
  API --> ACC
  API --> CAT
  API --> CART
  API --> ORD
  API --> PAYS
  CART --> PRICE
  ORD --> PRICE
  CAT --> PRICE
  CAT -->|"要求者の確認"| ACC
  CART -->|"要求者の確認"| ACC
  ORD -->|"要求者の確認"| ACC
  PAYS -->|"要求者の確認"| ACC
  PAYS --> ORD
  PAYS -->|"IF-026 決済要求"| GW
  ACC --> AUD
  SEED --> ACC
  SEED --> AUD
  ACC --> DBL
  CAT --> DBL
  CART --> DBL
  ORD --> DBL
  PAYS --> DBL
  SEED --> DBL
  AUD --> DBL
  GUARD --> DBL
  WEB --> CORE
  API --> CORE
  ACC --> CORE
  CART --> CORE
  ORD --> CORE
  PAYS --> CORE
  GW --> CORE
  SEED --> CORE
```

## 依存ルール

- 許可する依存の方向は「提示層（CMP-001、CMP-002）→ アクセス制御（CMP-004）・アプリケーションサービス（CMP-003、CMP-005、CMP-006、CMP-008、CMP-009、CMP-011）→ 金額計算（CMP-007）・監査（CMP-012）・ゲートウェイ（CMP-010）→ 永続化（CMP-014）」の一方向とし、全コンポーネントが横断基盤（CMP-013）を利用できる。アプリケーションサービス間の依存は、各サービスから CMP-003 の要求者の確認関数（lock_actor・ensure_actor）、CMP-011 から CMP-003 のパスワード規則・ハッシュ、CMP-009 から CMP-008 への依存に限る。
- 提示層同士（CMP-001 と CMP-002）は互いに依存しない。画面からWeb APIをHTTPで呼ばない。提示層はモデルを直接更新せず、更新は必ず IF-029 のサービス関数を通す（読取り専用の表示用問合せもサービス関数を通す）。
- 業務規則（数量上限・クーポン判定・金額計算・在庫引当・状態遷移）はサービス層とCMP-007だけに置き、テンプレート・JavaScript・API提示層に重複実装しない。
- CMP-007 は Django・DB・現在時刻に依存しない純粋なPythonモジュールとする（単体試験でDB不要）。
- CMP-009 は CMP-010 を IF-026 のインターフェース型でだけ参照し、MockPaymentGateway の具象クラスを import しない（実装クラスは設定 PAYMENT_GATEWAY_CLASS から解決）。CMP-008 は CMP-009・CMP-010 に依存しない（決済の差替えが注文・在庫・金額・状態遷移の処理に波及しない）。
- 在庫単位の在庫数量を更新できるのは CMP-008（注文確定・キャンセル）と CMP-011（初期データ一括投入）だけとする。CMP-006 は在庫数量を参照のみとする。
- 監査ログ・注文状態履歴を更新・削除するコードを持たない（追記のみ）。--reset の一括削除は CMP-011 だけが行う。
- 照会系のサービス関数（CMP-003 の get_me、CMP-005 の全照会、CMP-008 の注文履歴・注文詳細・管理者の検索・詳細）は CMP-013 の read_snapshot() の中だけでDBを読む。提示層はトランザクションを宣言しない（ATOMIC_REQUESTS は無効）。read_snapshot の中で更新・行ロックを行わない（READ ONLY のためDBが拒否する）。
- 現在時刻は CMP-013 の clock.now() からのみ取得し、datetime.now()・timezone.now() を業務コードで直接呼ばない（ruff の flake8-tidy-imports の banned-api 設定とコードレビューで検出する。Django内部・セッション期限の処理は対象外）。試験フック（CMP-013 testhooks）を参照できるのは CMP-010 と CMP-008 の注文確定の障害注入点、および時計だけとする。
- ログインを要するサービス関数は、要求者の確認を accounts.services の lock_actor（更新・ログアウト：トランザクションの最初の文で利用者行を FOR KEY SHARE。Manager.raw の固定文で利用者IDはパラメータ。DES-009 Security の許可生SQL⑥）または ensure_actor（照会：read_snapshot 内の最初の問合せ）で行う（DES-005 IF-029）。更新系のロック取得順は「要求者の利用者行 → カート → 注文 → 在庫単位（ID昇順）」とし、要求者の確認より前にDBを読まない。
- 初期データ一括投入の --reset で削除するテーブルは、各テーブルを所有するアプリが自分の AppConfig.ready() で core.reset の削除対象レジストリへ（削除順位、モデル）を登録する（accounts：APIトークン・利用者、catalog：商品分類所属・在庫単位・クーポン・商品・商品分類・仕入先、cart：カート明細・カート、orders：注文状態履歴・決済記録・配送先・注文明細・注文、web：画面送信トークン・画面セッション（django.contrib.sessions の Session））。CMP-011 はレジストリだけを参照してロック・削除するため、operations から web への依存を作らない（業務アプリから web・api への依存の禁止を維持）。登録集合が「業務アプリと web の全モデルから監査ログを除いたもの＋画面セッション」と一致することを CMP-011 が実行時に検証し、不一致なら削除を始めずにシステム障害として終了する。core.reset はモデルを import せず、登録された値だけを保持する。
- Djangoアプリ間で import してよい向きは payments → orders → cart → catalog と、各アプリ → accounts・core・pricing に限り、逆向きの import（循環依存）を禁止する。operations は accounts・catalog・cart・orders のモデルとサービスに依存できるが、他アプリから operations への依存は禁止する（--reset の削除は core.reset のレジストリ経由で行い、web の画面送信トークン・画面セッションを operations から import しない）。web・api は全業務アプリのサービスに依存できるが、業務アプリから web・api への依存は禁止する。
