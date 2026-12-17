---
document_type: SPEC_DESIGN
design_id: DES-003
title: データモデル
status: FINAL
applicability: APPLICABLE
related_requirement_ids: [FR-001, FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, FR-030, FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, FR-060, DR-001, DR-002, DR-003, DR-004, DR-005, DR-006, DR-007, DR-008, DR-009, DR-010, DR-011, DR-012, DR-013, DR-014, DR-015, NFR-EN-02, NFR-EN-04, NFR-SC-01, NFR-SC-08, NFR-SC-23, NFR-PF-07, NFR-US-10, NFR-SC-15, NFR-SC-18, NFR-SC-09, NFR-SC-19, NFR-SC-22, IFR-001]
---

# データモデル

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は明示マーカーで記録する。本書のFINAL時点で未確定事項はない。論理項目の意味・値域・桁の正本は docs/requirements/data_requirements.md 3章であり、本書はその物理表現（テーブル・列・制約・コード値・識別方法）を確定する。

## エンティティ／主要データ構造

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831525&cot=14)*

| エンティティ／構造 | 目的 | 識別子 | 主要属性 | 関連 | Validation／整合性ルール | 関連要件 |
| --- | --- | --- | --- | --- | --- | --- |
| 利用者（accounts_user、Djangoカスタム利用者モデル User） | 購入者・管理者の認証と本人情報 | id（bigint、自動採番。利用者ID） | email varchar(254)（正規化後の英小文字）、password varchar(128)（Django形式のPBKDF2ハッシュ文字列）、name varchar(50)、role varchar(10)、registered_at timestamptz、last_login timestamptz（Django標準。業務では未使用） | カート・注文・注文状態履歴・APIトークンの参照先 | email 一意制約。role は CHECK（buyer／admin）。平文・復号可能な形式のパスワードを持たない。PermissionsMixin・is_staff・is_superuser を持たない（画面・APIから利用者区分を変更する手段を作らない） | DR-001、FR-001、FR-002、FR-004、FR-060、NFR-SC-01、NFR-SC-15 |
| APIトークン（accounts_apitoken） | Web API のログイン状態（1ログインにつき1件） | id（bigint、自動採番） | user_id、token_digest char(64)（トークン平文のSHA256の16進表現）、issued_at、expires_at（issued_at＋24時間）、revoked_at（ログアウト時刻、未ログアウトは NULL） | 利用者（多対1、利用者削除時は連鎖削除） | token_digest 一意。有効の判定は revoked_at IS NULL かつ 現在時刻（秒）＜ expires_at。トークン平文はDB・ログに保存しない | FR-002、FR-003、NFR-SC-08、NFR-SC-18 |
| 画面セッション（django_session） | 画面のログイン状態とフラッシュメッセージ・最終操作時刻 | session_key（Django標準） | session_data（利用者ID・last_activity・戻り先等。パスワードは含めない）、expire_date | 利用者（セッションデータ内のIDで参照） | ログイン時にキーを再生成。last_activity から30分以上経過した要求で破棄。--reset 時は全件削除（削除後に応答時の保存が更新0件となった要求は DES-005 IF-028 のログイン状態の喪失として扱う） | FR-002、FR-003、NFR-SC-09、NFR-SC-19 |
| 監査ログ（accounts_auditlog） | ログイン成功・失敗・ログアウト・初期データ一括投入の記録 | id（bigint、自動採番。1件ごとの識別方法として確定） | occurred_at timestamptz、event_type varchar(32)、user_id bigint NULL（外部キー制約を付けない整数列）、result varchar(10)、detail varchar(1000) NULL | 利用者（論理参照のみ。--reset で削除された利用者IDも保持する） | event_type・result は CHECK。イベント種別と結果・利用者の組合せはデータ要件 5章の状態整合（監査ログ）に従う。UPDATE を禁止するDBトリガーを設ける。アプリにUPDATE・DELETEの処理を実装しない（削除は運用手順の保存期間経過分のみ） | DR-015、FR-002、FR-003、FR-060、NFR-SC-22、NFR-SC-23 |
| 仕入先（catalog_supplier） | 在庫単位の仕入元 | id（bigint、自動採番） | code varchar(20)、name varchar(100) | 在庫単位の参照先 | code 一意。文字種は英大文字・数字・ハイフン（投入時に検証） | DR-002、FR-040、FR-060 |
| 商品分類（catalog_category） | 最大3階層の分類木 | id（bigint、自動採番。分類ID） | code varchar(30)、name varchar(50)、parent_id NULL、depth smallint、display_order smallint | 親分類（自己参照、PROTECT）、商品分類所属 | code 一意。(parent_id, name) 一意（NULLを同値として扱う nulls_distinct=False）。depth CHECK 1〜3、display_order CHECK 0〜999。循環・4階層目は投入時に検証 | DR-003、FR-010、FR-011、FR-060 |
| 商品（catalog_product） | 販売する商品 | id（bigint、自動採番。商品ID） | code varchar(20)、name varchar(100)、description text（0〜2000文字）、is_published boolean、registered_at timestamptz | 在庫単位・商品分類所属 | code 一意。description の長さ CHECK。新着順は registered_at 降順・同値は id 降順 | DR-004、FR-011、FR-012、FR-040、FR-060 |
| 商品分類所属（catalog_productcategory） | 商品と分類の所属 | id（bigint、自動採番） | product_id、category_id | 商品・商品分類（いずれも PROTECT） | (product_id, category_id) 一意 | DR-005、FR-011、FR-012、FR-060 |
| 在庫単位（catalog_sku） | 規格ごとの販売単位・在庫数量 | id（bigint、自動採番。在庫単位ID） | product_id、supplier_id、sku varchar(32)、spec_name varchar(50)、price integer、stock_quantity integer、updated_at timestamptz | 商品・仕入先（PROTECT）、カート明細・注文明細 | sku 一意。price CHECK 0〜9,999,999。stock_quantity CHECK 0〜99,999（0未満にならないことをDB制約でも保証）。在庫数量の変更は注文確定・キャンセル・初期データ一括投入だけが行う | DR-006、FR-012、FR-021、FR-022、FR-030、FR-034、FR-040、FR-045、FR-060、NFR-PF-07 |
| クーポン（catalog_coupon） | カートに1枚まで適用できる割引定義 | id（bigint、自動採番。内部参照用）、業務上の識別子は code | code varchar(20)、name varchar(50)、discount_type varchar(10)、discount_value integer、minimum_amount integer、valid_from timestamptz、valid_to timestamptz | カート・注文の参照先 | code 一意。valid_from ≦ valid_to の CHECK。discount_type が percent なら discount_value 1〜100、fixed なら 1〜9,999,999 の CHECK。minimum_amount CHECK 0〜9,999,999 | DR-007、FR-024、FR-025、FR-026、FR-030、FR-060 |
| カート（cart_cart） | 購入者の利用中・注文済カート | id（bigint、自動採番。利用者には公開しない） | buyer_id、coupon_id NULL、status varchar(10)、created_at、updated_at、ordered_at NULL | 利用者（PROTECT）、クーポン（PROTECT）、カート明細 | status='active' の行は buyer_id ごとに最大1件（部分一意インデックス）。status と ordered_at の整合 CHECK（ordered のとき値あり、active のとき NULL）。ordered のカートは更新しない | DR-008、FR-020〜FR-025、FR-030 |
| カート明細（cart_cartitem） | カート内の在庫単位ごとの数量 | id（bigint、自動採番。カート明細ID） | cart_id、sku_id、quantity smallint、added_at timestamptz | カート（連鎖削除）、在庫単位（PROTECT） | (cart_id, sku_id) 一意。quantity CHECK 1〜10。並び順は added_at 昇順・同値は id 昇順（カートへ追加した順） | DR-009、FR-020〜FR-023、FR-030 |
| 注文（orders_order） | 注文の状態・金額・日時 | id（bigint、自動採番。注文ID）、注文番号 order_number | order_number char(11)（PO-＋数字8桁）、buyer_id、status varchar(10)、coupon_id NULL、coupon_code・discount_type・discount_value（確定時の複写、NULL可）、subtotal・discount_amount・discounted_subtotal・shipping_fee・tax_amount・total（bigint）、ordered_at・paid_at・shipped_at・delivered_at・cancelled_at（timestamptz、NULL可）、tracking_number varchar(30) NULL | 利用者（PROTECT）、クーポン（PROTECT）、注文明細・配送先・決済記録・注文状態履歴 | order_number 一意。金額は非負、discounted_subtotal＝subtotal−discount_amount、total＝discounted_subtotal＋shipping_fee＋tax_amount、shipping_fee∈{0,500} の CHECK。クーポン複写3項目は全て値ありか全てNULLの CHECK。状態と日時・配送伝票番号の整合（データ要件 5章 状態整合）を CHECK で保証 | DR-010、FR-030〜FR-034、FR-041〜FR-045 |
| 注文番号シーケンス（orders_order_number_seq） | 確定順に大きくなる注文番号の採番 | PostgreSQLシーケンス | CMP-008 が固定文 SELECT nextval('orders_order_number_seq')（パラメータなし。DES-009 Security の許可生SQL⑦）で得た値を8桁ゼロ埋めし「PO-」を前置 | 注文 | 採番後のロールバックで欠番が出ることを許容する（データ要件 3.10）。上限 99,999,999 | DR-010、FR-030 |
| 注文明細（orders_orderitem） | 確定時点の在庫単位・商品の複写と数量 | id（bigint、自動採番） | order_id、sku_id、line_no smallint（カートへ追加した順の連番）、sku、product_name、spec_name、unit_price、quantity、line_amount | 注文（連鎖削除）、在庫単位（PROTECT） | (order_id, sku_id) 一意、(order_id, line_no) 一意。quantity CHECK 1〜10、line_amount＝unit_price×quantity の CHECK。登録後は更新しない | DR-011、FR-030、FR-033、FR-034、FR-042、FR-045 |
| 配送先（orders_shippingaddress） | 注文の届け先 | id（bigint、自動採番）、order_id 一意 | recipient_name varchar(50)、postal_code char(7)、prefecture_code char(2)、address1 varchar(100)、address2 varchar(100) NULL、phone_number varchar(11) | 注文（1対1、連鎖削除） | postal_code は数字7桁、prefecture_code は 01〜47、phone_number は数字10〜11桁の CHECK。登録後は更新しない | DR-012、FR-030、FR-033、FR-042 |
| 決済記録（orders_paymentrecord） | 支払の実行1回ごとの結果 | id（bigint、自動採番。1件ごとの識別方法として確定） | order_id、result varchar(10)、amount bigint、transaction_ref char(21) NULL、processed_at timestamptz | 注文（連鎖削除） | 承認（approved）の行は order_id ごとに最大1件（部分一意インデックス）。result が approved のときだけ transaction_ref 値ありの CHECK。否認理由コードは保持しない。登録後は更新しない。並び順は processed_at 昇順・同値は id 昇順 | DR-013、FR-031、FR-042、IFR-001 |
| 注文状態履歴（orders_orderstatushistory） | 注文状態の変更1回ごとの記録 | id（bigint、自動採番。1件ごとの識別方法として確定） | order_id、from_status NULL、to_status、changed_at、actor_id、actor_role | 注文（連鎖削除）、実行した利用者（PROTECT） | from_status が NULL の行は order_id ごとに1件（部分一意インデックス）。(from_status, to_status) は機能要件 8.1 の遷移表の組だけを許す CHECK。UPDATE を禁止するDBトリガーを設ける。並び順は changed_at 昇順・同値は id 昇順 | DR-014、FR-030、FR-031、FR-033、FR-034、FR-042〜FR-045、NFR-SC-23 |
| 画面送信トークン（web_formsubmission） | 画面の更新操作の二重反映防止 | token char(32)（128ビット乱数の16進） | owner_key varchar(64)（セッションキーのSHA256）、status varchar(12)、result_url varchar(512) NULL、message_level varchar(10) NULL、message varchar(500) NULL、created_at | なし（業務データと独立） | token 主キー。PROCESSING→DONE の一方向。24時間を超えた行は新規発行時に削除する。個人情報・入力値を保存しない | NFR-US-10、FR-001〜FR-003、FR-021〜FR-025、FR-030、FR-031、FR-034、FR-043〜FR-045 |

