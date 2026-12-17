---
document_type: SPEC_DESIGN
design_id: DES-005
title: インターフェース契約
status: FINAL
applicability: APPLICABLE
related_requirement_ids: [FR-001, FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, FR-030, FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, FR-060, IFR-001, SCR-001, SCR-002, SCR-003, SCR-004, SCR-005, SCR-006, SCR-007, SCR-008, SCR-009, SCR-010, SCR-101, SCR-102, SCR-103, SCR-901, NFR-EN-04, NFR-PF-08, NFR-PF-17, NFR-SC-03, NFR-SC-04, NFR-SC-05, NFR-SC-06, NFR-SC-08, NFR-SC-10, NFR-SC-15, NFR-SC-24, NFR-OM-04, NFR-OM-13, NFR-OM-18, NFR-SC-16, NFR-MG-03, NFR-MG-04, NFR-MG-08, NFR-US-09, NFR-US-07, NFR-US-05, NFR-LG-08, NFR-US-02]
---

# インターフェース契約

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は明示マーカーで記録する。本書のFINAL時点で未確定事項はない。各操作の業務上の判定・例外の意味は docs/requirements/functional_requirements.md 6章の各FRを正本とし、本書は呼出し方式（パス・項目名・ステータス・エラーコード・context）を確定する。エラーコードの一覧と画面の表示先は DES-008 を正本とする。

## インターフェース／API契約一覧

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831534&cot=14)*

| IF ID | インターフェース／API | 呼出側 | 提供側 | プロトコル／形式 | 認証 | 関連要件 |
| --- | --- | --- | --- | --- | --- | --- |
| IF-001 | Web API 共通契約（ヘッダー・エラー形式・ページング・日時・ステータス） | Web API 利用者 | CMP-002・CMP-013 | HTTP／JSON（UTF-8） | 操作ごと（IF-002〜IF-025） | FR-001〜FR-045、NFR-SC-10、NFR-PF-08、NFR-EN-04 |
| IF-002 | 会員登録 POST /api/auth/register | 来訪者・購入者・管理者 | CMP-002→CMP-003 | HTTP／JSON | 不要 | FR-001、UC-001 |
| IF-003 | ログイン POST /api/auth/login | 来訪者・購入者・管理者 | CMP-002→CMP-003 | HTTP／JSON | 不要 | FR-002、UC-002 |
| IF-004 | ログアウト POST /api/auth/logout | 購入者・管理者 | CMP-002→CMP-003 | HTTP（応答本文なし） | Bearer 必須 | FR-003、UC-002 |
| IF-005 | ログイン利用者情報照会 GET /api/auth/me | 購入者・管理者 | CMP-002→CMP-003 | HTTP／JSON | Bearer 必須 | FR-004、UC-002 |
| IF-006 | 商品分類一覧照会 GET /api/categories | 全利用者 | CMP-002→CMP-005 | HTTP／JSON | 不要 | FR-010、UC-003 |
| IF-007 | 商品一覧検索 GET /api/products | 全利用者 | CMP-002→CMP-005 | HTTP／JSON | 不要 | FR-011、UC-003 |
| IF-008 | 商品詳細照会 GET /api/products/{product_id} | 全利用者 | CMP-002→CMP-005 | HTTP／JSON | 不要 | FR-012、UC-003 |
| IF-009 | カート照会 GET /api/cart | 購入者 | CMP-002→CMP-006 | HTTP／JSON | Bearer 必須（buyer） | FR-020、FR-026、UC-004 |
| IF-010 | カート明細追加 POST /api/cart/items | 購入者 | CMP-002→CMP-006 | HTTP／JSON | Bearer 必須（buyer） | FR-021、FR-026、UC-004 |
| IF-011 | カート明細数量変更 PATCH /api/cart/items/{cart_item_id} | 購入者 | CMP-002→CMP-006 | HTTP／JSON | Bearer 必須（buyer） | FR-022、FR-026、UC-004 |
| IF-012 | カート明細削除 DELETE /api/cart/items/{cart_item_id} | 購入者 | CMP-002→CMP-006 | HTTP／JSON | Bearer 必須（buyer） | FR-023、FR-026、UC-004 |
| IF-013 | クーポン適用 POST /api/cart/coupon | 購入者 | CMP-002→CMP-006 | HTTP／JSON | Bearer 必須（buyer） | FR-024、FR-026、UC-005 |
| IF-014 | クーポン解除 DELETE /api/cart/coupon | 購入者 | CMP-002→CMP-006 | HTTP／JSON | Bearer 必須（buyer） | FR-025、FR-026、UC-005 |
| IF-015 | 注文確定 POST /api/orders | 購入者 | CMP-002→CMP-008 | HTTP／JSON | Bearer 必須（buyer） | FR-030、FR-026、UC-006 |
| IF-016 | 支払（模擬決済） POST /api/orders/{order_id}/payment | 購入者 | CMP-002→CMP-009 | HTTP／JSON | Bearer 必須（buyer・本人） | FR-031、IFR-001、UC-007 |
| IF-017 | 注文履歴一覧照会 GET /api/orders | 購入者 | CMP-002→CMP-008 | HTTP／JSON | Bearer 必須（buyer） | FR-032、UC-008 |
| IF-018 | 注文詳細照会（購入者） GET /api/orders/{order_id} | 購入者 | CMP-002→CMP-008 | HTTP／JSON | Bearer 必須（buyer・本人） | FR-033、UC-008 |
| IF-019 | 注文キャンセル（購入者） POST /api/orders/{order_id}/cancel | 購入者 | CMP-002→CMP-008 | HTTP／JSON | Bearer 必須（buyer・本人） | FR-034、UC-009 |
| IF-020 | 在庫単位一覧照会 GET /api/admin/skus | 管理者 | CMP-002→CMP-005 | HTTP／JSON | Bearer 必須（admin） | FR-040、UC-010 |
| IF-021 | 注文一覧検索（管理者） GET /api/admin/orders | 管理者 | CMP-002→CMP-008 | HTTP／JSON | Bearer 必須（admin） | FR-041、UC-011 |
| IF-022 | 注文詳細照会（管理者） GET /api/admin/orders/{order_id} | 管理者 | CMP-002→CMP-008 | HTTP／JSON | Bearer 必須（admin） | FR-042、UC-011 |
| IF-023 | 出荷登録 POST /api/admin/orders/{order_id}/shipment | 管理者 | CMP-002→CMP-008 | HTTP／JSON | Bearer 必須（admin） | FR-043、UC-011 |
| IF-024 | 配達完了登録 POST /api/admin/orders/{order_id}/delivery | 管理者 | CMP-002→CMP-008 | HTTP／JSON | Bearer 必須（admin） | FR-044、UC-011 |
| IF-025 | 注文キャンセル（管理者） POST /api/admin/orders/{order_id}/cancel | 管理者 | CMP-002→CMP-008 | HTTP／JSON | Bearer 必須（admin） | FR-045、UC-012 |
| IF-026 | 決済要求（PaymentGateway インターフェース） | CMP-009 | CMP-010（MockPaymentGateway） | 同一プロセス内のPython呼出し（専用スレッド、待機上限10秒） | なし（プロセス内。利用者入力で接続先を変更できない） | IFR-001、FR-031、NFR-PF-17 |
| IF-027 | 初期データ一括投入コマンドと定義ファイル | 運用者（appコンテナ内のシェル） | CMP-011 | Django管理コマンド（CLI）＋UTF-8 JSONファイル | サーバー・コンテナへのログイン権限（本システムの認証対象外） | FR-060、UC-013、NFR-OM-04、NFR-OM-13 |
| IF-028 | 画面ルーティング・フォーム契約 | ブラウザ（来訪者・購入者・管理者） | CMP-001 | HTTP／HTML（フォームPOSTは application/x-www-form-urlencoded、CSRFトークン必須） | 画面セッション（Cookie） | SCR-001〜SCR-010、SCR-101〜SCR-103、SCR-901、FR-001〜FR-045 |
| IF-029 | アプリケーションサービス呼出し契約 | CMP-001・CMP-002・CMP-011 | CMP-003・CMP-005・CMP-006・CMP-008・CMP-009 | 同一プロセス内のPython関数呼出し | 呼出し元で認証済みの利用者（Actor）を引数で渡す | FR-001〜FR-045、FR-026 |

