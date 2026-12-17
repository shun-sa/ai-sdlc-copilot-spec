---
document_type: SPEC_DESIGN
design_id: DES-006
title: シーケンス図
status: FINAL
applicability: APPLICABLE
related_requirement_ids: [FR-001, FR-002, FR-003, FR-004, FR-010, FR-011, FR-012, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025, FR-026, FR-030, FR-031, FR-032, FR-033, FR-034, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, FR-060, IFR-001, UC-001, UC-002, UC-003, UC-004, UC-005, UC-006, UC-007, UC-008, UC-009, UC-010, UC-011, UC-012, UC-013, NFR-PF-07, NFR-SC-09, NFR-US-10]
---

# シーケンス図

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は明示マーカーで記録する。本書のFINAL時点で未確定事項はない。各要求の項目・エラーコードは DES-005、ロック順序・トランザクションの方針は DES-009 と DES-008 を正本とする。

## シナリオ一覧

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831543&cot=14)*

| Sequence ID | シナリオ | 関連ユースケース／要件 | 正常／代替／異常 |
| --- | --- | --- | --- |
| SEQ-001 | 会員登録（画面・API） | UC-001、FR-001 | 正常（入力エラー・メール登録済み・同時登録の代替を含む） |
| SEQ-002 | ログイン（API：トークン発行、画面：セッション開始と戻り先） | UC-002、FR-002、FR-004 | 正常（認証失敗の監査記録を含む） |
| SEQ-003 | ログアウト（API・画面） | UC-002、FR-003 | 正常（ログアウト済みトークンの異常を含む） |
| SEQ-004 | 商品分類一覧・商品一覧検索・商品詳細照会 | UC-003、FR-010、FR-011、FR-012 | 正常（入力エラー・対象なしを含む） |
| SEQ-005 | カート照会・明細追加・数量変更・削除 | UC-004、FR-020、FR-021、FR-022、FR-023、FR-026 | 正常（数量上限・在庫不足・同時追加を含む） |
| SEQ-006 | クーポン適用・解除 | UC-005、FR-024、FR-025、FR-026 | 正常（適用済み・期間外・最低購入金額未満を含む） |
| SEQ-007 | 注文確定（在庫一括引当） | UC-006、FR-030、FR-026、NFR-PF-07 | 正常（同時確定の在庫不足・二重送信・途中障害を含む） |
| SEQ-008 | 支払（模擬決済） | UC-007、FR-031、IFR-001 | 正常・代替（否認）・異常（タイムアウト・接続不可・応答不正） |
| SEQ-009 | 注文履歴一覧・注文詳細照会（購入者） | UC-008、FR-032、FR-033 | 正常（他人の注文は対象なし） |
| SEQ-010 | 注文キャンセル（購入者・管理者） | UC-009、UC-012、FR-034、FR-045 | 正常（状態不正・同時キャンセルを含む） |
| SEQ-011 | 在庫単位一覧照会 | UC-010、FR-040 | 正常（入力エラーを含む） |
| SEQ-012 | 注文一覧検索・注文詳細（管理者）・出荷登録・配達完了登録 | UC-011、FR-041、FR-042、FR-043、FR-044 | 正常（状態不正を含む） |
| SEQ-013 | 初期データ一括投入 | UC-013、FR-060 | 正常・異常（違反の全件通知・--reset・障害） |
| SEQ-014 | 画面の認証切れ・権限なし・ログイン状態の喪失と戻り先 | UC-002、FR-020、FR-021、FR-060、NFR-SC-09 | 代替（無操作30分・未ログイン・権限なし・--reset や並行ログアウトによるセッション行の削除） |
| SEQ-015 | 画面の二重送信防止 | UC-006、UC-007、FR-030、FR-031、NFR-US-10 | 代替（処理中の重複送信） |

## SEQ-001 会員登録

```mermaid
sequenceDiagram
  actor Visitor as 来訪者
  participant P as CMP-001／CMP-002 提示層
  participant ACC as CMP-003 会員・認証サービス
  participant DB as CMP-014 PostgreSQL
  Visitor->>P: 会員登録（email・password・password_confirmation・name）
  P->>ACC: register(actor, data)
  ACC->>ACC: 前後空白除去・email英小文字化・全項目検証
  alt 入力エラー
    ACC-->>P: ValidationError（不備の全項目）
    P-->>Visitor: API 400 VALIDATION_ERROR／画面は項目近傍に表示（パスワード欄は空）
  else 入力OK
    ACC->>DB: BEGIN、利用者INSERT（role=buyer、PBKDF2ハッシュ）
    alt email一意制約違反（登録済み・同時登録の後着）
      DB-->>ACC: IntegrityError
      ACC-->>P: BusinessError EMAIL_ALREADY_REGISTERED（ROLLBACK）
      P-->>Visitor: API 409／画面はSCR-003上部に表示
    else 登録成功
      DB-->>ACC: COMMIT
      ACC-->>P: 利用者情報
      P-->>Visitor: API 201（トークンなし）／画面はSCR-004へ302し完了メッセージ
    end
  end
```

- 事前条件: 認証不要（ログイン中の購入者・管理者も実行可）。画面からのPOSTはCSRFトークンと送信トークンが有効であること。
- 代替／異常フロー: 氏名が要件の判定を満たし NUL（U+0000）を含む場合は入力エラー（EC-035）、メールアドレスの NUL は形式違反（EC-034）、パスワード・パスワード（確認）の NUL は判定しない（EC-036）。登録済みの判定は事前検索ではなく一意制約違反の捕捉で行い、同時登録でも1件だけ登録する（FR-001 6.1.9）。DB障害は 500 INTERNAL_ERROR／SCR-901（システムエラー）で、登録はロールバックされる。
- トランザクション／非同期処理上の注意: 自動ログインしない。監査ログは記録しない（機能要件 7.5）。