```mermaid
erDiagram
  USER ||--o{ API_TOKEN : "issues"
  USER ||--o{ CART : "owns"
  USER ||--o{ ORDER : "places"
  USER ||--o{ ORDER_STATUS_HISTORY : "acts"
  SUPPLIER ||--o{ SKU : "supplies"
  CATEGORY |o--o{ CATEGORY : "parent"
  PRODUCT ||--o{ PRODUCT_CATEGORY : "belongs"
  CATEGORY ||--o{ PRODUCT_CATEGORY : "contains"
  PRODUCT ||--o{ SKU : "has"
  COUPON |o--o{ CART : "applied"
  CART ||--o{ CART_ITEM : "contains"
  SKU ||--o{ CART_ITEM : "target"
  COUPON |o--o{ ORDER : "used"
  ORDER ||--|{ ORDER_ITEM : "contains"
  SKU ||--o{ ORDER_ITEM : "allocated"
  ORDER ||--|| SHIPPING_ADDRESS : "ships_to"
  ORDER ||--o{ PAYMENT_RECORD : "paid_by"
  ORDER ||--|{ ORDER_STATUS_HISTORY : "changes"
  AUDIT_LOG }o..o| USER : "logical_user_id"
```

## 状態モデル

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831559&cot=14)*

| エンティティ | 状態 | 許可する状態遷移 | 契機 | ガード／制約 |
| --- | --- | --- | --- | --- |
| 注文 | created（注文受付） | （なし）-> created | 注文確定 FR-030 | 機能要件 6.15.4 の全判定を満たす。注文状態履歴（from NULL → created）と同一トランザクション |
| 注文 | paid（支払済） | created -> paid | 支払の承認 FR-031 | 注文行を FOR UPDATE でロックし status=created を確認。承認の決済記録1件・paid_at 設定・履歴1件と同一トランザクション |
| 注文 | cancelled（キャンセル済） | created -> cancelled、paid -> cancelled | 購入者キャンセル FR-034、管理者キャンセル FR-045 | 注文行ロック後に status∈{created, paid} を確認。在庫戻し（在庫単位ID昇順にロック）・cancelled_at・履歴と同一トランザクション。決済記録は変更しない |
| 注文 | shipped（出荷済） | paid -> shipped | 出荷登録 FR-043 | 注文行ロック後に status=paid を確認。shipped_at・tracking_number・履歴と同一トランザクション |
| 注文 | delivered（配達完了） | shipped -> delivered | 配達完了登録 FR-044 | 注文行ロック後に status=shipped を確認。delivered_at・履歴と同一トランザクション。以後変更しない |
| カート | active（利用中） | （なし）-> active | カート照会 FR-020、明細追加 FR-021、クーポン解除 FR-025 | 購入者ごとに最大1件（部分一意インデックス）。同時作成は一意制約違反を捕捉して既存行を返す |
| カート | ordered（注文済） | active -> ordered | 注文確定 FR-030 | カート行を FOR UPDATE でロック後、注文作成と同一トランザクションで ordered_at を記録。以後、明細・クーポンを変更しない |
| APIトークン | 有効 | 発行 -> 有効 -> 失効（revoked_at 記録）、有効 -> 期限切れ（時刻による導出状態） | ログイン FR-002、ログアウト FR-003 | 失効は「revoked_at IS NULL」を条件とする条件付き更新で1回だけ。期限切れは expires_at ≦ 現在時刻（秒） |
| 画面セッション | ログイン中 | 未ログイン -> ログイン中 -> ログアウト／無操作切断 | ログイン FR-002、ログアウト FR-003、無操作30分 | ログイン時にセッションキーを再生成。last_activity との差が30分以上で破棄 |
| 画面送信トークン | PROCESSING／DONE | （なし）-> PROCESSING -> DONE | 画面の更新POST受付・処理完了 | token の主キー一意で最初の要求だけが PROCESSING を登録できる。DONE になった行は再処理しない |