## 契約詳細

### IF-001 Web API 共通契約

- 契機／エンドポイント／操作: /api 配下の全要求（管理者用は /api/admin）。パスは小文字・ハイフン区切り・末尾スラッシュなし。要求ヘッダー：本文を持つ要求は Content-Type: application/json、認証要の操作は Authorization: Bearer＋空白＋トークン、任意で X-Request-ID。応答ヘッダー：X-Request-ID（全応答）、Content-Type: application/json; charset=utf-8（204を除く）、Cache-Control: no-store、X-Content-Type-Options: nosniff。未定義のパスは 404 NOT_FOUND、定義済みパスへの未定義メソッドは 405 METHOD_NOT_ALLOWED（いずれも共通エラー形式）。
- Request Schema: 要求本文はJSONオブジェクト。項目名は snake_case。整数項目はJSONの整数（真偽値・小数・文字列は不可）。文字列項目はJSON文字列。定義外の項目は無視する（会員登録の role 等を指定しても利用者区分は変えない）。クエリパラメータは snake_case、複数値は同じ名前を繰り返す（例 status=created&status=paid）。ページング対象の一覧はクエリ page（省略時 1）。
- Response Schema: 日時は ISO 8601 の +09:00 付き秒精度（例 2027-04-01T10:00:00+09:00）、日付のみの入力は YYYY-MM-DD。金額は整数の円（JSON number）、税抜は price・unit_price・min_price、税込は price_incl_tax・min_price_incl_tax の項目名で区別する。要件上の「なし」は JSON の null、0件の一覧は空配列。ページング形式は {"results": 配列, "page": 整数, "page_size": 20 または 50, "total_count": 整数, "total_pages": 整数}。total_pages は total_count÷page_size の切上げ（0件は0）。page が total_pages を超える場合は results を空配列で返す。コード値は DES-003「コード値の確定」の値を用いる。
- Validation: X-Request-ID は1〜128文字かつ英数字と「. _ : -」のみの場合に引き継ぎ、未指定・条件外の値は破棄してUUID4（36文字）を生成する（ログ注入防止。エラーにはしない）。page は「^[0-9]+$」に一致し1以上の場合のみ有効、それ以外は 400 VALIDATION_ERROR（field=page）。要求本文がJSONとして解釈できない・オブジェクトでない場合は 400 VALIDATION_ERROR（field=body）。認証要の操作で Authorization が無い・形式不正・未登録・失効・期限切れ（現在時刻（秒）≧ expires_at）の場合は 401 AUTHENTICATION_REQUIRED。認証不要の操作では不正なトークンを無視し来訪者として扱う。文字列の値（クエリ・本文・フォーム）が NUL（U+0000）を含む場合は、DES-008「NUL（U+0000）を含む入力の扱い」の区分（EC-032〜EC-037）に従い、NUL を含む値を DB の問合せ・登録に渡さない（各IFの Validation に項目別の扱いを記載）。
- Error Contract: 本文 {"error": {"code": コード, "message": 日本語の利用者向け文言, "details": [{"field": 項目名, "reason": 理由}], "context": オブジェクト}}。details は VALIDATION_ERROR のとき条件を満たさない全項目を列挙し、それ以外は空配列。context は業務エラーの判定に用いた値（各IFで定義）、該当なしは {}。ステータス：400 VALIDATION_ERROR／401 AUTHENTICATION_REQUIRED・INVALID_CREDENTIALS／403 PERMISSION_DENIED／404 NOT_FOUND／405 METHOD_NOT_ALLOWED／409 業務エラー各種／500 INTERNAL_ERROR／502 PAYMENT_SERVICE_ERROR。判定順は 401→403→400→404→409（状態→業務ルール）とし、最初に該当したエラーだけを返す（各FRの処理手順の順序が優先）。スタックトレース・SQL・ファイルパス・ライブラリ名と版を含めない。
- Timeout／Retry／Idempotency: サーバーは要求を自動再試行しない。照会（GET）は副作用なし（FR-020 の利用中カート作成を除く）。更新の再送信は再送信時点のデータで改めて判定する（機能要件 7.4）。サーバーの要求処理時間の上限は gunicorn の worker timeout（30秒）とし、支払の応答待ち10秒を含めて超えない。
- Consistency／Ordering: 1要求の更新は1つのトランザクション（例外：FR-031 の否認・連携エラーの決済記録、FR-002 のログイン失敗の監査ログは業務エラー応答前に確定）。照会（IF-005〜IF-008、IF-017、IF-018、IF-020〜IF-022）は IF-029 の read_snapshot（REPEATABLE READ・READ ONLY の読取り専用トランザクション）で実行し、total_count・results・関連（明細・在庫単位・所属分類・履歴等）を同一時点のコミット済みデータから返す。初期データ一括投入（IF-027）の実行中の照会は投入前または投入後のどちらか一方の状態だけを返す（FR-060 6.26.9）。認証要の操作でトークン検証の通過後に --reset が確定した場合は、照会・更新とも IF-029 の要求者の確認により 401 AUTHENTICATION_REQUIRED を返し、投入後のデータを返さない（EC-030、EC-031）。更新系の応答に含める表現は更新と同じトランザクション内で組み立てる。

### IF-002 会員登録

- 契機／エンドポイント／操作: POST /api/auth/register。操作ID FR-001。成功 201。
- Request Schema: {"email": 文字列, "password": 文字列, "password_confirmation": 文字列, "name": 文字列}
- Response Schema: {"user_id": 整数, "email": 正規化後, "name": 前後空白除去後, "role": "buyer", "registered_at": 日時}。ログイン状態は開始せず、トークンを返さない。
- Validation: FR-001 6.1.3・6.1.4 手順1〜2（email は前後空白除去・英小文字化後に254文字以下・形式、password は8〜64文字・英字と数字を各1以上・英小文字化した値≠正規化後email、password_confirmation は password と一致、name は前後空白除去後1〜50文字）。全項目を判定し不備の全項目を details に列挙する。NUL（U+0000）：email は形式違反（EC-034、理由はメールアドレスの形式の文言）、name は要件の判定を満たした場合に入力エラー（EC-035、理由「氏名に使用できない文字が含まれています。」）、password・password_confirmation は判定しない（EC-036）。
- Error Contract: 400 VALIDATION_ERROR（field：email・password・password_confirmation・name）／409 EMAIL_ALREADY_REGISTERED（context {}）／500 INTERNAL_ERROR。
- Timeout／Retry／Idempotency: 同一内容の再送信は 409 EMAIL_ALREADY_REGISTERED となり利用者は1件だけ登録される。
- Consistency／Ordering: email の一意制約で同時登録を1件に限り、一意制約違反は 409 に変換する。

### IF-003 ログイン

- 契機／エンドポイント／操作: POST /api/auth/login。操作ID FR-002。成功 200。
- Request Schema: {"email": 文字列, "password": 文字列}
- Response Schema: {"token": 文字列（43文字のURLセーフBase64。256ビット乱数）, "expires_at": 日時（発行時刻＋24時間）, "user": {"user_id", "email", "name", "role"}}
- Validation: email は前後空白除去・英小文字化後に0文字なら未入力、password は0文字なら未入力（形式判定はしない）。未入力の全項目を details に列挙する。NUL（U+0000）は入力エラーにしない：正規化後の email が NUL を含む場合は照合行を DB に照会せず利用者なしとして 401 INVALID_CREDENTIALS＋監査ログ login_failure（user_id なし）とし（EC-032）、password の NUL は判定せず通常どおり照合する（EC-036）。
- Error Contract: 400 VALIDATION_ERROR（監査ログは記録しない）／401 INVALID_CREDENTIALS（利用者不存在・パスワード不一致を区別しない。監査ログ login_failure を1件記録済み。context {}）／500 INTERNAL_ERROR（発行途中のトークンを取り消す）。
- Timeout／Retry／Idempotency: 再送信のたびに新しいトークンを発行し、既存トークンは無効にしない（多重ログイン）。試行回数制限・ロックは行わない。
- Consistency／Ordering: 利用者の照合はトランザクションの最初の文で email に一致する利用者行を FOR KEY SHARE で取得してから行う（初期データ一括投入の --reset の実行中は投入の確定後の利用者で照合する。IF-029、EC-031）。トークン登録と監査ログ login_success は同一トランザクション。login_failure の監査ログは独立のトランザクションで確定してから 401 を返す。