## SEQ-002 ログイン

```mermaid
sequenceDiagram
  actor User as 利用者
  participant P as CMP-001／CMP-002 提示層
  participant ACC as CMP-003 会員・認証サービス
  participant AUD as CMP-012 監査ログ記録
  participant DB as CMP-014 PostgreSQL
  User->>P: ログイン（email・password、画面は next 任意）
  P->>ACC: login_api(data)／login_web(request, data)
  ACC->>ACC: email正規化・未入力判定
  alt 正規化後の email が NUL（U+0000）を含む（EC-032）
    ACC->>ACC: 照合行を照会せず利用者なしとする（ダミーのパスワード照合）
  else それ以外
    ACC->>DB: BEGIN、email完全一致の利用者行を SELECT … FOR KEY SHARE（--reset の実行中は投入の確定を待ち、確定後の利用者で照合する）
  end
  alt 利用者なし・パスワード不一致
    ACC->>DB: ROLLBACK（照合行を照会した場合）
    ACC->>AUD: record(login_failure, user_id=特定できた利用者または None, failure)
    AUD->>DB: 独立トランザクションでINSERT・COMMIT
    ACC-->>P: InvalidCredentials
    P-->>User: API 401 INVALID_CREDENTIALS／画面はSCR-004に誤りの旨（どちらが誤りか区別しない）
  else 照合成功
    alt API
      ACC->>DB: APIトークンINSERT（token_digest、expires_at=now+24h）
    else 画面
      ACC->>ACC: django.contrib.auth.login（セッションキー再生成、last_activity設定）
    end
    ACC->>AUD: record(login_success, user_id, success)
    AUD->>DB: INSERT（同一トランザクション）
    ACC->>DB: COMMIT
    ACC-->>P: トークンと有効期限・利用者情報
    P-->>User: API 200 {token, expires_at, user}／画面は戻り先（検証済み）または SCR-001（購入者）・SCR-102（管理者）へ302
  end
```

- 事前条件: 認証不要。既存のログイン状態（他端末・他トークン）は維持する（多重ログイン）。
- 代替／異常フロー: 未入力は 400 で監査ログを記録しない。正規化後のメールアドレスが NUL（U+0000）を含む場合は入力エラーにせず、照合行を DB に照会しないで利用者なしと同じ認証失敗（監査ログ login_failure、user_id なし）とする（EC-032。NUL を含むメールアドレスの利用者は登録されないため結果は照会した場合と同じ）。パスワードの NUL は判定せず通常どおり照合する（EC-036）。利用者不存在時もダミーのパスワード照合を行い、応答時間で登録有無が分かりにくいようにする。戻り先が同一サイトの画面パスでない場合は破棄して既定画面へ遷移する。戻り先の画面の権限がない区分でログインした場合は遷移後に SCR-901（権限なし）となる。
- トランザクション／非同期処理上の注意: 成功時のログイン状態開始と監査ログは同一トランザクション（監査記録の失敗でログイン状態を残さない。画面は 500 応答時にセッションを保存しない Django の挙動を利用）。失敗時の監査ログは業務エラー応答の前に確定させる。照合対象の利用者行の FOR KEY SHARE をトランザクションの最初の文とするため、初期データ一括投入の --reset と並行したログインは投入の確定後の利用者で判定され、削除済み利用者へのトークン・セッションの発行や外部キー違反の 500 にならない（EC-031）。

## SEQ-003 ログアウト

```mermaid
sequenceDiagram
  actor User as 購入者・管理者
  participant P as CMP-001／CMP-002 提示層
  participant ACC as CMP-003 会員・認証サービス
  participant AUD as CMP-012 監査ログ記録
  participant DB as CMP-014 PostgreSQL
  User->>P: ログアウト（APIは Bearer、画面はPOST）
  P->>ACC: logout_api(actor, token_digest)／logout_web(request)
  ACC->>DB: BEGIN、要求者の利用者行を SELECT … FOR KEY SHARE（lock_actor。0件なら AuthenticationRequired）
  alt API
    ACC->>DB: UPDATE apitoken SET revoked_at=now WHERE token_digest=? AND revoked_at IS NULL
    alt 更新0件（同時ログアウトの後着）
      ACC->>DB: ROLLBACK
      ACC-->>P: AuthenticationRequired
      P-->>User: 401 AUTHENTICATION_REQUIRED
    end
  end
  ACC->>AUD: record(logout, user_id, success)
  AUD->>DB: INSERT
  ACC->>DB: COMMIT
  opt 画面
    ACC->>ACC: セッションをflush（監査記録の確定後）
  end
  P-->>User: API 204／画面は SCR-001 へ302（ログアウトしました。）
```

- 事前条件: ログイン状態が有効（APIは失効・期限切れでないトークン、画面は無操作30分未満のセッション）。
- 代替／異常フロー: 無効なログイン状態は API 401、画面は SCR-004 へ遷移する。監査ログの記録失敗時はロールバックし、ログイン状態は有効のまま（500／SCR-901）。
- トランザクション／非同期処理上の注意: 同じ利用者の他のトークン・セッションは終了しない。画面のログアウトと同じセッションの並行要求は、並行要求の応答時のセッション保存が更新0件となるため IF-028 のログイン状態の喪失として SCR-004 へ遷移する（400 にしない。EC-029）。

## SEQ-004 商品分類一覧・商品一覧検索・商品詳細照会