## 表現上の補足

- 論理モデル／スキーマ参照: 物理スキーマの正本は app/accounts/models.py、app/catalog/models.py、app/cart/models.py、app/orders/models.py、app/web/models.py と各アプリの migrations。DB制約（部分一意インデックス・CHECK・UPDATE禁止トリガー・注文番号シーケンス）は migrations の Constraint 定義と RunSQL で作成する。論理項目と物理列の対応は本書の表のとおり（例：データ要件 3.10 の合計金額 → orders_order.total）。
- データ所有責任: 業務データの正本はPostgreSQLの各テーブル。利用者・APIトークン・監査ログは accounts、仕入先・商品分類・商品・商品分類所属・在庫単位・クーポンは catalog、カート・カート明細は cart、注文・注文明細・配送先・決済記録・注文状態履歴は orders、画面送信トークンと画面セッション（django_session。Django標準のモデルを画面提示層が管理）は web が所有し、他アプリは所有アプリのサービス関数または読取り専用の問合せで参照する（DES-004 の依存ルール）。--reset の削除対象は、所有アプリが core.reset の削除対象レジストリへ自分のテーブルを（削除順位、モデル）として登録し、operations はレジストリ経由で削除する（所有アプリ以外のモデルを operations が import しない）。在庫数量の更新権限は orders（注文確定・キャンセル）と operations（初期データ一括投入）だけに限る。
- 日時の表現: 全日時列は timestamptz。アプリの業務時刻は core/clock.py の now()（Asia/Tokyo、秒未満切り捨て）から設定する。API出力は ISO 8601 の +09:00 付き秒精度（例 2027-04-01T10:00:00+09:00）、画面表示は「YYYY/MM/DD HH:MM」。
- 金額の表現: 整数の円。小計・合計等の集計値は bigint、単価・割引値は integer。端数は各段階で切り捨て（CMP-007）。
- 名称・コードの並び順: 分類名・商品名・SKU の昇順はコードポイント順とするため、ORDER BY に照合順序 "C" を指定する（Django の Collate 関数）。
- 削除: 業務データを個別に削除する処理を持たない。--reset による全削除は IF-027 の手順（監査ログを除く全業務テーブルと django_session・accounts_apitoken・web_formsubmission を、同じトランザクション内で LOCK TABLE … IN EXCLUSIVE MODE の1文によって更新を止めた後（ロック順は accounts_user を先頭とし、続けて下記の削除順。ログインを要する更新・ログインが最初に accounts_user の行ロックを取るため、ロック取得順の逆転によるデッドロックを起こさない）、子→親の固定順：web_formsubmission、django_session、accounts_apitoken、orders_orderstatushistory、orders_paymentrecord、orders_shippingaddress、orders_orderitem、orders_order、cart_cartitem、cart_cart、catalog_productcategory、catalog_sku、catalog_coupon、catalog_product、catalog_category、catalog_supplier、accounts_user の順に ORM の QuerySet.delete() で DELETE）でのみ行う。この削除順位は各所有アプリが core.reset のレジストリへ登録する値であり、CMP-011 は登録集合が監査ログ以外の全業務テーブル＋画面セッションと一致することを確認してから削除する。TRUNCATE は同時実行中の照会のスナップショットから削除後の空テーブルが見える（MVCC非安全）ため使わない。UPDATE 禁止トリガーは DELETE を対象にしない（--reset と運用手順の削除のため）。注文番号シーケンスは --reset で巻き戻さない。保存期間経過データの年1回の手動削除は README の運用手順（SQL手順）として記載し、アプリに自動削除機能を持たない。
- 読取りの一貫性: 照会は REPEATABLE READ・READ ONLY のトランザクション（DES-005 IF-029 の read_snapshot）で行い、総件数・ページ・関連の一括取得・集計を同じスナップショットから読む。初期データ一括投入は全件を1トランザクションで確定するため、照会は投入前または投入後のどちらか一方の状態だけを読む（機能要件 6.26.9）。ログインを要する照会はスナップショット内の最初の問合せで要求者の利用者行を読み、投入後のスナップショットでは削除前の要求者が存在しないため認証エラーになる。利用者・APIトークン等の id のシーケンスは --reset で巻き戻さず、削除前の id が投入後の別の行に再利用されない。
- 登録順と識別子: 一覧の同値時の順序に用いる id は登録順に大きくなる（機能要件 7章の登録順の定義）。初期データ一括投入の商品分類は、親が後に記載されていても定義ファイルの記載順を登録順とするため、記載順に catalog_category の id 用シーケンスから id を先に払い出し（記載順に昇順）、parent_code を払い出し済みの id に解決したうえで記載順に INSERT する。親への外部キーは Django 既定の DEFERRABLE INITIALLY DEFERRED 制約でコミット時に検査される。他のデータも各配列の記載順に INSERT する。