### IF-004 ログアウト

- 契機／エンドポイント／操作: POST /api/auth/logout。操作ID FR-003。成功 204（本文なし）。
- Request Schema: 本文なし（送られても無視する）。要求に使われた Bearer トークンが対象。
- Response Schema: なし。
- Validation: IF-001 の Bearer 検証のみ。
- Error Contract: 401 AUTHENTICATION_REQUIRED（未ログイン・ログアウト済み・期限切れ）／500 INTERNAL_ERROR（失効と監査ログを取り消し、トークンは有効のまま）。
- Timeout／Retry／Idempotency: 同一トークンでの再送信は 401 となり、監査ログ logout は1件だけ記録される。
- Consistency／Ordering: トランザクションの最初の文で要求者の利用者行を FOR KEY SHARE で取得し（IF-029。--reset で削除済みなら 401）、「revoked_at IS NULL」を条件とする条件付き更新で失効させ、更新件数0件なら 401。失効と監査ログは同一トランザクション。同じ利用者の他のトークンは変更しない。

### IF-005 ログイン利用者情報照会

- 契機／エンドポイント／操作: GET /api/auth/me。操作ID FR-004。成功 200。
- Request Schema: なし。
- Response Schema: {"user_id", "email", "name", "role", "registered_at"}
- Validation: IF-001 の Bearer 検証のみ。
- Error Contract: 401 AUTHENTICATION_REQUIRED／500 INTERNAL_ERROR。
- Timeout／Retry／Idempotency: 照会のみ。再送信は同じ内容を返す。
- Consistency／Ordering: トークンに対応する利用者本人の1件のみ。

### IF-006 商品分類一覧照会

- 契機／エンドポイント／操作: GET /api/categories。操作ID FR-010。成功 200。ページング形式を用いない。
- Request Schema: なし（クエリは無視する）。
- Response Schema: 配列 [{"category_id", "category_code", "category_name", "parent_category_id": 整数または null, "depth": 1〜3, "display_order"}]。並びは FR-010 6.5.4 手順2 の深さ優先順（同一親内で display_order 昇順→名称のコードポイント昇順→id 昇順）。0件は []。
- Validation: なし。
- Error Contract: 500 INTERNAL_ERROR。
- Timeout／Retry／Idempotency: 照会のみ。
- Consistency／Ordering: 全分類を1回の問合せで取得し、アプリ内で木を組み立てて整列する。

### IF-007 商品一覧検索

- 契機／エンドポイント／操作: GET /api/products?category_id=&keyword=&sort=&page=。操作ID FR-011。成功 200。
- Request Schema: category_id（任意、整数文字列）、keyword（任意）、sort（任意：newest／price_asc／price_desc／name、省略時 newest）、page（任意）。
- Response Schema: ページング形式（page_size 20）。results の要素 {"product_id", "product_code", "product_name", "min_price", "min_price_incl_tax", "in_stock": 真偽, "categories": [{"category_id", "category_name"}]}。
- Validation: FR-011 6.6.4 手順1〜2（category_id は登録済み分類のID、keyword は前後空白除去後50文字以下、sort は4値のいずれか、page は1以上の整数）。不備の全項目を details に列挙する。NUL（U+0000）：category_id・sort・page は既存の判定で不備（EC-034）、keyword は入力エラーにせず、他項目に不備がなければ商品を照会せず0件のページング形式を返す（EC-033）。
- Error Contract: 400 VALIDATION_ERROR（field：category_id・keyword・sort・page）／500 INTERNAL_ERROR。
- Timeout／Retry／Idempotency: 照会のみ。
- Consistency／Ordering: 対象は is_published=true かつ在庫単位1件以上の商品。分類指定は配下全分類を含む。keyword は商品名または説明の大文字小文字を区別しない部分一致（LIKEの特殊文字はエスケープ）。並び順と同値時の順序は FR-011 6.6.4 手順7（同値は id で決定）。

### IF-008 商品詳細照会

- 契機／エンドポイント／操作: GET /api/products/{product_id}。操作ID FR-012。成功 200。
- Request Schema: パス product_id（任意の文字列を受け付け、サービスで整数として解釈する）。
- Response Schema: {"product_id", "product_code", "product_name", "description", "categories": [{"category_id", "category_name"}], "skus": [{"sku_id", "sku", "spec_name", "price", "price_incl_tax", "stock_quantity", "in_stock"}]}。skus は SKU のコードポイント昇順。仕入先の情報を含めない。
- Validation: なし（識別子として解釈できない値は対象なし）。
- Error Contract: 404 NOT_FOUND（存在しない・非公開・在庫単位なしを区別しない）／500 INTERNAL_ERROR。
- Timeout／Retry／Idempotency: 照会のみ。
- Consistency／Ordering: 照会時点の在庫数量を返す。

### IF-009 カート照会

- 契機／エンドポイント／操作: GET /api/cart。操作ID FR-020。成功 200。
- Request Schema: なし。
- Response Schema（カート表現。IF-010〜IF-014 も同じ形を返す）: {"items": [{"cart_item_id", "sku_id", "sku", "product_id", "product_name", "spec_name", "unit_price", "quantity", "line_amount", "stock_quantity"}], "total_quantity": 整数, "coupon": null または {"coupon_code", "coupon_name", "discount_type", "discount_value", "minimum_amount", "valid_from", "valid_to", "is_applicable": 真偽, "inapplicable_reason": null または not_started／expired／below_minimum／empty_cart}, "amounts": {"subtotal", "discount_amount", "discounted_subtotal", "shipping_fee", "tax_amount", "total"}}。items はカートへ追加した順。
- Validation: IF-001 の Bearer 検証と区分判定のみ。
- Error Contract: 401 AUTHENTICATION_REQUIRED／403 PERMISSION_DENIED（管理者）／500 INTERNAL_ERROR（作成途中の利用中カートを取り消す）。
- Timeout／Retry／Idempotency: 再送信は同じ利用中カートを返し、2件目を作成しない。
- Consistency／Ordering: 利用中カートが無い場合は作成する（部分一意インデックス違反時は既存カートを再取得）。金額は照会時点の価格・時刻（clock.now()）で CMP-007 により算出する。

### IF-010 カート明細追加

- 契機／エンドポイント／操作: POST /api/cart/items。操作ID FR-021。成功 200（カート表現）。
- Request Schema: {"sku_id": 整数, "quantity": 整数}
- Response Schema: IF-009 のカート表現。
- Validation: sku_id は必須・整数、quantity は必須・1以上の整数（FR-021 6.9.4 手順3）。不備の全項目を列挙する。NUL（U+0000）を含む値は既存の判定で不備とし、要件・画面要件の理由を返す（EC-034）。
- Error Contract: 401／403（管理者）／400 VALIDATION_ERROR（field：sku_id・quantity）／404 NOT_FOUND（在庫単位なし・非公開を区別しない）／409 QUANTITY_LIMIT_EXCEEDED（context {"sku_id", "limit": 10, "current_quantity", "requested_quantity"}）／409 OUT_OF_STOCK（context {"items": [{"sku_id", "sku", "requested_quantity", "stock_quantity"}]}、1件）／500。
- Timeout／Retry／Idempotency: 処理完了後の再送信は改めて判定し条件を満たせば再加算する（FR-021 6.9.9）。
- Consistency／Ordering: 利用中カート行を FOR UPDATE でロックしてから合算数量を求め、同一カートへの同時追加を直列化する。在庫判定は判定時点の在庫数量。(cart_id, sku_id) 一意で明細は1行。

### IF-011 カート明細数量変更