```mermaid
sequenceDiagram
  actor User as 来訪者・購入者・管理者
  participant P as CMP-001／CMP-002 提示層
  participant CAT as CMP-005 カタログサービス
  participant PR as CMP-007 金額計算
  participant DB as CMP-014 PostgreSQL
  User->>P: SCR-001表示／GET /api/categories・/api/products
  P->>CAT: list_categories()
  CAT->>DB: BEGIN、SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY（read_snapshot）
  CAT->>DB: 全分類SELECT、COMMIT
  CAT->>CAT: 木を構築し深さ優先・同一親内 display_order→名称（C照合）→id で整列
  P->>CAT: search_products(query)
  CAT->>CAT: 正規化・全項目検証（不備は ValidationError）
  CAT->>DB: BEGIN、SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY（read_snapshot）
  CAT->>DB: 公開かつ在庫単位ありの商品を分類配下・キーワードで絞込み、MIN(price)を集計、並び順でORDER BY、20件LIMIT/OFFSET、総件数COUNT、所属分類・在庫単位を prefetch（同一スナップショット）、COMMIT
  CAT->>PR: price_incl_tax(min_price)
  CAT-->>P: Page（results・page・page_size・total_count・total_pages）
  User->>P: SCR-002表示／GET /api/products/{product_id}
  P->>CAT: get_product(product_id)
  CAT->>DB: BEGIN（read_snapshot）、整数として解釈できればIDで取得（公開・在庫単位あり）
  alt 該当なし・非公開・在庫単位なし・解釈不能
    CAT-->>P: NotFound
    P-->>User: API 404／画面は SCR-901（対象なし）
  else 該当あり
    CAT->>DB: 在庫単位をSKU（C照合）昇順で取得（同一スナップショット）、COMMIT
    CAT->>PR: price_incl_tax(price)
    CAT-->>P: 商品詳細（仕入先情報なし）
    P-->>User: 200（管理者には「カートに入れる」を表示しない）
  end
```

- 事前条件: 認証不要。
- 代替／異常フロー: 総ページ数を超える page は空の results。分類IDが登録済みでない場合は入力エラー。キーワードが NUL（U+0000）を含み他の項目に不備がない場合は、商品を照会せず0件のページング形式を返す（EC-033。入力エラーにしない）。分類ID・並び順・ページの NUL は既存の判定で入力エラー（EC-034）。
- トランザクション／非同期処理上の注意: 照会のみでロックを取らない。各照会関数は read_snapshot（REPEATABLE READ・READ ONLY）の1トランザクションで、総件数COUNT・20件のページ・所属分類と在庫単位の prefetch・最低価格の集計を同じスナップショットから読むため、初期データ一括投入（SEQ-013）の実行中でも投入前または投入後の一方の状態だけを返す（FR-060 6.26.9）。N+1を避けるため所属分類・在庫単位は prefetch で一括取得する。

## SEQ-005 カート照会・明細追加・数量変更・削除

```mermaid
sequenceDiagram
  actor Buyer as 購入者
  participant P as CMP-001／CMP-002 提示層
  participant ACL as CMP-004 アクセス制御
  participant CART as CMP-006 カートサービス
  participant PR as CMP-007 金額計算
  participant DB as CMP-014 PostgreSQL
  Buyer->>P: POST /api/cart/items {sku_id, quantity}（画面は SCR-002 のカートに入れる）
  P->>ACL: authorize(FR-021, user)
  ACL-->>P: 未ログインは認証エラー、管理者は権限エラー
  P->>CART: add_item(actor, data)
  CART->>CART: 入力検証（整数・1以上）
  CART->>DB: BEGIN、要求者の利用者行を SELECT … FOR KEY SHARE（lock_actor。0件なら AuthenticationRequired）
  CART->>DB: 在庫単位と商品の公開状態を取得
  alt 在庫単位なし・非公開
    CART-->>P: NotFound（ROLLBACK）
  end
  CART->>DB: 利用中カートを SELECT FOR UPDATE（無ければINSERT、一意制約違反なら再取得してロック）
  CART->>DB: 同一在庫単位の明細数量を取得し合算数量を計算
  alt 合算数量が10超
    CART-->>P: BusinessError QUANTITY_LIMIT_EXCEEDED（ROLLBACK、カート不変）
  else 合算数量が在庫数量超
    CART-->>P: BusinessError OUT_OF_STOCK（ROLLBACK）
  else OK
    CART->>DB: 明細をUPDATEまたはINSERT、カートupdated_at更新
    CART->>PR: calculate(lines, coupon, now)
    CART->>DB: COMMIT
    CART-->>P: カート内容
    P-->>Buyer: API 200 カート表現／画面はSCR-002へ302（追加した旨、合計点数更新）
  end
```

- 事前条件: 購入者としてログイン中。カート照会（FR-020）は利用中カートが無ければ作成して返す。
- 代替／異常フロー: 数量変更（FR-022）・削除（FR-023）は、カート行ロック後に「本人の利用中カートの明細」であるかを判定し、該当しなければ 404。数量変更は上限10・在庫数量で判定する。削除してもクーポンの適用は維持し、明細0件なら金額0・適用不可理由「カート明細0件」。
- トランザクション／非同期処理上の注意: 同一カートへの操作はカート行のロックで直列化し、逐次実行と同じ結果にする。在庫数量は参照のみで変更しない（引当は注文確定時）。カート照会（get_cart）を含む全操作は、トランザクションの最初の文で要求者の利用者行を FOR KEY SHARE で取得し（DES-005 IF-029）、初期データ一括投入の --reset の実行中はここで投入の確定を待ち、削除済みなら在庫単位なし（404）より先に認証エラーとする（EC-031）。

## SEQ-006 クーポン適用・解除

