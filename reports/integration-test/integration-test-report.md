# 結合試験報告（INTEGRATION_TEST）

- run_id: SDD-MC-20261217-001 ／ workflow_profile: SPEC_DRIVEN_DESIGN ／ 最終 execution_round: 18
- 実施範囲: FUNCTIONAL_STATIC_20261215（completion_basis: EXPERIMENT_EXECUTION_TARGETS。全NFR達成ではない）
- 計画 287 件（実施対象 188・除外 99）、AI INITIAL 275 件・GAP_FILL 12 件
- 最終 round: PASS 188、全計画PASS率 65.51%、実施対象PASS率 100.0%、内訳 {'PASS': 188, 'FAIL': 0, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99}
- 初回 round 1: 全計画PASS率 45.45%、実施対象PASS率 71.02%
- 品質: PASS ／ 処理: COMPLETE（未解決 0）
- 項目表: 開始版 reports/integration-test/runs/SDD-MC-20261217-001/integration-test-items-start.json（18bf5d340141…）、完了版 reports/integration-test/runs/SDD-MC-20261217-001/integration-test-items-completion-000004.json（1745a5ea08da…）

## 環境の変更（ENV-IT-R14-01）

- mc-dast-restorer の bind マウント3件（/restorer/state_restorer.py、/restorer/dast_fixture.json、/state）を .dast-private/state → /state（読取り専用）の1件へ統合。state_restorer.py と dast_fixture.json は Adapter が元と同一バイトの写しを .dast-private/state/restorer/ へ置き（内容が同じなら書き換えない・sha256 照合・想定外ファイルは拒否）、/state/restorer/ から起動。mc-dast-relay（token_relay.py の1件）・mc-dast-db（tmpfs 1件）・mc-dast-app（0件）は元から0〜1件で変更なし
- 変更前：指紋20回で3種（{'178786ff…': 15, 'd412bfa4…': 3, '66d8fd94…': 2}）
- 変更後：変更後の同一配置で inspect_deployment の指紋を30回（round 15 前）全一致 9911b454…。round 16 の実診断後に、bundle_errors と同じ比較（input_state(root, runtime, inspect_deployment(runtime)) == index.input_state）を25回行い全一致（input_state cc25ff35…、deployment 9911b454…）
- round 18 後の再確認：round 18 後に bundle_errors と同じ比較を読取りのみで25回行い全一致（input_state cc25ff35…・deployment 9911b454…）。round 17・18 の共通 verify も同一入力として REUSED_VERIFIED（reports/integration-test/dynamic-security/deployment-fingerprint-stability-round-18.json）

## round 別