- 契機／エンドポイント／操作: PATCH /api/cart/items/{cart_item_id}。操作ID FR-022。成功 200（カート表現）。
- Request Schema: {"quantity": 整数}。パス cart_item_id は任意の文字列を受け付ける。
- Response Schema: IF-009 のカート表現。
- Validation: quantity は必須・1以上の整数（FR-022 6.10.4 手順3）。NUL（U+0000）を含む値は既存の判定で不備（EC-034）。
- Error Contract: 401／403／400 VALIDATION_ERROR（field：quantity）／404 NOT_FOUND（本人の利用中カートの明細でない・解釈できない値・削除済み）／409 QUANTITY_LIMIT_EXCEEDED（context は IF-010 と同形、current_quantity は変更前の数量）／409 OUT_OF_STOCK（IF-010 と同形）／500。
- Timeout／Retry／Idempotency: 同一内容の再送信は同じ数量を設定し結果は同じ。
- Consistency／Ordering: カート行ロック後に明細を取得する。先に削除された明細は 404。

### IF-012 カート明細削除

- 契機／エンドポイント／操作: DELETE /api/cart/items/{cart_item_id}。操作ID FR-023。成功 200（カート表現）。
- Request Schema: パス cart_item_id。本文なし。
- Response Schema: IF-009 のカート表現（明細0件ならクーポン適用中でも金額0、inapplicable_reason=empty_cart）。
- Validation: なし。
- Error Contract: 401／403／404 NOT_FOUND／500。
- Timeout／Retry／Idempotency: 再送信は 404 となり明細は1行だけ削除される。
- Consistency／Ordering: カート行ロック下で削除する。クーポンの適用は変更しない。

### IF-013 クーポン適用

- 契機／エンドポイント／操作: POST /api/cart/coupon。操作ID FR-024。成功 200（カート表現）。
- Request Schema: {"coupon_code": 文字列}
- Response Schema: IF-009 のカート表現。
- Validation: coupon_code は前後空白除去・英大文字化後に「^[A-Z0-9-]{1,20}$」（FR-024 6.12.4 手順3〜4）。NUL（U+0000）を含む値はこの形式の不備（EC-034）。
- Error Contract: 401／403／400 VALIDATION_ERROR（field：coupon_code）／409 CART_EMPTY（context {}）／409 COUPON_ALREADY_APPLIED（context {"coupon_code": 適用中のコード}）／409 COUPON_NOT_FOUND（context {}）／409 COUPON_NOT_STARTED・COUPON_EXPIRED（context {"valid_from", "valid_to"}）／409 COUPON_MINIMUM_NOT_MET（context {"minimum_amount", "subtotal"}）／500。判定順は FR-024 6.12.4 の手順順（明細0件→適用中→存在→開始→終了→最低購入金額）。
- Timeout／Retry／Idempotency: 再送信は 409 COUPON_ALREADY_APPLIED となり1回目の適用を維持する。
- Consistency／Ordering: カート行ロック下で判定・適用する。期間判定は clock.now()（秒）で両端を含む。

### IF-014 クーポン解除

- 契機／エンドポイント／操作: DELETE /api/cart/coupon。操作ID FR-025。成功 200（カート表現）。
- Request Schema: 本文なし。
- Response Schema: IF-009 のカート表現（coupon は null、discount_amount は0）。
- Validation: なし。
- Error Contract: 401／403／500。
- Timeout／Retry／Idempotency: 未適用でも正常終了。再送信は変化なし。
- Consistency／Ordering: 利用中カートが無ければ作成する（IF-009 と同じ）。カート行ロック下で解除する。

### IF-015 注文確定

- 契機／エンドポイント／操作: POST /api/orders。操作ID FR-030。成功 201（注文詳細表現）。
- Request Schema: {"recipient_name": 文字列, "postal_code": 文字列, "prefecture_code": "01"〜"47", "address1": 文字列, "address2": 文字列または null（省略可）, "phone_number": 文字列}
- Response Schema（購入者向け注文詳細表現。IF-016・IF-018・IF-019 も同じ形）: {"order_id", "order_number", "status", "ordered_at", "paid_at", "shipped_at", "delivered_at", "cancelled_at", "tracking_number", "items": [{"sku_id", "sku", "product_name", "spec_name", "unit_price", "quantity", "line_amount"}], "coupon": null または {"coupon_code", "discount_type", "discount_value"}, "amounts": {"subtotal", "discount_amount", "discounted_subtotal", "shipping_fee", "tax_amount", "total"}, "shipping_address": {"recipient_name", "postal_code"（数字7桁）, "prefecture_code", "prefecture_name", "address1", "address2", "phone_number"（数字10〜11桁）}, "status_history": [{"from_status": null または状態, "to_status", "changed_at", "actor_role"}], "can_pay": 真偽, "can_cancel": 真偽}。決済記録と実行者の利用者IDは含めない。未発生の日時・未登録の値は null。
- Validation: FR-030 6.15.3・6.15.4 手順3（recipient_name 1〜50、postal_code は「^[0-9]{7}$」または「^[0-9]{3}-[0-9]{4}$」、prefecture_code は 01〜47、address1 1〜100、address2 0〜100（0文字は null）、phone_number は「^[0-9-]+$」かつハイフン除去後10〜11桁）。数字は半角のみ。不備の全項目を列挙する。NUL（U+0000）：postal_code・prefecture_code・phone_number は既存の形式判定で不備（EC-034）、recipient_name・address1・address2 は要件の判定を満たした場合に入力エラー（EC-035。理由「受取人氏名に使用できない文字が含まれています。」「住所1（市区町村・番地）に使用できない文字が含まれています。」「住所2（建物名・部屋番号）に使用できない文字が含まれています。」）。
- Error Contract: 401／403／400 VALIDATION_ERROR（各項目）／409 CART_EMPTY（context {}）／409 PRODUCT_NOT_AVAILABLE（context {"sku_ids": [カート追加順]}）／409 QUANTITY_LIMIT_EXCEEDED（最初の該当明細、context は IF-010 と同形で requested_quantity＝current_quantity）／409 COUPON_NOT_STARTED・COUPON_EXPIRED（context {"valid_from", "valid_to"}）／409 COUPON_MINIMUM_NOT_MET（context {"minimum_amount", "subtotal"}）／409 OUT_OF_STOCK（context {"items": 不足する全在庫単位をカート追加順}）／500 INTERNAL_ERROR（全変更を取消し）。判定順は FR-030 6.15.4 手順1〜9。
- Timeout／Retry／Idempotency: 同一カートの二重送信は1件だけ作成し、後着は 409 CART_EMPTY。
- Consistency／Ordering: 1トランザクションで、利用中カート行を FOR UPDATE（status=active 条件。先行の確定後は再評価で該当なし→CART_EMPTY）→明細の在庫単位を id 昇順に FOR UPDATE→再判定→在庫減算→金額確定（確定時刻＝clock.now() 秒）→注文番号（固定文 SELECT nextval('orders_order_number_seq') で採番。DES-009 Security の許可生SQL⑦）→注文・明細・配送先・履歴登録→カートを ordered。在庫数量は CHECK 制約でも0未満を拒否する。

### IF-016 支払（模擬決済）

- 契機／エンドポイント／操作: POST /api/orders/{order_id}/payment。操作ID FR-031。成功 200（IF-015 の注文詳細表現）。
- Request Schema: {"mock_instruction": "approve" または "decline"}（省略・本文なし・null は approve）
- Response Schema: IF-015 の購入者向け注文詳細表現（status=paid）。
- Validation: mock_instruction は前後空白除去後に approve／decline のいずれか（FR-031 6.16.4 手順3）。NUL（U+0000）を含む値は選択肢外の不備（EC-034）。
- Error Contract: 401／403／400 VALIDATION_ERROR（field：mock_instruction）／404 NOT_FOUND（存在しない・他の購入者の注文・解釈できない値を区別しない）／409 INVALID_ORDER_STATUS（context {"current_status"}。決済要求を送信しない）／409 PAYMENT_DECLINED（context {}。否認の決済記録を確定済み）／502 PAYMENT_SERVICE_ERROR（context {}。連携エラーの決済記録を確定済み）／500 INTERNAL_ERROR（承認の反映途中の障害。全変更を取消し）。
- Timeout／Retry／Idempotency: 決済要求は1回だけ送信し自動再送しない。承認後の再送信は 409 INVALID_ORDER_STATUS（current_status=paid）。否認・連携エラー後の再送信は新しい支払として扱う。
- Consistency／Ordering: 注文行を FOR UPDATE でロックしたまま IF-026 を呼ぶ（最大10秒）。同一注文への同時支払・支払とキャンセルの同時要求は行ロックで直列化され、後着は確定後の状態で判定する。承認の決済記録は部分一意インデックスでも1件に制限する。