```mermaid
sequenceDiagram
  actor Buyer as 購入者
  participant P as CMP-001／CMP-002 提示層
  participant CART as CMP-006 カートサービス
  participant CLK as CMP-013 時計
  participant PR as CMP-007 金額計算
  participant DB as CMP-014 PostgreSQL
  Buyer->>P: POST /api/cart/coupon {coupon_code}
  P->>CART: apply_coupon(actor, data)
  CART->>CART: 前後空白除去・英大文字化・形式検証
  CART->>DB: BEGIN、要求者の利用者行を FOR KEY SHARE（lock_actor）、利用中カートを SELECT FOR UPDATE（無ければ明細0件扱い）
  CART->>CART: 明細0件→CART_EMPTY、適用中→COUPON_ALREADY_APPLIED
  CART->>DB: コード完全一致でクーポン検索（無ければ COUPON_NOT_FOUND）
  CART->>CLK: now()（秒切捨て）
  CART->>CART: now＜開始→COUPON_NOT_STARTED、now＞終了→COUPON_EXPIRED、小計＜最低購入金額→COUPON_MINIMUM_NOT_MET
  alt いずれかに該当
    CART-->>P: BusinessError（ROLLBACK、適用状態不変）
  else 条件を満たす
    CART->>DB: cart.coupon_id 設定・updated_at 更新・COMMIT
    CART->>PR: calculate(lines, coupon, now)
    CART-->>P: カート内容（is_applicable=true）
  end
  Buyer->>P: DELETE /api/cart/coupon
  P->>CART: remove_coupon(actor)
  CART->>DB: BEGIN、要求者の利用者行を FOR KEY SHARE（lock_actor）、利用中カートを取得または作成し FOR UPDATE、適用中なら coupon_id を NULL に
  CART-->>P: カート内容（割引0）
```

- 事前条件: 購入者としてログイン中。
- 代替／異常フロー: 判定順は FR-024 6.12.4 の手順順。解除は未適用でも正常終了。
- トランザクション／非同期処理上の注意: 適用済みクーポンが後に条件を満たさなくなっても自動で外さず、照会のたびに CMP-007 が適用可否と理由を算出する。

## SEQ-007 注文確定

```mermaid
sequenceDiagram
  actor Buyer as 購入者
  participant P as CMP-001／CMP-002 提示層
  participant ORD as CMP-008 注文サービス
  participant CLK as CMP-013 時計・試験フック
  participant PR as CMP-007 金額計算
  participant DB as CMP-014 PostgreSQL
  Buyer->>P: POST /api/orders（配送先）／画面は SCR-006 で確認に承諾後POST
  P->>ORD: place_order(actor, data)
  ORD->>ORD: 配送先の全項目検証（不備は ValidationError）
  ORD->>CLK: now()（確定時刻、秒切捨て）
  ORD->>DB: BEGIN、要求者の利用者行を FOR KEY SHARE（lock_actor。0件なら AuthenticationRequired）、SELECT cart WHERE buyer=? AND status='active' FOR UPDATE
  alt 利用中カートなし・明細0件（先行の確定済みを含む）
    ORD-->>P: CART_EMPTY（ROLLBACK、カートを作成しない）
  end
  ORD->>DB: 明細の在庫単位・商品を在庫単位ID昇順で SELECT FOR UPDATE
  ORD->>ORD: 非公開→PRODUCT_NOT_AVAILABLE、数量11以上→QUANTITY_LIMIT_EXCEEDED、クーポン期間→COUPON_NOT_STARTED／COUPON_EXPIRED、小計→COUPON_MINIMUM_NOT_MET、在庫→OUT_OF_STOCK（不足の全件）
  alt いずれかに該当
    ORD-->>P: BusinessError（ROLLBACK、在庫・カート不変）
  else 全条件OK
    ORD->>DB: 全明細の stock_quantity を減算（CHECK 0以上）・updated_at=確定時刻
    ORD->>CLK: fail_point(order_place_after_stock)（検証環境のみ障害注入可）
    ORD->>PR: calculate(lines, coupon, 確定時刻)
    ORD->>DB: SELECT nextval('orders_order_number_seq')（固定文・パラメータなし）→ PO-＋8桁
    ORD->>DB: 注文・注文明細（line_no＝追加順）・配送先・状態履歴（NULL→created、actor=購入者）INSERT
    ORD->>DB: カートを ordered・ordered_at=確定時刻 に UPDATE、COMMIT
    ORD-->>P: 注文詳細内容
    P-->>Buyer: API 201／画面は SCR-007 へ302（注文番号・合計）
  end
```

- 事前条件: 購入者としてログイン中。画面では確認メッセージ（操作と対象）に承諾した場合だけPOSTする。
- 代替／異常フロー: 配送先の受取人氏名・住所1・住所2が要件の判定を満たし NUL（U+0000）を含む場合は、トランザクション開始前に入力エラー（EC-035）、郵便番号・都道府県コード・電話番号の NUL は既存の形式判定で入力エラー（EC-034）。同一在庫単位への同時確定は在庫単位の行ロックで直列化し、後着は減算後の在庫数量で判定して不足なら OUT_OF_STOCK（例：在庫5を1個ずつ含む10並列は5件成功・5件在庫不足）。同一カートの二重送信は後着がカート行ロック解除後の再評価で該当なしとなり CART_EMPTY。手順途中の障害（試験フックによる注入を含む）は全変更をロールバックし 500／SCR-901。
- トランザクション／非同期処理上の注意: ロック順序は要求者の利用者行（FOR KEY SHARE）→カート→在庫単位（ID昇順）で固定し、キャンセルの要求者の利用者行→注文→在庫単位（ID昇順）と循環しない。注文番号はロールバック時に欠番となることを許容する。

## SEQ-008 支払（模擬決済）