### コード値の確定（データ要件 4章の「設計で決定」の値）

| コード名 | 表示名 | 外部に出る値（API・定義ファイル・DB） |
| --- | --- | --- |
| 利用者区分 | 購入者／管理者 | buyer／admin |
| 注文状態 | 注文受付／支払済／出荷済／配達完了／キャンセル済 | created／paid／shipped／delivered／cancelled |
| 割引方式 | 定額／定率 | fixed／percent |
| カート状態 | 利用中／注文済 | active／ordered |
| 決済結果 | 承認／否認／連携エラー | approved／declined／error |
| 都道府県 | 北海道〜沖縄県 | 01〜47（データ要件 4章の値をそのまま使用） |
| 監査イベント種別 | ログイン成功／ログイン失敗／ログアウト／初期データ一括投入 | login_success／login_failure／logout／initial_data_load |
| 監査ログの結果 | 成功／失敗 | success／failure |
| 模擬決済指示（IFR-001） | 承認／否認 | approve／decline（省略時 approve） |
| クーポン適用不可理由（FR-026） | 有効期間前／有効期間終了／最低購入金額未満／カート明細0件 | not_started／expired／below_minimum／empty_cart |
| 商品一覧の並び順（FR-011） | 新着順／価格の安い順／価格の高い順／商品名順 | newest／price_asc／price_desc／name（省略時 newest） |

画面には上表の表示名だけを表示し、コード値を表示しない（画面要件 2.4 の状態・区分の表示名）。