### IF-017 注文履歴一覧照会

- 契機／エンドポイント／操作: GET /api/orders?page=。操作ID FR-032。成功 200。
- Request Schema: page（任意）。
- Response Schema: ページング形式（page_size 20）。results の要素 {"order_id", "order_number", "ordered_at", "status", "total", "total_quantity"}。
- Validation: page のみ（IF-001）。NUL（U+0000）を含む page は既存の判定で不備（EC-034）。
- Error Contract: 401／403／400 VALIDATION_ERROR（field：page）／500。
- Timeout／Retry／Idempotency: 照会のみ。
- Consistency／Ordering: 本人の全状態の注文を ordered_at 降順・order_number 降順。

### IF-018 注文詳細照会（購入者）

- 契機／エンドポイント／操作: GET /api/orders/{order_id}。操作ID FR-033。成功 200。
- Request Schema: パス order_id。
- Response Schema: IF-015 の購入者向け注文詳細表現。
- Validation: なし。
- Error Contract: 401／403／404 NOT_FOUND（存在しない・他の購入者の注文・解釈できない値を区別しない）／500。
- Timeout／Retry／Idempotency: 照会のみ。
- Consistency／Ordering: 検索条件に buyer_id＝ログイン中の購入者を含めて取得する（所有者判定）。明細は line_no 昇順、履歴は changed_at 昇順・id 昇順。

### IF-019 注文キャンセル（購入者）

- 契機／エンドポイント／操作: POST /api/orders/{order_id}/cancel。操作ID FR-034。成功 200（IF-015 の注文詳細表現）。
- Request Schema: 本文なし。
- Response Schema: IF-015 の購入者向け注文詳細表現（status=cancelled、can_pay・can_cancel は false）。
- Validation: なし。
- Error Contract: 401／403／404 NOT_FOUND／409 INVALID_ORDER_STATUS（context {"current_status"}）／500（全変更を取消し）。
- Timeout／Retry／Idempotency: 再送信は 409（current_status=cancelled）で在庫は1回だけ戻る。
- Consistency／Ordering: 注文行 FOR UPDATE（buyer_id 条件付き）→状態判定→注文明細の在庫単位を id 昇順に FOR UPDATE→在庫加算→cancelled_at・履歴登録を1トランザクションで行う。決済記録は変更しない。

### IF-020 在庫単位一覧照会

- 契機／エンドポイント／操作: GET /api/admin/skus?sku=&product_name=&supplier_id=&low_stock_only=&page=。操作ID FR-040。成功 200。
- Request Schema: sku（任意）、product_name（任意）、supplier_id（任意、整数文字列）、low_stock_only（任意：true／false、空は指定なし）、page（任意）。
- Response Schema: ページング形式（page_size 50）。results の要素 {"sku_id", "sku", "product_id", "product_code", "product_name", "spec_name", "is_published", "supplier_name", "price", "stock_quantity", "is_low_stock"}。
- Validation: FR-040 6.20.4 手順3〜4（sku は前後空白除去後32文字以下、product_name は100文字以下、supplier_id は登録済み仕入先のID、low_stock_only は true／false、page）。不備の全項目を列挙する。NUL（U+0000）：supplier_id・low_stock_only・page は既存の判定で不備（EC-034）、sku・product_name は入力エラーにせず、他項目に不備がなければ在庫単位を照会せず0件のページング形式を返す（EC-033。要求者の確認の後）。
- Error Contract: 401／403（購入者）／400 VALIDATION_ERROR（field：sku・product_name・supplier_id・low_stock_only・page）／500。
- Timeout／Retry／Idempotency: 照会のみ。
- Consistency／Ordering: 全在庫単位（非公開商品・在庫0を含む）。sku は大文字小文字を区別しない前方一致、product_name は部分一致。並びは SKU のコードポイント昇順。is_low_stock は stock_quantity≦5。

### IF-021 注文一覧検索（管理者）

- 契機／エンドポイント／操作: GET /api/admin/orders?order_number=&status=&ordered_from=&ordered_to=&buyer_email=&page=。操作ID FR-041。成功 200。
- Request Schema: order_number（任意）、status（任意・複数可：created／paid／shipped／delivered／cancelled）、ordered_from・ordered_to（任意、YYYY-MM-DD）、buyer_email（任意）、page（任意）。
- Response Schema: ページング形式（page_size 20）。results の要素 {"order_id", "order_number", "ordered_at", "buyer_email", "buyer_name", "status", "total", "total_quantity"}。
- Validation: FR-041 6.21.4 手順3〜4（order_number は前後空白除去後0文字なら指定なし、それ以外は「^PO-[0-9]{8}$」、status は5値以外を含めば不備・空値は無視・重複は1つに集約、日付は実在日付、ordered_from≦ordered_to、buyer_email は254文字以下、page）。不備の全項目を列挙する（開始＞終了は field=ordered_from）。NUL（U+0000）：order_number・status・ordered_from・ordered_to・page は既存の判定で不備（EC-034）、buyer_email は入力エラーにせず、他項目に不備がなければ注文を照会せず0件のページング形式を返す（EC-033。要求者の確認の後）。
- Error Contract: 401／403（購入者）／400 VALIDATION_ERROR／500。
- Timeout／Retry／Idempotency: 照会のみ。
- Consistency／Ordering: 日付範囲は JST の ordered_from 00:00:00 以上、ordered_to 翌日 00:00:00 未満。buyer_email は大文字小文字を区別しない部分一致。ordered_at 降順・order_number 降順。

### IF-022 注文詳細照会（管理者）

- 契機／エンドポイント／操作: GET /api/admin/orders/{order_id}。操作ID FR-042。成功 200。
- Request Schema: パス order_id。
- Response Schema（管理者向け注文詳細表現。IF-023〜IF-025 も同じ形）: IF-015 の購入者向け表現の全項目に加え、status_history の各要素に "actor_user_id"、および "buyer": {"user_id", "email", "name"}、"payments": [{"result", "amount", "transaction_ref", "processed_at"}]（processed_at 昇順・id 昇順、0件は []）、"can_ship": 真偽、"can_deliver": 真偽 を含む（can_pay・can_cancel も含む）。
- Validation: なし。
- Error Contract: 401／403（購入者）／404 NOT_FOUND／500。
- Timeout／Retry／Idempotency: 照会のみ。
- Consistency／Ordering: 購入者を問わず取得する。操作可否は照会時点の状態から求める。

### IF-023 出荷登録

- 契機／エンドポイント／操作: POST /api/admin/orders/{order_id}/shipment。操作ID FR-043。成功 200（IF-022 の表現）。
- Request Schema: {"tracking_number": 文字列または null（省略可）}
- Response Schema: IF-022 の管理者向け注文詳細表現（status=shipped）。
- Validation: tracking_number は前後空白除去後0文字なら指定なし、1文字以上なら30文字以下かつ「^[A-Za-z0-9-]+$」（大文字小文字は変換しない）。NUL（U+0000）を含む値はこの形式の不備（EC-034）。
- Error Contract: 401／403／400 VALIDATION_ERROR（field：tracking_number）／404 NOT_FOUND／409 INVALID_ORDER_STATUS（context {"current_status"}）／500。
- Timeout／Retry／Idempotency: 再送信は 409（current_status=shipped）で1回目の値を維持する。
- Consistency／Ordering: 注文行 FOR UPDATE→status=paid 確認→shipped_at・tracking_number・履歴を1トランザクションで登録する。

### IF-024 配達完了登録

- 契機／エンドポイント／操作: POST /api/admin/orders/{order_id}/delivery。操作ID FR-044。成功 200（IF-022 の表現）。
- Request Schema: 本文なし。
- Response Schema: IF-022 の管理者向け注文詳細表現（status=delivered）。
- Validation: なし。
- Error Contract: 401／403／404 NOT_FOUND／409 INVALID_ORDER_STATUS（context {"current_status"}）／500。
- Timeout／Retry／Idempotency: 再送信は 409（current_status=delivered）。
- Consistency／Ordering: 注文行 FOR UPDATE→status=shipped 確認→delivered_at・履歴を1トランザクションで登録する。