```mermaid
sequenceDiagram
  actor Buyer as 購入者
  participant P as CMP-001／CMP-002 提示層
  participant PAY as CMP-009 支払サービス
  participant GW as CMP-010 決済サービス（模擬）
  participant DB as CMP-014 PostgreSQL
  participant LOG as CMP-013 ログ
  Buyer->>P: POST /api/orders/{order_id}/payment {mock_instruction}
  P->>PAY: pay(actor, order_id, data)
  PAY->>PAY: mock_instruction 検証（省略は approve）
  PAY->>DB: BEGIN、要求者の利用者行を FOR KEY SHARE（lock_actor。0件なら AuthenticationRequired）、SELECT order WHERE id=? AND buyer=? FOR UPDATE
  alt 該当なし・他人の注文・解釈不能
    PAY-->>P: NotFound（決済要求を送信しない）
  else status≠created
    PAY-->>P: INVALID_ORDER_STATUS（決済要求を送信しない）
  else status=created
    PAY->>LOG: 外部連携ログ（送信：注文番号・金額・JPY）
    PAY->>GW: charge(PaymentRequest)（専用スレッド、最大10秒待機）
    alt 10秒以内に正しい形式の承認
      GW-->>PAY: approved・MOCK-番号・処理日時
      PAY->>DB: 決済記録(approved)INSERT、order paid・paid_at、履歴(created→paid) INSERT、COMMIT
      PAY->>LOG: 外部連携ログ（承認・取引参照番号・所要時間）
      PAY-->>P: 注文詳細内容
      P-->>Buyer: API 200／画面は SCR-010 へ302（支払が完了した旨）
    else 10秒以内に正しい形式の否認
      GW-->>PAY: declined・DECLINED・処理日時
      PAY->>DB: 決済記録(declined)INSERT、COMMIT（注文は created のまま）
      PAY-->>P: PAYMENT_DECLINED
      P-->>Buyer: API 409／画面は SCR-008 に否認の旨
    else タイムアウト・接続不可・応答不正
      PAY->>DB: 決済記録(error、processed_at=判定時刻)INSERT、COMMIT
      PAY->>LOG: 外部連携ログ（連携エラー）・エラーログ（例外の種類）
      PAY-->>P: PAYMENT_SERVICE_ERROR
      P-->>Buyer: API 502／画面は SCR-008 に連携失敗の旨
    end
  end
```

- 事前条件: 購入者としてログイン中で、注文が本人のもの。
- 代替／異常フロー: 承認の反映途中の障害は全てロールバックし 500（承認の決済記録も残さない）。同一注文への同時支払は行ロックで直列化され、先行が承認なら後着は INVALID_ORDER_STATUS（current_status=paid）で決済要求を送らない。先行が否認・連携エラーなら後着は新しい支払として送信する。支払とキャンセルの同時要求も同じ行ロックで先着順に確定する。
- トランザクション／非同期処理上の注意: 注文行ロックを保持したまま最大10秒待つ（同一注文の他操作はその間待機する）。10秒超過後に返った応答は破棄する。自動再送しない。業務エラーの例外は否認・連携エラーの記録をコミットした後に送出する。

## SEQ-009 注文履歴一覧・注文詳細照会（購入者）

```mermaid
sequenceDiagram
  actor Buyer as 購入者
  participant P as CMP-001／CMP-002 提示層
  participant ORD as CMP-008 注文サービス
  participant DB as CMP-014 PostgreSQL
  Buyer->>P: GET /api/orders?page=
  P->>ORD: list_my_orders(actor, query)
  ORD->>DB: BEGIN、SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY（read_snapshot）、要求者の利用者行の存在確認
  ORD->>DB: buyer=本人で ordered_at DESC, order_number DESC、20件、総件数、明細数量合計を集計、COMMIT
  ORD-->>P: Page
  Buyer->>P: GET /api/orders/{order_id}
  P->>ORD: get_my_order(actor, order_id)
  ORD->>DB: BEGIN（read_snapshot）、要求者の利用者行の存在確認、id=? AND buyer=本人 で取得（明細・配送先・履歴を同一スナップショットで一括取得）、COMMIT
  alt 該当なし（他人の注文・解釈不能を含む）
    ORD-->>P: NotFound
    P-->>Buyer: API 404／画面は SCR-901（対象なし）
  else 該当あり
    ORD->>ORD: can_pay＝created、can_cancel＝created または paid
    ORD-->>P: 注文詳細内容（決済記録・実行者IDなし）
  end
```

- 事前条件: 購入者としてログイン中。
- 代替／異常フロー: 管理者は 403（画面は SCR-901 権限なし）。
- トランザクション／非同期処理上の注意: 照会のみ（read_snapshot の読取り専用トランザクション。総件数・ページ・明細・履歴を同一時点で返す。要求者の利用者行が --reset で削除済みなら認証エラー）。存在有無を判別できる差異（ステータス・文言・応答時間の分岐）を設けない。

## SEQ-010 注文キャンセル（購入者・管理者）

```mermaid
sequenceDiagram
  actor Actor as 購入者・管理者
  participant P as CMP-001／CMP-002 提示層
  participant ORD as CMP-008 注文サービス
  participant DB as CMP-014 PostgreSQL
  Actor->>P: POST /api/orders/{id}/cancel または /api/admin/orders/{id}/cancel（画面は確認に承諾後）
  P->>ORD: cancel_my_order(actor, id)／cancel_order_admin(actor, id)
  ORD->>DB: BEGIN、要求者の利用者行を FOR KEY SHARE（lock_actor。0件なら AuthenticationRequired）、SELECT order FOR UPDATE（購入者は buyer=本人 条件付き）
  alt 該当なし
    ORD-->>P: NotFound（ROLLBACK）
  else status が shipped・delivered・cancelled
    ORD-->>P: INVALID_ORDER_STATUS（在庫を戻さない）
  else status が created・paid
    ORD->>DB: 注文明細の在庫単位を ID 昇順に SELECT FOR UPDATE
    ORD->>DB: 在庫数量に明細数量を加算・updated_at 更新
    ORD->>DB: order cancelled・cancelled_at、履歴(元の状態→cancelled、actor・actor_role)INSERT、COMMIT
    ORD-->>P: 注文詳細内容（購入者向け／管理者向け）
  end
```