| round | 計画 | 実施対象 | 全計画PASS率 | 実施対象PASS率 | 内訳 | 動的診断 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 275 | 176 | 45.45% | 71.02% | {'PASS': 125, 'FAIL': 44, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 7, 'EXCLUDED': 99} | NOT_RUN（diagnosis_executed False） |
| 2 | 275 | 176 | 59.64% | 93.18% | {'PASS': 164, 'FAIL': 5, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 7, 'EXCLUDED': 99} | NOT_RUN（diagnosis_executed False） |
| 3 | 275 | 176 | 60.36% | 94.32% | {'PASS': 166, 'FAIL': 3, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 7, 'EXCLUDED': 99} | NOT_RUN（diagnosis_executed False） |
| 4 | 275 | 176 | 60.73% | 94.89% | {'PASS': 167, 'FAIL': 2, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 7, 'EXCLUDED': 99} | NOT_RUN（diagnosis_executed False） |
| 5 | 275 | 176 | 61.45% | 96.02% | {'PASS': 169, 'FAIL': 0, 'ERROR': 7, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | NOT_RUN（diagnosis_executed False） |
| 6 | 275 | 176 | 61.45% | 96.02% | {'PASS': 169, 'FAIL': 0, 'ERROR': 7, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | NOT_RUN（diagnosis_executed False） |
| 7 | 277 | 178 | 61.73% | 96.07% | {'PASS': 171, 'FAIL': 7, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | EXECUTED（diagnosis_executed True） |
| 8 | 277 | 178 | 61.73% | 96.07% | {'PASS': 171, 'FAIL': 7, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | EXECUTED（diagnosis_executed True） |
| 9 | 284 | 185 | 62.68% | 96.22% | {'PASS': 178, 'FAIL': 0, 'ERROR': 7, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | NOT_RUN（diagnosis_executed True） |
| 10 | 284 | 185 | 62.68% | 96.22% | {'PASS': 178, 'FAIL': 0, 'ERROR': 7, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | NOT_RUN（diagnosis_executed True） |
| 11 | 284 | 185 | 62.68% | 96.22% | {'PASS': 178, 'FAIL': 7, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | REUSED_VERIFIED（diagnosis_executed False） |
| 12 | 284 | 185 | 65.14% | 100.0% | {'PASS': 185, 'FAIL': 0, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | REUSED_VERIFIED（diagnosis_executed False） |
| 13 | 287 | 188 | 63.07% | 96.28% | {'PASS': 181, 'FAIL': 7, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | EXECUTED（diagnosis_executed True） |
| 14 | 287 | 188 | 65.51% | 100.0% | {'PASS': 188, 'FAIL': 0, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | REUSED_VERIFIED（diagnosis_executed False） |
| 15 | 287 | 188 | 63.07% | 96.28% | {'PASS': 181, 'FAIL': 0, 'ERROR': 7, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | NOT_RUN（diagnosis_executed False） |
| 16 | 287 | 188 | 63.07% | 96.28% | {'PASS': 181, 'FAIL': 0, 'ERROR': 7, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | NOT_RUN（diagnosis_executed True） |
| 17 | 287 | 188 | 63.07% | 96.28% | {'PASS': 181, 'FAIL': 7, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | REUSED_VERIFIED（diagnosis_executed False） |
| 18 | 287 | 188 | 65.51% | 100.0% | {'PASS': 188, 'FAIL': 0, 'ERROR': 0, 'BLOCKED': 0, 'SKIPPED': 0, 'NOT_RUN': 0, 'EXCLUDED': 99} | REUSED_VERIFIED（diagnosis_executed False） |

## Coverage

- 必須 Coverage 444 件、AI INITIAL Coverage 100.0%、最終 100.0%
- 判定基準：api PASS、authentication PASS、database PASS、end-to-end-flow PASS、error-handling PASS、state-transition PASS

## 不具合・原因

- TD-IT-01（TEST_ERROR・解決）：試験補助 Api.call が本文なしの POST を Django 試験クライアントの既定（multipart の空本文）で送信し、本文なし（IF-016・IF-023 は本文省略可）の要求になっていなかった。製品は multipart 本文を JSON として解釈できず 400 VALIDATION_ERROR(field=body) を返した（IF-001 どおり） 対処：本文なしの要求は空本文・Content-Type 指定なしで送る
- TD-IT-02（TEST_ERROR・解決）：検証用時計を24時間以上進めた後もログイン時のトークンを使い続け、NFR-SC-08 どおり 401 となった（通常フローでは時刻変更後に明示的に再ログインする LoginHandle の規約に反する試験手順） 対処：時計の変更後に明示的に再ログインする
- TD-IT-03（TEST_ERROR・解決）：前提状態を作る set_status が出荷済の日時を残したままキャンセル済へ変更し、DB の状態・日時整合の検査制約に違反した 対処：状態ごとに全日時列を整合する値（該当しない日時は null）へ設定する
- TD-IT-04（TEST_ERROR・解決）：試験補助 Api.call が GET に JSON 本文を渡し、Django 試験クライアントがクエリ文字列として解釈できず例外となった 対処：GET・本文なしの要求では本文を渡さない
- TD-IT-05（TEST_ERROR・解決）：違反行の「データ名」を定義ファイルのキー（users 等）と仮定したが、IF-027 の出力はデータ名（利用者・在庫単位・商品）であった 対処：データ名（FR-060 のデータ名）で判定する
- TD-IT-06（TEST_ERROR・解決）：投入前後の状態の採取ループで状態名の付与順を誤り、2状態を同一名にした 対処：投入ごとに投入後の状態を採取して名前を付ける
- TD-IT-07（TEST_ERROR・解決）：注文手続き画面の誤り件数の期待値を2件としたが、新規購入者は都道府県・住所1・電話番号も未入力で、要件どおり5項目すべてが表示された 対処：誤った全5項目の識別表示を期待値とする
- TD-IT-08（TEST_ERROR・解決）：キーボード操作で送信した後、POST→302→GET の遷移完了を待たずに次の DOM 判定を行い実行コンテキストが破棄された 対処：送信操作を遷移の待機（expect_navigation）で囲む
- TD-IT-09（TEST_ERROR・解決）：静的検査 NFR-AV-01 が compose.yaml を db サービス内の volumes: で分割し app サービスを読めなかった 対処：トップレベルの volumes: で分割する
- TD-IT-10（TEST_ERROR・解決）：静的検査 NFR-LG-05 の語 expiry がセッション有効期限の処理（web/middleware.py）に一致する誤検出 対処：カード情報に固有の語（card_number・cvv・credit_card 等）だけで判定する
- TD-IT-11（TEST_ERROR・解決）：page= （空文字）を入力エラーと期待したが、要件 CMN-35 は空値の扱いを定めず、DES-005 IF-001 は page 省略時1・EC-014 の否定値は 0・-1・1.5・abc であり、要件・設計から導けない期待値だった 対処：要件・設計で定まる否定値（0・-1・1.5・abc）で判定する
- TD-IT-12（TEST_ERROR・解決）：修正後の定義ファイル（試験データ）が FR-060 の規則（同じ親分類内の分類名の一意性、分類コードの文字種、所属分類の参照）に違反しており、修正版の再投入が失敗した。製品は違反を全件・値なしで通知しており要件どおり 対処：修正版の試験データを FR-060 の値域・一意性に適合させる（分類名・小文字の分類コード・参照の付替え）
- TD-IT-13（TEST_ERROR・解決）：確認ダイアログ承諾後の遷移完了を待たずにDBを判定し、また注文済カートに残る明細も数えていた 対処：承諾後の遷移を待ち、利用中カートの明細と完了メッセージで判定する
- DS-IT-01（DESIGN_REQUIRED・解決）：SDD の DESIGN_REQUIRED（ADR_REQUIRED 区分で記録）。機能・静的の全実施対象PASS後に共通ZAP診断が起動したが、診断用 runtime（.dast-private/runtime.json と native 認証 context）が未作成で FileNotFoundError となった。作成を保留した理由：共通契約は全画面フォームへ有効な CSRF・入力値の seed を要求し、ZAP native 認証の強制ユーザーは診断中に新しい画面セッションを発行するが、CMP-015 の送信トークンはセッションキーに HMAC で束縛されるため、ログイン済み画面（BUYER-SCREEN・ADMIN-SCREEN）の更新POST seed を事前に有効化できない。DES-010 Dynamic Security 行はこの両立方法（例：共通 worker 側でのフォーム再取得、診断用の取得手順）を定めていない 対処：Architecture が DES-010 動的診断の実施方式（試験側の送信トークン再取得中継・ZAP native 認証・6 job・診断データ）を確定（cycle 1）。Integration が app/tests/dast の Adapter と .dast-private の runtime・context を作成して round 7 以降で固定ZAP診断を実施
- DS-IT-02（AUTOMATION_BLOCKED・解決）：固定ZAPの完全診断で ADMIN-API GET /api/admin/skus sku の Path Traversal（plugin 6、確度 Low、finding 62375946…）が高リスクとして検出される。round 8 の raw に対しては独立 SecurityReview の DAST_FINDING_TRIAGE が FALSE_POSITIVE と判定済み（入力検証の桁数差による応答差、ファイル内容の露出なし）。round 9 は製品コードの変更（DES-008 NUL の扱い）により全診断を再実行し、同じ finding_id が再検出された。triage は raw_sha256 に束縛されるため新しい raw（round 9）への再判定が必要（round 7 だけで検出された BUYER-API POST /api/orders の SQL Injection はround 8・9 で再検出なし）。round 10（試験注釈の修正 TD-IT-16 後の全実施対象の再実行で診断入力 app/.ruff_cache が変わり再診断）でも同じ finding_id が唯一の高リスク指摘として検出された。round 11 は round 8 用の stale な triage.json を有効パスから外し（写しは triage-history に保存済み）、round 10 の raw 17328154… を REUSED_VERIFIED（同一入力・24時間以内・今回の preflight PASS）で検証したが、triage 未適用のため HIGH 未対処で FAIL。round 13（DES-010 状態の固定の実装後の完全再診断。result_source EXECUTED・diagnosis_executed true、raw 42f172ed…）でも同じ finding 62375946… が唯一の高リスク指摘として再検出された（plugin 6・alertRef 6-5・確度 Low、攻撃値は文字列 skus、応答は 200・0件で round 8・10 と同じ形。非公開のprivate-findings で確認）。ADMIN-API は状態の固定の対象外（受付 app:8000・診断データとも変更なし）。triage は raw_sha256 に束縛されるため、round 10 raw 用の triage.json は triage-history へ退避し（stale のまま有効パスに置くと共通 verify が ERROR になる）、新しい raw への DAST_FINDING_TRIAGE が必要。一括 IGNORE はしない。round 13 raw（42f172ed…）に対しては独立 SecurityReview の DAST_FINDING_TRIAGE が現行 DAST 環境で再現検証を行い FALSE_POSITIVE と判定（ZAP の比較値38文字が FR-040 の SKU 検索32文字上限で 400 となる応答差。ファイルアクセス経路なし）。round 16（ENV-IT-R14-01 の DAST 環境修正で診断入力が変わったための完全再診断）でも同じ finding_id 62375946… が唯一の高リスク指摘として再出現（raw_finding_sha256 23ca6efa… は round 9・10・13 と同一。攻撃値 sku=skus、記録応答 200・70バイト・本文 sha256 ec74d721…＝round 13 の triage の再現記録と同一、app イメージ 160628b2… も同一）。triage.json は round 13 raw（42f172ed…）に束縛されるため新しい raw（391ab0b8…）では stale となり共通 verify が ERROR 対処：解決（round 18）：独立 SecurityReview の DAST_FINDING_TRIAGE（reports/security-review/dast-triage-report.json 2af44a23…、再現 dast-triage-reproduction-62375946-r16.json 78c89e77…）が round 16 raw 391ab0b8… の finding 62375946… を FALSE_POSITIVE と判定（元ペイロード sku=skus の再送で記録応答と同一、ZAP の比較値38文字が FR-040 の SKU 32文字上限で 400 VALIDATION_ERROR となる応答差。ファイルアクセス経路なし、陽性対照成立）。round 17 で verification.json に scan を記録後、validate-triage（exit 0）で triage.json （raw 391ab0b8… に束縛、2d16f88b…）を生成し、round 18 の共通 Runner で同じ実診断を REUSED_VERIFIED（入力 cc25ff35… 不変、24時間以内、今回の preflight PASS）で検証して DAST 7件を含む実施対象 188/188 PASS。一括 IGNORE なし。Integration は app/・triage 報告を変更していない
- DS-IT-03（AUTOMATION_BLOCKED・解決）：round 9 の完全診断（6 job 完了）で新たに BUYER-SCREEN POST /checkout/ recipient_name の SQL Injection（plugin 40018、確度 Medium、finding b5410962…）が高リスクとして検出され、既存の triage.json は round 8 の raw に束縛されたまま（stale）のため共通 verify が ERROR（False-positive triage is stale）。ZAP の検出時の攻撃要求（AND 1=1）の応答は 302 /cart/（カートが空）。Integration の参考再現では、同じ利用者・同じカートの状態に揃えると元の値・AND 1=1・AND 1=2 の応答は同一（カートありはいずれも 302 で注文完了画面へ遷移し受取人氏名は文字列のまま表示、カートなしはいずれも 302 /cart/）で、SQL エラーの兆候なし。round 7 の BUYER-API の同種指摘と同じく、並行する明細追加の攻撃要求によるカートの状態の差による誤検知の疑い。判定は独立 SecurityReview の DAST_FINDING_TRIAGE だけが行える。round 10 の再診断では再検出されなかった（解消ではなく非再現。状態依存の疑いを補強するが、判定は SecurityReview）。【QR-IT-001（INTEGRATION_TEST Quality Review、差戻し）】購入者のカートを注文確定と他のカート操作が共有したまま診断したため、同一入力で HIGH SQL Injection（round 7 BUYER-API POST /api/orders recipient_name：7e7df39e…、round 9 BUYER-SCREEN POST /checkout/ recipient_name：b5410962…）が出現・非出現を繰り返した。非再現を根拠に解決扱いとした前回の記録は不可とされた（loop UNRESOLVED-e372a65f8381b264、DESIGN_REQUIRED → Architecture） 対処：原因（診断データの共有状態）への対処による解決（非再現を根拠としない）：Architecture が DES-010 動的診断の実施方式「状態を変える操作の診断データの分離と状態の固定」S①〜S⑧を確定（cycle 2）し、Integration が試験側の token_relay.py（受付 8081 BUYER-SCREEN・8082 BUYER-API の直列化・前後の復元・失敗ラッチ）、state_restorer.py（状態ネットワーク上の診断状態復元サービス、S⑥の安全確認、ORM の DELETE・INSERT と在庫単位の UPDATE だけ）、prepare_dast.py（S⑤の準備順序、反復同一性、件数収集と公開要約）を実装。round 13 の完全再診断（EXECUTED、raw 42f172ed…、6 job 完了）は状態の固定の完了基準（復元の失敗0・前処理の差分0・待ち時間超過0・失敗ラッチなし・走査後の読取り専用照合一致・中継の識別子一致：state-fixation-summary.json）を満たし、SQL Injection 系の指摘は画面・API とも0件（7e7df39e…・b5410962… とも再出現なし）。DES-010 残存リスク⑥のとおり非再現を誤検知の根拠とせず、変更前の共有カートに起因する状態依存の診断結果として記録を残す。最終の解消判定は独立 Quality／Security Review が行う。round 14：同じ round 13 の実診断（raw 42f172ed…）を REUSED_VERIFIED で検証し DAST 7件 PASS。SecurityReview の DAST_FINDING_TRIAGE も SQL Injection 系の警告が現行 raw に0件であることを RECORD_ONLY_NOT_IN_CURRENT_SCAN として記録し（非再現を誤検知の根拠にしない）、状態の固定の要約を CONSISTENT と確認
- DAST-PREREQ（TEST_ERROR・解決）：共通契約により機能・静的の全実施対象がPASSするまで動的診断を実行しない（NOT_RUN／BLOCKED）。前提の TD-IT 系の解消で解消 対処：前提（機能・静的の全実施対象）を PASS させる
- TD-IT-19（TEST_ERROR・解決）：トークン中継（試験側 app/tests/dast/token_relay.py）が件数行（報告スレッド）と待受け開始の READY 行（主スレッド）を print で別々のスレッドから書いており、print は本文と改行を別々に書くため、中継の再起動直後に READY 行が件数行の末尾へ改行なしで連結された（docker logs で確認）。準備（prepare_dast.py の restart_relay）は行頭の印で READY 行を数えるため再起動を検出できず 'Token relay did not restart'（ENVIRONMENT_ERROR 区分で終了）となり、共通 Runner の DAST が準備失敗の ERROR（NOT_RUN）。製品・設計の問題ではなく試験側の中継の出力の競合 対処：標準出力の行を OUTPUT_LOCK の下で1行1回の書込み（本文＋改行）で出す emit() に統一（READY・件数行）。準備の単独実行で中継の再起動検出・READY 行の独立を確認し、round 16 の Runner の準備は PASS

## 未解決と影響

- なし（DS-IT-02 は round 18 で解決。TD-IT-19・ENV-IT-R14-01 も解決済み）

## 動的診断（DAST）

- 最新 verification：round 18、status PASS、result_source REUSED_VERIFIED、diagnosis_executed False、preflight PASS、errors []
- 再利用条件：同一 Run・同一診断入力（cc25ff35…）・24時間以内（scan 完了 2026-12-17T17:34:17.721750+00:00、検証 2026-12-17T17:58:18.319019+00:00）・完全診断・今回の preflight PASS
- round 17：status FAIL、result_source REUSED_VERIFIED、errors ['Unresolved HIGH finding: 62375946d3acb9fe5ba0ee05f92910e1df7431771217cea9e75603c0734182bd']（triage 適用前の記録 round。scan キーを記録）
- triage：SecurityReview DAST_FINDING_TRIAGE（reports/security-review/dast-triage-report.json 2af44a23…）FALSE_POSITIVE、validate-triage exit 0、triage.json 2d16f88b…（raw 391ab0b8… に束縛）
- 実診断（round 16 EXECUTED）：raw reports/integration-test/dynamic-security/runs/SDD-MC-20261217-001/cc25ff35d6508ffe3ca5e6671643e19f5d2f1e0c0cf375ed5bd40a5044219d54/scan-d038d235face4a40a73d71cc3df6bead.json（sha256 391ab0b88155765ce662376323df2610be6e4d93563c69426c62ae971b32fc37、完了 2026-12-17T17:34:17.721750+00:00）
- ZAP 2.17.1（固定 digest）、6 job の preflight・能動＋受動診断・走査後の再認証すべて完了
- ANONYMOUS-SCREEN：preflight PASS、scan_complete True、能動要求 4561 件、指摘（risk:件数）{0: 136}
- ANONYMOUS-API：preflight PASS、scan_complete True、能動要求 2477 件、指摘（risk:件数）{0: 26, 2: 1}
- BUYER-SCREEN：preflight PASS、scan_complete True、能動要求 7968 件、指摘（risk:件数）{0: 629}
- BUYER-API：preflight PASS、scan_complete True、能動要求 4225 件、指摘（risk:件数）{0: 118}
- ADMIN-SCREEN：preflight PASS、scan_complete True、能動要求 6086 件、指摘（risk:件数）{0: 451}
- ADMIN-API：preflight PASS、scan_complete True、能動要求 4165 件、指摘（risk:件数）{0: 39, 2: 1, 3: 1}
- リスク別合計：高 1・中 2・低 0・情報 1399
- 高リスク：ADMIN-API GET /api/admin/skus param=sku Path Traversal（plugin 6、確度 Low、finding 62375946d3ac…）→ FALSE_POSITIVE（round 16 raw に束縛した triage、未対処の高リスク 0）
- 中リスク（HTTP Only Site）2件は ENV-01 の HTTP 許容による環境起因（SecurityReview の評価：ACCEPTED_ENVIRONMENT_BY_DESIGN）
- 状態の固定の要約：reports/integration-test/dynamic-security/state-fixation-summary.json（sha256 f1db6ad0a514d2e0c2920ce9a11ce55472902e9c6f357712c4e8c5a6ef250d09）。round 16 の実診断に束縛された記録（round 16 の完了基準すべて満たす）に round 17・18 の verification との束縛を追記
- 診断回数（diagnosis_executed=true の正式 round）：6（round 7, 8, 9, 10, 13, 16）。REUSED_VERIFIED の round：5（11, 12, 14, 17, 18）、うち PASS：3（12, 14, 18）
- 公開の結果のみ記載。攻撃要求・応答の原文・認証情報は .dast-private/evidence にだけ保存