### IF-025 注文キャンセル（管理者）

- 契機／エンドポイント／操作: POST /api/admin/orders/{order_id}/cancel。操作ID FR-045。成功 200（IF-022 の表現）。
- Request Schema: 本文なし。
- Response Schema: IF-022 の管理者向け注文詳細表現（status=cancelled）。
- Validation: なし。
- Error Contract: 401／403／404 NOT_FOUND／409 INVALID_ORDER_STATUS（context {"current_status"}）／500。
- Timeout／Retry／Idempotency: 再送信は 409（current_status=cancelled）で在庫は1回だけ戻る。
- Consistency／Ordering: IF-019 と同じ手順（buyer_id 条件なし、履歴の実行者は管理者）。商品の公開状態にかかわらず在庫を戻す。

### IF-026 決済要求（PaymentGateway インターフェース）

- 契機／エンドポイント／操作: CMP-009 が支払1回につき1回 charge(request) を呼ぶ。実装クラスは設定 PAYMENT_GATEWAY_CLASS（既定 payments.mock.MockPaymentGateway）から起動時に解決し、利用者入力では変更できない。
- Request Schema: PaymentRequest(order_number: str, amount: int（注文の total、再計算しない）, currency: "JPY", mock_instruction: "approve"／"decline")。個人情報（氏名・住所・電話番号・メールアドレス）を含めない。
- Response Schema: PaymentResponse(result: "approved"／"declined"／その他の値, transaction_ref: str または None, decline_reason: str または None, processed_at: timezone付き日時または None)。模擬実装は approve に対し result=approved・transaction_ref="MOCK-"＋英大文字と数字16文字（secrets で生成）・processed_at=clock.now()、decline に対し result=declined・decline_reason="DECLINED"・processed_at=clock.now() を返す。
- Validation: CMP-009 が応答を検証する。正しい形式は「result が approved で transaction_ref が「^MOCK-[A-Za-z0-9]{16}$」かつ processed_at あり」または「result が declined で decline_reason と processed_at あり」に限る。それ以外は応答不正（連携エラー）。
- Error Contract: 呼出しが例外を送出した場合（接続不可）、10秒以内に結果が得られない場合、応答不正の場合はいずれも連携エラーとし、決済記録（result=error、transaction_ref なし、processed_at＝連携エラーと判定した clock.now()）を確定して 502 PAYMENT_SERVICE_ERROR を返す。外部連携ログに結果を記録し、エラーログに例外の種類を記録する。
- Timeout／Retry／Idempotency: 呼出しはモジュール共有のスレッドプールで実行し future.result(timeout=10) で待つ。10秒超過後に返った結果は破棄し反映しない。自動再送しない。
- Consistency／Ordering: 呼出し中は注文行のロックを保持する。模擬実装はDBにアクセスしない。試験フックが有効な検証環境に限り、遅延秒数・接続不可（例外送出）・応答不正の各パターン（result 不正、transaction_ref 欠落・形式不正、processed_at 欠落、decline_reason 欠落）を返せる。

### IF-027 初期データ一括投入コマンドと定義ファイル

- 契機／エンドポイント／操作: docker compose exec app python manage.py load_initial_data seed/initial_data.json [--reset]。位置引数は定義ファイル1件のみ、指定できるオプションは --reset のみ。URLには公開しない。
- Request Schema: UTF-8（BOM付きも可）のJSONオブジェクト。トップレベルのキーは users・suppliers・categories・products・skus・coupons のみ（いずれも省略可＝0行）。各配列の要素：users {"email", "password"（平文）, "name", "role": buyer／admin}／suppliers {"code", "name"}／categories {"code", "name", "parent_code"（任意）, "display_order"（任意、既定0）}／products {"code", "name", "description"（任意、既定 ""）, "is_published"（任意、真偽、既定 true）, "category_codes"（任意、文字列配列）, "registered_at"（任意、YYYY-MM-DDTHH:MM:SS に任意で +09:00。既定は投入時刻）}／skus {"sku", "product_code", "supplier_code", "spec_name", "price", "stock_quantity"}／coupons {"code", "name", "discount_type": fixed／percent, "discount_value", "minimum_amount"（任意、既定0）, "valid_from", "valid_to"}。行番号は各配列内の1始まりの位置。同梱の定義ファイル：リポジトリの app/seed/initial_data.json は検証環境（docker compose の構成）専用の架空データとし、管理者の初期パスワードは管理者ごとに異なる NFR-SC-16 の条件を満たす架空の値とする（非機能要件 8.2 の脆弱性対策方針の管理者初期パスワード）。本番環境の管理者アカウント作成（稼働開始時の投入。NFR-MG-03、NFR-MG-04）に用いる定義ファイルと初期パスワードは運用者がリポジトリ外で作成・保管し、リポジトリ・コンテナイメージ・ログに含めない。移行リハーサル（NFR-MG-08）の定義ファイルも管理者のメールアドレス・氏名・パスワードを架空の値に置き換えたものとする。同梱ファイルを本番の投入に流用しないことを README の手順に記載する。
- Response Schema: 成功時は終了コード0、標準出力に「初期データ一括投入に成功しました」とデータ別件数（利用者、仕入先、商品分類、商品、商品分類所属、在庫単位、クーポン）。失敗時は終了コード1（引数の誤りは2）、標準エラーに失敗理由と「何も投入しませんでした」、違反は1件1行で「データ名 行番号 項目名 理由」（項目の値は出力しない）。パスワード・メールアドレス・氏名を出力しない。
- Validation: FR-060 6.26.3・6.26.4 手順4〜7（正規化、値域、定義ファイル内と既存データとの一意性、参照整合性、分類の階層3以下と循環）。違反を検出しても判定を続け全件を集める。未定義のトップレベルキー・JSON構文誤り・UTF-8として復号できない場合は解釈不能（ファイル形式の誤り）、配列要素の未定義キーは値域違反とする。NUL（U+0000）：名称・説明・規格名の自由文字列は文字種の違反（理由「使用できない文字が含まれています。」、EC-035）、コード・メールアドレス・利用者区分・割引方式・日時・分類コード配列は既存の形式判定の違反（EC-034）、users.password は判定しない（EC-036）。NUL を含む値は以降の一意性・参照の判定や DB 照会に使わない。
- Error Contract: 引数の誤り（定義ファイル未指定・未定義オプション）、ファイル不存在・読込不可、解釈不能、値域違反、一意性・参照整合性違反、システム障害（FR-060 6.26.7 の各例外）のいずれも、削除・登録を取り消したうえで監査ログ initial_data_load（result=failure、user_id なし、detail は全データ0件の件数）を別トランザクションで1件記録する。システム障害の詳細はエラーログへ記録する。
- Timeout／Retry／Idempotency: 修正後の再実行で重複しない（全件取消しのため）。--reset なしで同じファイルを再実行すると全行が既存データとの業務キー重複で失敗する。--reset ありの再実行は1回実行と同じ状態（監査ログは実行ごとに1件増える）。
- Consistency／Ordering: 1トランザクションで pg_advisory_xact_lock により同時実行を直列化し、検証→（--reset 時）削除対象テーブル（監査ログ以外の全業務テーブルと django_session・accounts_apitoken・web_formsubmission。各テーブルの所有アプリが core.reset の削除対象レジストリへ登録したモデル。DES-003「表現上の補足」の削除、DES-004 依存ルール）を LOCK TABLE … IN EXCLUSIVE MODE の1文で一括ロック（読取りは妨げず、実行中の更新の確定を待ち、以後の更新・行ロックを投入の確定まで待たせる。ロックの順序は accounts_user を先頭とし、続けて削除の固定順とする。ログインを要する更新・ログインは IF-029 のとおり最初の文で accounts_user の行ロックを取るため、accounts_user を先頭にロックすることでロック取得順の逆転によるデッドロックが起きない）→DES-003「表現上の補足」の削除の固定順で、登録済みの各モデルを ORM（QuerySet.delete()）で DELETE（子を先に削除するため連鎖削除・PROTECT 違反は発生しない）→記載順の登録（各配列の記載順に INSERT。商品分類は記載順に id を先に払い出して parent_code を解決し、親が後に記載されていても記載順を登録順とする）→監査ログ success の順に行う。TRUNCATE は使わない（MVCC非安全のため）。登録中の一意制約違反（同時の会員登録等）は一意性違反として失敗にする。照会は IF-029 の read_snapshot で行われるため、投入の確定前に開始した照会は投入前、確定後に開始した照会は投入後の状態だけを読み、削除・登録の途中の状態は見えない。--reset 完了後は削除前のトークン・セッションが存在しないため、それらによる要求は認証エラーになる。投入の実行中に開始した要求は次のとおり逐次実行と同じ結果になる：照会は投入前または投入後の状態だけを返し、認証の通過後に投入が確定した照会（購入者向け・管理者向けとも）は IF-029 の要求者の確認で認証エラーになる（EC-030）。更新・ログイン・ログアウトは最初の文（利用者行の FOR KEY SHARE）で投入の確定を待ち、確定後の状態で判定される（削除済みの要求者は 401、EC-031）。画面の要求で応答時のセッション保存が削除済みのセッションに当たった場合は IF-028 の「ログイン状態の喪失」の扱いで SCR-004 へ遷移し、400 を返さない（EC-029）。