- 事前条件: 購入者は本人の注文、管理者は全注文。
- 代替／異常フロー: 同一注文への同時キャンセル（購入者・管理者を問わない）は行ロックで直列化し、後着は INVALID_ORDER_STATUS（current_status=cancelled）で在庫は1回だけ戻る。出荷登録が先に確定した場合は INVALID_ORDER_STATUS（shipped）。
- トランザクション／非同期処理上の注意: 決済記録は変更しない。在庫戻しと他の購入者の注文確定は在庫単位の行ロックで直列化され、逐次実行と同じ在庫数量になる。

## SEQ-011 在庫単位一覧照会

```mermaid
sequenceDiagram
  actor Admin as 管理者
  participant P as CMP-001／CMP-002 提示層
  participant CAT as CMP-005 カタログサービス
  participant DB as CMP-014 PostgreSQL
  Admin->>P: GET /api/admin/skus?sku=&product_name=&supplier_id=&low_stock_only=&page=
  P->>CAT: list_skus_admin(actor, query)
  CAT->>CAT: 正規化・全項目検証（不備は全項目を ValidationError）
  CAT->>DB: BEGIN、SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY（read_snapshot）、要求者（管理者）の利用者行の存在確認（ensure_actor）
  alt 要求者の利用者行なし（--reset で削除済み）
    CAT-->>P: AuthenticationRequired（COMMIT、データを返さない）
    P-->>Admin: API 401／画面は SCR-004 へ302
  end
  CAT->>DB: 全在庫単位を条件で絞込み、SKU（C照合）昇順、50件、総件数（同一スナップショット）、COMMIT
  CAT-->>P: Page（is_low_stock＝在庫数量5以下）
  P-->>Admin: 200（画面は SCR-101、仕入先の選択肢は list_suppliers(actor)：同じく read_snapshot 内で要求者の存在確認の後に取得）
```

- 事前条件: 管理者としてログイン中。
- 代替／異常フロー: 購入者は 403、未ログインは 401／SCR-004。SKU・商品名の検索条件が NUL（U+0000）を含み他の項目に不備がない場合は、要求者の確認の後に在庫単位を照会せず0件のページング形式を返す（EC-033）。仕入先・低在庫のみ・ページの NUL は既存の判定で入力エラー（EC-034）。
- トランザクション／非同期処理上の注意: 照会のみ（read_snapshot の読取り専用トランザクション。初期データ一括投入の実行中も投入前または投入後の一方の状態だけを返す）。非公開商品・在庫0の在庫単位も含める。認証の通過後に --reset が確定し、スナップショットが確定後に始まった場合は、最初の問合せで要求者が存在しないため認証エラーとし、投入後のデータを返さない（EC-030）。

## SEQ-012 注文一覧検索・注文詳細（管理者）・出荷登録・配達完了登録

```mermaid
sequenceDiagram
  actor Admin as 管理者
  participant P as CMP-001／CMP-002 提示層
  participant ORD as CMP-008 注文サービス
  participant DB as CMP-014 PostgreSQL
  Admin->>P: GET /api/admin/orders?...（SCR-102）
  P->>ORD: search_orders_admin(actor, query)
  ORD->>DB: BEGIN（read_snapshot：REPEATABLE READ READ ONLY）、要求者（管理者）の利用者行の存在確認（ensure_actor）、条件（注文番号・状態複数・JST日付範囲・email部分一致）で検索、ordered_at DESC, order_number DESC、20件、総件数、COMMIT
  Admin->>P: GET /api/admin/orders/{id}（SCR-103）
  P->>ORD: get_order_admin(actor, id)
  ORD->>DB: BEGIN（read_snapshot）、要求者（管理者）の利用者行の存在確認（ensure_actor）、注文・明細・配送先・購入者・決済記録・履歴を同一スナップショットで取得、COMMIT
  ORD-->>P: 管理者向け注文詳細（購入者情報・決済記録・操作可否）
  Admin->>P: POST /api/admin/orders/{id}/shipment {tracking_number}（確認に承諾後）
  P->>ORD: ship_order(actor, id, data)
  ORD->>ORD: tracking_number 検証
  ORD->>DB: BEGIN、要求者の利用者行を FOR KEY SHARE（lock_actor。0件なら AuthenticationRequired）、order FOR UPDATE
  alt status≠paid
    ORD-->>P: INVALID_ORDER_STATUS（current_status）
  else status=paid
    ORD->>DB: shipped・shipped_at・tracking_number、履歴(paid→shipped、admin)、COMMIT
    ORD-->>P: 管理者向け注文詳細
  end
  Admin->>P: POST /api/admin/orders/{id}/delivery（確認に承諾後）
  P->>ORD: deliver_order(actor, id)
  ORD->>DB: BEGIN、要求者の利用者行を FOR KEY SHARE（lock_actor）、order FOR UPDATE、status=shipped を確認、delivered・delivered_at、履歴(shipped→delivered)、COMMIT
  ORD-->>P: 管理者向け注文詳細
```