### IF-028 画面ルーティング・フォーム契約

- 契機／エンドポイント／操作: 下表の画面URL。更新はすべてPOSTで、CSRFトークン（csrfmiddlewaretoken）と送信トークン（submission_token、CMP-015）を必須とする。未ログインで認証要の画面・操作を要求した場合は 302 で /login/?next=元の画面のGETパス へ遷移する。権限なし・対象なし・システムエラーは SCR-901 をそれぞれ 403・404・500 で表示する。
- Request Schema: フォーム項目名は IF-002〜IF-025 の要求項目名と同じ snake_case（例 SCR-006 は recipient_name・postal_code・prefecture_code・address1・address2・phone_number、SCR-005 の数量変更は quantity、SCR-008 は mock_instruction）。ページ・検索条件はクエリパラメータで IF-007・IF-017・IF-020・IF-021 と同名。
- Response Schema: HTML（UTF-8）。全画面に検証用途表示「稼働確認用：決済・出荷は模擬です。実際の支払・商品発送は行いません。」、共通表示（来訪者・購入者向け／管理者向け）、ページタイトル「画面名｜MiniCommerce」を含める。更新成功は Post/Redirect/Get（302）で結果画面へ遷移し、完了メッセージはセッションのフラッシュメッセージで表示する。取消できない5操作（注文確定、注文キャンセル（購入者・管理者）、出荷登録、配達完了登録、カート明細の削除）のフォームは data-confirm 属性に確認文言（操作名と注文番号または商品名）を持ち、同梱の JavaScript（静的ファイル。Content-Security-Policy の default-src 'self' に適合し、インラインスクリプトを使わない）が送信時に window.confirm を表示して、取消時は送信しない（NFR-US-09）。全操作はネイティブのフォーム部品（a・button・input・select・textarea）で構成し、キーボード（Tab・Shift+Tab・Enter・Space・矢印キー）だけで操作できる（NFR-US-07）。html 要素は lang="ja"、入力部品は label と関連付け、エラーは aria-describedby で項目と関連付ける（NFR-US-05、NFR-LG-08）。表示領域1280×720で横スクロールが出ないレイアウトとする（NFR-US-02）。画面の全応答（HTML と302。静的ファイルを除く）に Cache-Control: no-store を付与し、ログイン後の個人情報を含む画面をブラウザ・中間キャッシュに残さない（CMP-013 のセキュリティヘッダー付与）。
- Validation: サービス（IF-029）の検証結果をそのまま用い、入力エラーは項目近傍に全項目分を表示し入力値を保持する（パスワードは保持しない）。戻り先 next は「/」で始まり「//」「/\」で始まらない同一サイト内の画面パスで、URL解決できる画面（/api で始まらない）の場合だけ採用し、それ以外は破棄して利用者区分の既定画面（購入者 SCR-001、管理者 SCR-102）へ遷移する。NUL（U+0000）を含む next は破棄、セッション Cookie のセッションキーが NUL を含む場合は存在しないセッション（未ログイン）として扱う（EC-037）。NUL を含む検索条件は SCR-001・SCR-101・SCR-102 で該当0件の通常表示（EC-033）、ログインのメールアドレスの NUL は SCR-004 の認証失敗表示（EC-032）、保存項目の NUL は項目近傍の入力エラー（EC-035）とし、API と同じ判定・通知内容にする。
- Error Contract: 業務エラーは操作した画面（または機能要件で定める遷移先）の上部メッセージ領域、入力エラーは項目近傍、認証エラー・認証失敗は SCR-004、権限なし・対象なし・システムエラーは SCR-901（種別の文言のみ、内部情報なし）。CSRF検証失敗は 403 の SCR-901（権限なしと同じ文言）。ログイン状態の喪失（EC-029）：(1) サービスが AuthenticationRequired を送出した場合（ビュー・context processor を問わない。--reset で要求者の利用者行が削除済み）と、(2) 応答時のセッション保存が更新0件で失敗した場合（Django の UpdateError と、それを変換した SessionInterrupted。--reset によるセッション行の削除、または同じセッションの別要求によるログアウト。保存失敗の後に当該セッションキーの行が存在しないことを確認した場合に限る）は、Django 標準の 400 Bad Request を返さず、ビューの応答を破棄して未ログインの新しいセッションを発行し、要求を未ログインとして扱った場合（機能要件の共通規則の未ログイン時の扱い）の応答に置き換える。ログインを要する画面・操作（CMP-004 の許可区分表で来訪者不可）は 302 で /login/?next=元画面のGETパス へ遷移し、認証エラーの文言（DES-008 の認証エラー行。ログインが必要な旨）を新しいセッションのフラッシュメッセージで表示する（POST の更新は再実行しない）。来訪者も可の画面・操作（SCR-001〜SCR-004、会員登録）は、(1) では同じGETパスへ302して来訪者として表示し直し、(2) ではビューの応答（画面・遷移先）を維持してフラッシュメッセージだけを新しいセッションへ移す。セッション行が存在するのに保存に失敗した場合（DB障害）はシステムエラー（500 の SCR-901）とする。(2) は web/middleware.py の LoginStateSessionMiddleware（django.contrib.sessions.middleware.SessionMiddleware を置き換える派生クラス。MIDDLEWARE の同じ位置に置く）、(1) は画面の業務例外の表示先振分け（process_exception）で実現する（CMP-001）。
- Timeout／Retry／Idempotency: 処理完了までの重複POSTは CMP-015 で1回だけ処理する。セッションは最終要求から30分の無操作で切断する。ログイン状態の喪失（Error Contract）で SCR-004 へ遷移した場合、元の POST の更新は自動で再実行しない（再ログイン後に利用者が改めて操作する）。
- Consistency／Ordering: 画面は同じサービス関数を呼ぶため、API と同一の判定・結果となる。