- 事前条件: 管理者としてログイン中。
- 代替／異常フロー: 同一注文への同時の出荷登録・配達完了登録は行ロックで直列化され、後着は INVALID_ORDER_STATUS。注文IDが解釈不能・不存在は 404。注文一覧検索の購入者のメールアドレスが NUL（U+0000）を含み他の項目に不備がない場合は、要求者の確認の後に注文を照会せず0件のページング形式を返す（EC-033）。注文番号・注文状態・注文日・ページ・配送伝票番号の NUL は既存の形式判定で入力エラー（EC-034）。
- トランザクション／非同期処理上の注意: 在庫数量と決済記録は変更しない。照会（検索・詳細）は read_snapshot の読取り専用トランザクションで行い、スナップショット内の最初の問合せで要求者（管理者）の利用者行の存在を確認する（認証の通過後に --reset が確定していれば認証エラーとし、新しい利用者のメールアドレス・氏名を含む投入後のデータを返さない。EC-030）。出荷登録・配達完了登録はトランザクションの最初の文で要求者（管理者）の利用者行を FOR KEY SHARE で取得する（--reset の実行中は投入の確定を待ち、削除済みなら注文の404・状態不正の409より先に認証エラー。EC-031）。

## SEQ-013 初期データ一括投入

```mermaid
sequenceDiagram
  actor Operator as 運用者
  participant CMD as CMP-011 load_initial_data
  participant ACC as CMP-003 会員・認証サービス
  participant AUD as CMP-012 監査ログ記録
  participant DB as CMP-014 PostgreSQL
  Operator->>CMD: manage.py load_initial_data seed/initial_data.json [--reset]
  CMD->>CMD: 引数検証→ファイル読込→UTF-8 JSON 解釈
  CMD->>DB: BEGIN、pg_advisory_xact_lock（投入の直列化）
  CMD->>CMD: 正規化・値域検証（全行・全項目、パスワード規則は ACC の検証関数）
  CMD->>DB: 既存データとの業務キー重複・参照先の存在を確認（--reset なしの場合）
  CMD->>CMD: 一意性・参照整合性・階層3以下・循環を全件判定
  alt 違反1件以上または引数・ファイル・解釈の誤り
    CMD->>DB: ROLLBACK
    CMD->>AUD: record(initial_data_load, None, failure, 全データ0件)（独立トランザクション）
    CMD-->>Operator: 標準エラーに違反一覧（データ名・行番号・項目名・理由）、終了コード1（引数誤りは2）
  else 違反0件
    opt --reset
      CMD->>CMD: core.reset のレジストリから削除対象（監査ログ以外の業務テーブル・セッション・APIトークン・送信トークン）を取得し、登録集合が全対象と一致することを確認（不一致はシステム障害として ROLLBACK）
      CMD->>DB: accounts_user を先頭に削除対象を LOCK TABLE … IN EXCLUSIVE MODE（1文。実行中の更新の確定を待ち、以後の更新・ログインを投入の確定まで待たせる。読取りは妨げない）
      CMD->>DB: 子→親の固定順で各モデルを ORM の QuerySet.delete() で DELETE（DES-003 表現上の補足「削除」の順。TRUNCATE は使わない）
    end
    CMD->>ACC: パスワードを PBKDF2 でハッシュ化
    CMD->>DB: 商品分類の id を記載順にシーケンスから払い出し、parent_code を払い出し済み id に解決
    CMD->>DB: 仕入先→商品分類→商品→商品分類所属→在庫単位→クーポン→利用者の順に、各データを定義ファイルの記載順にINSERT（商品分類は親が後に記載されていても記載順。親への外部キーはコミット時に検査）
    CMD->>AUD: record(initial_data_load, None, success, データ別件数)
    CMD->>DB: COMMIT
    CMD-->>Operator: 標準出力に成功とデータ別件数、終了コード0
  end
```

- 事前条件: 運用者がappコンテナへログインできること（本システムの認証対象外）。画面・APIからは起動できない。
- 代替／異常フロー: 名称・説明・規格名の NUL（U+0000）は文字種の違反、コード・メールアドレス・日時等の NUL は既存の形式判定の違反として値域違反に含め、DB へ渡さずに全件を報告する（EC-034、EC-035）。利用者のパスワードの NUL は判定しない（EC-036）。登録中の一意制約違反（同時の会員登録・同時投入）はロールバックして一意性違反として失敗にする。DB障害時は詳細をエラーログに記録し、可能なら失敗の監査ログを記録する。
- トランザクション／非同期処理上の注意: 全件取消しのため1トランザクションで処理する。--reset 時の削除もトランザクション内で行い、違反・障害時は削除も取り消される。削除は MVCC で削除前の行を既存のスナップショットに残す DELETE で行うため、照会（read_snapshot の REPEATABLE READ・READ ONLY）は投入の確定前に開始したものは投入前、確定後に開始したものは投入後の状態だけを読み、削除・登録の途中の状態を返さない（FR-060 6.26.9、EC-024）。更新系の要求は EXCLUSIVE ロックにより投入の確定まで待ち、確定後の状態で判定される（削除前のログイン状態は認証エラー）。ログインを要する更新・ログイン・ログアウトは最初の文で accounts_user の行ロックを取り、投入は accounts_user を先頭にロックするため、ロック取得順の逆転によるデッドロックは起きない（EC-031）。投入の実行中に開始した画面要求の応答時のセッション保存が削除済みのセッションに当たった場合は SEQ-014 のログイン状態の喪失の扱い（EC-029）、認証の通過後に確定を迎えた照会は要求者の存在確認による認証エラー（EC-030）となる。各データの登録順は定義ファイルの記載順で、一覧の同値時の順序（機能要件 7章の登録順の定義）に一致する。

## SEQ-014 画面の認証切れ・権限なし・ログイン状態の喪失と戻り先

```mermaid
sequenceDiagram
  actor User as 利用者
  participant SM as CMP-001 セッション保存ガード（LoginStateSessionMiddleware）
  participant MW as CMP-001 セッション無操作ミドルウェア
  participant V as CMP-001 画面ビュー
  participant ACL as CMP-004 アクセス制御
  participant CLK as CMP-013 時計
  participant DB as CMP-014 PostgreSQL
  User->>SM: ログインが必要な画面の要求（セッションCookie）
  SM->>DB: セッション読込（SELECT。初期データ一括投入の実行中も待たない）
  SM->>MW: 要求を渡す
  MW->>CLK: now()
  alt now − last_activity ≧ 30分
    MW->>MW: セッションflush、切断フラグを設定
  else 30分未満
    MW->>MW: last_activity=now をセッションに設定（DBへの保存は応答時）
  end
  MW->>V: 要求を渡す
  V->>ACL: authorize(画面の操作ID, user)
  alt 未ログイン（切断後を含む）
    V-->>SM: 302 /login/?next=元画面のGETパス（ログインが必要な旨のメッセージ）
  else 区分違い
    V-->>SM: 403 SCR-901（権限なし）
  else 許可
    V->>V: サービス呼出し（AuthenticationRequired はログイン状態の喪失として SCR-004 へ302）
    V-->>SM: 画面表示の応答
  end
  SM->>DB: 応答時のセッション保存（UPDATE django_session。--reset の実行中は投入の確定まで待つ）
  alt 更新0件かつ当該セッション行が存在しない（--reset で削除済み、または同じセッションの別要求でログアウト済み）
    SM->>SM: ビューの応答を破棄し、未ログインの新しいセッションを発行（Django 標準の SessionInterrupted による 400 を返さない）
    SM-->>User: ログインを要する画面・操作は 302 /login/?next=元画面のGETパス（認証エラーの文言）。来訪者も可の画面はビューの応答を維持し Cookie を新しいセッションに替える
  else 保存成功
    SM-->>User: ビューの応答
  end
```

- 事前条件: 画面はセッションCookie（HttpOnly）でログイン状態を識別する。
- 代替／異常フロー: POST操作で認証切れになった場合は更新を実行せず、next にはその操作の元画面（例：SCR-002 の商品詳細のGETパス）を設定する。ログイン後は元画面を表示するだけで更新は再実行しない。next が同一サイトの画面パスでない場合は破棄する。応答時のセッション保存が失敗し、当該セッション行が存在する場合（DB障害）は 500 の SCR-901 とする。ログイン状態の喪失の扱いの正本は DES-005 IF-028 Error Contract、エッジケースは EC-029。
- トランザクション／非同期処理上の注意: 切断の判定は試験用時計で再現できる（29分は継続、31分は切断）。初期データ一括投入の --reset の実行中に開始した要求では、セッション読込とスナップショットの照会は投入前の状態を読み、応答時のセッション保存は django_session の EXCLUSIVE ロックで投入の確定まで待つ。確定後は行が削除済みのため保存が更新0件となり、上記のログイン状態の喪失として SCR-004 へ遷移する（投入の確定後の要求は削除前のログイン状態では認証エラーという FR-060 6.26.9 の結果と一致する）。

## SEQ-015 画面の二重送信防止

```mermaid
sequenceDiagram
  actor Buyer as 購入者
  participant V as CMP-001 画面ビュー
  participant G as CMP-015 二重送信ガード
  participant S as サービス（CMP-008 等）
  participant DB as CMP-014 PostgreSQL
  Buyer->>V: POST（submission_token=T）1回目
  V->>G: begin(T)
  G->>DB: INSERT formsubmission(T, PROCESSING)（自動コミット）
  G-->>V: 処理許可
  Buyer->>V: POST（同じT）処理中の2回目
  V->>G: begin(T)
  G->>DB: INSERT → 一意制約違反
  G->>DB: T の状態を0.2秒間隔で最大15秒確認
  V->>S: 1回目の業務処理
  S-->>V: 結果
  V->>G: complete(T, 遷移先, メッセージ)
  G->>DB: UPDATE status=DONE, result_url, message
  V-->>Buyer: 1回目 302 結果画面
  G-->>V: 2回目：DONE を検出
  V-->>Buyer: 2回目 302 同じ結果画面（同じメッセージ、業務処理は実行しない）
```

- 事前条件: 更新フォームの描画時に新しい送信トークンを埋め込む。トークンはセッションキーのダイジェストに紐づけ、他のセッションのトークンは無効とする。来訪者（会員登録・ログインのフォーム）でセッションが未作成の場合は、トークン発行時にセッションを作成して紐づける（ログイン時のセッションキー再生成より前に判定するため、ログインPOSTも検証できる）。
- 代替／異常フロー: 1回目が入力エラー・業務エラーで終わった場合も DONE とし、元画面への遷移先とエラーメッセージを記録する（2回目は同じ画面へ誘導し、業務処理を実行しない）。15秒以内に DONE にならない場合は SCR-901（システムエラー）。処理完了後に新しいトークンで行った操作は新たな操作として扱う（支払の否認・連携エラー後の再操作を含む）。初期データ一括投入の --reset で送信トークンの行が削除された場合、complete の更新0件は無視し（1回目の応答は SEQ-014 のログイン状態の喪失の扱いになる）、待機中の重複要求は行の消失を検出した時点で待機を終え（15秒待たない）、DES-005 IF-028 Error Contract のログイン状態の喪失の (1) と同じ遷移（ログインを要する操作は SCR-004、来訪者も可の操作は元画面のGETパス）とする。
- トランザクション／非同期処理上の注意: 送信トークンの登録は業務トランザクションと独立にコミットし、業務処理の失敗でロールバックされないようにする。クライアント側でも送信時にボタンを無効化する。