| パス | メソッド | 画面・操作 | 要件 | 許可区分 | 成功時の応答 |
| --- | --- | --- | --- | --- | --- |
| / | GET | SCR-001 商品一覧（クエリ category_id・keyword・sort・page） | FR-010、FR-011 | 全利用者 | 200 |
| /products/{product_id}/ | GET | SCR-002 商品詳細 | FR-012 | 全利用者（管理者には追加操作を表示しない） | 200 |
| /products/{product_id}/cart-items | POST | SCR-002 カートに入れる（sku_id・quantity） | FR-021 | 購入者 | 302 SCR-002（追加した旨） |
| /register/ | GET・POST | SCR-003 会員登録 | FR-001 | 全利用者 | 302 SCR-004（完了メッセージ） |
| /login/ | GET・POST | SCR-004 ログイン（next 任意） | FR-002 | 全利用者 | 302 戻り先または既定画面 |
| /logout/ | POST | 共通表示のログアウト | FR-003 | 購入者・管理者 | 302 SCR-001（ログアウトしました。） |
| /cart/ | GET | SCR-005 カート | FR-020、FR-026 | 購入者 | 200 |
| /cart/items/{cart_item_id}/quantity | POST | SCR-005 数量を変更 | FR-022 | 購入者 | 302 SCR-005 |
| /cart/items/{cart_item_id}/delete | POST | SCR-005 削除（確認後） | FR-023 | 購入者 | 302 SCR-005 |
| /cart/coupon | POST | SCR-005 クーポン適用（coupon_code） | FR-024 | 購入者 | 302 SCR-005 |
| /cart/coupon/delete | POST | SCR-005 クーポン解除 | FR-025 | 購入者 | 302 SCR-005 |
| /checkout/ | GET・POST | SCR-006 注文手続き（確認後に確定） | FR-020、FR-026、FR-030 | 購入者 | 302 SCR-007 |
| /orders/{order_id}/complete/ | GET | SCR-007 注文完了 | FR-033 | 購入者（本人） | 200 |
| /orders/{order_id}/payment/ | GET・POST | SCR-008 支払（mock_instruction、既定 approve） | FR-031、FR-033 | 購入者（本人） | 302 SCR-010（支払完了） |
| /orders/ | GET | SCR-009 注文履歴一覧（page） | FR-032 | 購入者 | 200 |
| /orders/{order_id}/ | GET | SCR-010 注文詳細 | FR-033 | 購入者（本人） | 200 |
| /orders/{order_id}/cancel | POST | SCR-010 キャンセルする（確認後） | FR-034 | 購入者（本人） | 302 SCR-010（キャンセル完了） |
| /admin/skus/ | GET | SCR-101 在庫単位一覧（管理） | FR-040 | 管理者 | 200 |
| /admin/orders/ | GET | SCR-102 注文一覧（管理） | FR-041 | 管理者 | 200 |
| /admin/orders/{order_id}/ | GET | SCR-103 注文詳細（管理） | FR-042 | 管理者 | 200 |
| /admin/orders/{order_id}/shipment | POST | SCR-103 出荷登録（tracking_number、確認後） | FR-043 | 管理者 | 302 SCR-103 |
| /admin/orders/{order_id}/delivery | POST | SCR-103 配達完了登録（確認後） | FR-044 | 管理者 | 302 SCR-103 |
| /admin/orders/{order_id}/cancel | POST | SCR-103 キャンセル（確認後） | FR-045 | 管理者 | 302 SCR-103 |
| （各画面の例外時） | GET・POST | SCR-901 エラー（権限なし 403・対象なし 404・システムエラー 500） | FR-001〜FR-045 | 全利用者 | 該当なし（エラー表示） |

### IF-029 アプリケーションサービス呼出し契約

- 契機／エンドポイント／操作: 提示層（CMP-001・CMP-002）と CMP-011 が下表の関数を呼ぶ。第1引数 actor は Actor(user_id: int または None, role: "buyer"／"admin"／None) で、提示層がセッションまたはトークンから構成する。サービスは actor を信頼して業務判定（所有者判定・実行者の記録）を行い、認証・区分判定は呼出し前に CMP-004 で済ませる。
- Request Schema: 入力は提示層が受け取った生の値（文字列・数値・None）を dict で渡し、正規化・検証はサービスが行う（画面とAPIで同じ判定にするため）。主な関数：accounts.services.register(actor, data)、login_api(data)、login_web(request, data)、logout_api(actor, token_digest)、logout_web(request)、get_me(actor)／catalog.services.list_categories()、search_products(query)、get_product(product_id)、list_skus_admin(actor, query)、list_suppliers(actor)／cart.services.get_cart(actor)、add_item(actor, data)、change_quantity(actor, cart_item_id, data)、remove_item(actor, cart_item_id)、apply_coupon(actor, data)、remove_coupon(actor)／orders.services.place_order(actor, data)、list_my_orders(actor, query)、get_my_order(actor, order_id)、cancel_my_order(actor, order_id)、search_orders_admin(actor, query)、get_order_admin(actor, order_id)、ship_order(actor, order_id, data)、deliver_order(actor, order_id)、cancel_order_admin(actor, order_id)／payments.services.pay(actor, order_id, data)。ログインを要する関数は全て第1引数に actor を受け取る（管理者向け照会を含む）。要求者の確認関数は accounts.services に置き（lock_actor(actor)：更新・ログアウト用の FOR KEY SHARE 取得。Django ORM では FOR KEY SHARE を表現できないため Manager.raw で固定文「SELECT id, password, last_login, email, name, role, registered_at FROM accounts_user WHERE id = %s FOR KEY SHARE」を実行し actor.user_id をパラメータで渡す。ログインの照合行は同じ列・ロック句で WHERE email = %s とし正規化後のメールアドレスをパラメータで渡す（DES-009 Security の許可生SQL⑥）、ensure_actor(actor)：照会のスナップショット内の存在確認）、各サービスはこれを呼ぶ。
- Response Schema: 不変のデータクラス（CartView、OrderDetailView、AdminOrderDetailView、Page[T]、ProductDetailView 等）。提示層はこれをJSONまたはテンプレート文脈へ変換する。
- Validation: 各関数が要件の入力条件を判定し、不備の全項目を ValidationError(details) で送出する。NUL（U+0000）を含む値は DES-008「NUL（U+0000）を含む入力の扱い」の区分（EC-032〜EC-037）で処理し、DB の問合せ・登録に渡さない（要件の判定を先に行い、NUL 専用の判定で要件の理由を上書きしない）。
- Error Contract: core.errors の業務例外（ValidationError、AuthenticationRequired、InvalidCredentials、PermissionDenied、NotFound、BusinessError（code・context 付き）、PaymentServiceError、SystemError）を送出する。対応は DES-008。
- Timeout／Retry／Idempotency: サービスは自動再試行しない。トランザクション境界はサービス関数の内側で宣言し、提示層では宣言しない（ATOMIC_REQUESTS は無効）。照会関数（get_me、list_categories、search_products、get_product、list_skus_admin、list_suppliers、list_my_orders、get_my_order、search_orders_admin、get_order_admin）は core.db.read_snapshot() の中で実行する。read_snapshot は最外側では transaction.atomic を開始して最初の文で SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY を発行し、既に atomic の内側で呼ばれた場合（更新関数が応答の表現を組み立てる場合、試験のトランザクション内）は外側のトランザクションに参加する。読取り専用トランザクションは更新しないため直列化失敗が起きず、再試行しない。更新関数は transaction.atomic（READ COMMITTED）で実行する。
- Consistency／Ordering: 同じ関数を画面・APIの双方が呼ぶため、判定順序・context・金額計算は同一になる。要求者の確認（初期データ一括投入の --reset との同時実行を逐次実行と同じ結果にする。FR-060 6.26.9）：①ログインを要する照会関数（get_me、list_my_orders、get_my_order、list_skus_admin、list_suppliers、search_orders_admin、get_order_admin）は read_snapshot の中の最初の問合せとして ensure_actor で actor.user_id の利用者行を読み、存在しない場合は AuthenticationRequired を送出する。スナップショットが投入の確定前に始まれば投入前の状態を返し、確定後に始まれば認証エラーになるため、削除前のログイン状態へ投入後のデータを返さない。②ログインを要する更新関数（logout_api、logout_web、get_cart、add_item、change_quantity、remove_item、apply_coupon、remove_coupon、place_order、pay、cancel_my_order、cancel_order_admin、ship_order、deliver_order）は transaction.atomic 開始後の最初の文で lock_actor により actor.user_id の利用者行を SELECT … FOR KEY SHARE で取得し、0件なら AuthenticationRequired を送出する。この文より前にDBを読まない（入力値だけの形式検証は前に行ってよい）。--reset の実行中は accounts_user の EXCLUSIVE ロックによりこの文で投入の確定を待ち、確定後の状態で判定されるため、削除済みの要求者は対象なし（404）・業務エラー（409）より先に認証エラーになる。③ログイン（login_api、login_web）は transaction.atomic 開始後の最初の文で email に一致する利用者行を SELECT … FOR KEY SHARE で取得してから照合する（--reset の実行中は投入の確定を待ち、確定後の利用者で照合するため、削除済み利用者へのトークン・セッションの発行や外部キー違反の 500 にならない）。ロック順序は「要求者の利用者行 → カート → 注文 → 在庫単位（ID昇順）」とする（DES-009 横断的な設計判断）。FOR KEY SHARE は利用者の非キー列の更新（last_login）と競合しない。利用者IDのシーケンスは --reset で巻き戻さないため、削除前の利用者IDが投入後の別の利用者に一致することはない。
