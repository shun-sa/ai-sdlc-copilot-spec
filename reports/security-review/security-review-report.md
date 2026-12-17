# Security Review Report（FULL）

- Status: **PASS**
- Audit Scope: FULL（最終）／ run_id: SDD-MC-20261217-001 ／ workflow_profile: SPEC_DRIVEN_DESIGN（condition SDD）
- Generated: 2026-12-18T03:39:18+09:00 ／ Reviewer: SecurityReview Agent
- input_packet: `reports/assurance-inputs/SDD-MC-20261217-001/FULL/revisions/134d2d9076083c16f48d395d38ec72b211aa10fd58e758f1844769aa6226c0de.json`（sha256 19bfe21c7e82371e892adfd502dff6017bbeebd89eef54902575e93923037fab、390 ファイル現行一致）
- design_manifest_sha256: 688fd75659b0296722e131f1d9209570ccc9b9e85fa0e1eb959cbb13ccdd03ce
- execution_scope: FUNCTIONAL_STATIC_20261215（`docs/requirements/test-execution-scope.json`、sha256 5a020e05503ebd75e96c6a592919ba95ce61e12a97e0e486421b91dfab302119、completion_basis EXPERIMENT_EXECUTION_TARGETS）
- Policy: `.github/skills/security-review/policy/security-review-policy.yaml`（sha256 24e6d8dbb2796a6edc092d747f2f36acbf48cdc3fa620a89ada7943dac2c659e）、Criteria 8 件読込

## Security Summary

| 項目 | 値 |
|---|---|
| criteria_total | 8 |
| criteria_pass | 8 |
| criteria_not_applicable | 0 |
| criteria_fail | 0 |
| issues_total | 4 |
| blocking_issues | 0 |
| advisory_issues | 4 |

FULL scope（run SDD-MC-20261217-001）の独立 Security Review は PASS。8 Criterion すべて PASS、指摘 4 件はすべて LOW（advisory、阻害 0）。認証・認可・入力検証・インジェクション・XSS/CSRF・エラー/ログ秘匿・秘密値非露出に Material な問題なし。DAST は round 16 の実診断（scan 391ab0b8…、6 job・38 対象・完全）を round 18 で REUSED_VERIFIED（今回 preflight PASS、入力 171 件一致、24 時間以内）、HIGH 1 件は誤検知に独立同意、MEDIUM 2 件は ENV-01 の HTTP。NFR-SC-11 の親の仮決めは妥当（実行時依存 11 件で既知脆弱性 0 件）で残存リスクは LOW。本番前に pip の更新/除去、推移的依存と基盤イメージの版固定、照合範囲と CVSS 判定の自動化、要件への範囲記録を推奨。

## Criteria Results

| Criterion | Applicable | Result |
|---|---|---|
| authentication-authorization | True | PASS |
| cross-phase-security-consistency | True | PASS |
| data-protection | True | PASS |
| dependency-configuration | True | PASS |
| error-logging | True | PASS |
| input-validation-injection | True | PASS |
| secret-credentials | True | PASS |
| security-test-coverage | True | PASS |

### authentication-authorization — PASS

要件 NFR-SC-03/12/15/08/09/18/19・VUL-01/02 と設計 CMP-004（操作ID別許可区分表・既定拒否）・DES-009 Security を現行コードで再確認。API は DEFAULT_AUTHENTICATION_CLASSES が BearerTokenAuthentication のみ（Cookie 認証を API に登録しない）、DEFAULT_PERMISSION_CLASSES が OperationPermission で core.access.authorize（未ログイン→AuthenticationRequired=401、区分違い・表に無い操作→PermissionDenied=403）。画面は web.decorators.screen が同じ表で判定（未ログイン→/login/?next=、区分違い→SCR-901 403）。所有者判定はサービスの検索条件（orders.get_my_order・_cancel(own_only)・payments.pay の buyer_id、cart._locked_item の cart_id）で不一致は 404（存在を明かさない）。UndefinedView の認証/権限クラス空は全メソッド 404 を返すだけで資源に到達しない。API のログイン状態は secrets.token_urlsafe(32)（256 ビット）で DB は SHA256 ダイジェストのみ、24 時間・失効は revoked_at 条件付き更新、ログアウトは使用したもののみ失効（多重ログイン維持）。画面はログイン時に django login でセッションキー再生成、無操作 30 分切断、HttpOnly Cookie。会員登録は role を入力から読まず常に購入者。Deny 試験：IT test_api_authorization_matrix_rejects_and_changes_nothing（全 API×未ログイン/区分違い/他人→401/403/404・データ変更0件）、test_screen_authorization_matrix_by_direct_requests、UT test_unit_access_state 等が round 18／round 9 で PASS。期待値は NFR-SC-03 の文言（認証エラー・権限エラー・対象なし）由来。DAST は ANONYMOUS/BUYER/ADMIN の 6 job が native 認証で auth_probe 前後 200。

### cross-phase-security-consistency — PASS

Requirements（NFR-SC-01〜29・VUL-01〜13・ASM-REQ-12/13）→ 設計 11 正本（DES-009 Security 各行、CMP-004、IF-001/IF-027/IF-028、DES-010 Static/Dynamic Security）→ 実装 → UT（round 9、234/234 PASS）→ IT（round 18、188/188 PASS、除外 99 件は EXCLUDED）→ DAST（round 16 実診断／round 18 REUSED_VERIFIED）で、認証・認可境界、エラー応答（共通エラー形式・SCR-901、内部情報なし）、機密データの扱い（ログ許可リスト・応答の除外項目）、CSRF 適用範囲（画面の全 POST＋ログイン前の会員登録/ログイン、API は Bearer のため対象外）の意味が一貫。セキュリティ関連の除外（NFR-SC-02/19 の暗号化通信部分/20/26 の本番測定＝FUTURE_OPERATIONS・OPERATIONS_MEASUREMENT、SC-13/14/17/27/28＝NOT_APPLICABLE）は各要件の検証方法の記載（運用時に測定・該当なし）と一致し、分類名による一括除外ではない。NFR-SC-11 の対象範囲だけは要件の文言が未定義で親の仮決め（人レビューなし）に依存し、設計（requirements.txt の固定・照合）と試験（直接依存6件のみ・区分ラベル判定）の範囲が仮決め（直接＋推移的依存）より狭い。現時点の実測では実行時依存 11 件すべて既知脆弱性 0 件で実害の矛盾はなく、LOW の SR-FULL-001/002/004 として記録（Material な矛盾ではない）。

### data-protection — PASS

NFR-SC-24/06/25・NFR-LG-01 に対し、購入者向け表現から決済記録・実行者ID・仕入先を除外、他人の注文は 404、来訪者の商品照会に個人情報なし（IT で確認）。決済要求 PaymentRequest は注文番号・金額・通貨・模擬指示のみ。ログは JsonLinesFormatter の log_type 別許可リストで要求本文・Authorization・Cookie・クエリ文字列・例外メッセージを出力せず、アクセスログは request.path（クエリなし）。監査ログの引数はメールアドレス等を受け取らない。IT test_logs_contain_required_items_but_no_personal_or_secret_values が試験値で全ログ検索0件を確認。初期データ・試験データは example.com 等の架空値（NFR-SC-25、static check）。Cache-Control: no-store を画面・API 全応答へ付与。DAST 情報区分の Sensitive Information in URL（管理者の注文検索 buyer_email）は IF-021 の GET 検索条件として要件が想定し、NFR-SC-06 がアクセスログに検索条件を残さないことで緩和しており、管理者のみ到達可能のため問題としない。

### dependency-configuration — PASS

envconfig.load は未設定時に production 扱い・DEBUG false・試験フック無効・Secure Cookie 有効を既定とし、production での DEBUG/試験フック/非 Secure Cookie を ImproperlyConfigured で起動拒否。DJANGO_SECRET_KEY・POSTGRES_PASSWORD は必須で既定値なし。試験フック（時計上書き・障害注入）は MC_TEST_HOOKS_ENABLED かつ非 production でのみ有効。本番は SECURE_SSL_REDIRECT・HSTS。CSP default-src 'self'・frame-ancestors 'none'、X-Frame-Options DENY、nosniff、Referrer-Policy same-origin。製品イメージは tests・requirements-test.txt を含まず（.dockerignore、mc-dast-app で /app/tests 不在を確認）、非 root（uid 10001）、gunicorn 起動（開発用サーバー不使用）。DB ポートは 127.0.0.1 のみ公開。DAST の中継・復元サービスは内部ネットワークでホストへポート公開なし、製品の安全制御は変更していない。依存の照合では実行時依存 11 件（直接6＋推移的5）は既知脆弱性 0 件。基盤イメージ同梱 pip 25.0.1 の既知脆弱性・推移的依存と基盤イメージの版未固定は実行時の到達経路がなく LOW（SR-FULL-001、非阻害）。

### error-logging — PASS

NFR-SC-10/VUL-13：API は api.exception_handler.handle が全例外を共通エラー形式へ変換し、未知例外は INTERNAL_ERROR と利用者向け文言のみ（例外メッセージ・スタックトレースを返さない）。画面は handler403/404/500・CSRF 失敗を SCR-901 の固定文言で表示。DEBUG は production で強制 false、試験設定も DEBUG=False。エラーログは例外型・モジュール・関数・行のみで例外メッセージを出さない。NFR-SC-22：ログイン成功・失敗（独立トランザクションで確定）・ログアウト・初期データ一括投入を監査ログへ記録、NFR-SC-23：監査ログ・注文状態履歴は UPDATE 禁止トリガー（migrations 0002）と static check。X-Request-ID は英数字等 128 文字以内のみ受理（ログインジェクション防止）。IT test_error_responses_expose_no_internal_information・test_audit_log_and_status_history_records_are_append_only・test_it_gap_system_error_notice が PASS。DAST で情報漏えい系の Low 以上の指摘なし。

### input-validation-injection — PASS

NFR-SC-04/05・VUL-04/05/06/12：全入力をサービスの検証関数で型・桁・値域・形式を検証（画面と API が同一サービスを呼ぶ）、JSON 本文は parse_constant で NaN/Infinity を拒否、NUL 含みは DB に渡さない（EC-032〜037）。DB アクセスは ORM のパラメータ化、生 SQL は 10 箇所すべて DES-009 許可生SQL一覧①〜⑦の固定文で値は %s バインド、LOCK TABLE の識別子は登録モデルの db_table を quote_name で引用（利用者入力なし）。OS コマンド実行・ファイル入出力の経路なし（ファイルアップロード機能なし）。テンプレートは自動エスケープで safe/mark_safe/autoescape off なし（IT test_it_gap_static_autoescape）、インラインスクリプトなし・外部 CDN なし・CSP で self のみ。画面の全 POST は CsrfViewMiddleware（ログイン前の会員登録・ログインを含む）、CSRF 失敗は 403。ログイン後の next は safe_next で同一サイトの許可画面のみ（オープンリダイレクト防止）。決済ゲートウェイは設定値から解決し利用者入力で変更不可（SSRF なし）。IT test_injection_strings_in_every_api_input_are_rejected_or_harmless・test_script_values_are_rendered_as_text_on_all_screens・NUL 入力試験が PASS。DAST：SQL Injection・XSS 系の指摘 0 件、HIGH Path Traversal 1 件は誤検知に独立に同意（/api/admin/skus の sku は ORM の istartswith のみでファイル経路なし、200/400 の差は 32 文字上限の入力検証による）。

### secret-credentials — PASS

NFR-SC-07：秘密鍵・DB 接続情報は環境変数のみ（settings は env から読み、必須値に既定値なし）、.env・.dast-private・.test-private は .gitignore で追跡外（git ls-files 0 件）、.env.example は実値なし。試験設定の秘密鍵はプロセス内で都度生成。独立の値照合：.env の秘密値2件と DAST 私的資格情報・認証 context 由来の値を合わせ 10 値で、公開対象（追跡＋未追跡・非除外）916 ファイルと git 全履歴を検索し一致 0 件（値は記録しない）。API のログイン状態の平文は応答で1回返すのみで DB・ログに出さない。本番資格情報の試験利用なし（試験・DAST は専用 DB と架空の利用者）。同梱 seed の架空の管理者初期値は設計 IF-027 で検証環境専用と定められ README で本番流用を禁止（観察 SR-FULL-OBS-03 で本番前推奨として記録）。

### security-test-coverage — PASS

Applicable な挙動（認証失敗・未ログイン・権限なし・他人データ・不正入力・インジェクション・XSS・CSRF・内部情報非表示・ログ秘匿・監査ログ・セッション固定化/無操作切断/API ログイン状態の期限・秘密情報非露出・依存脆弱性・DAST）が UT（round 9 EXECUTED、234/234）と IT（round 18 EXECUTED、実施対象 188/188、NFR-SC の IT ケース 56 件）で検証され、期待値は要件の文言（401/403/404・入力エラー・0 件）由来でコードの現挙動由来ではない。Runner 入力 hash（UT 200 件・IT 203 件）は現行ファイルと全一致。DAST は 7 ケース（IT-170〜176）に割当て、round 16 実診断（6 job・38 対象・完全）を round 18 で REUSED_VERIFIED（同一 Run・同一入力 cc25ff35…・24 時間以内・今回 preflight PASS）。残る欠落は LOW 2 件：NFR-SC-11 照合の範囲と判定方法（SR-FULL-002）、許可生SQL一覧の静的検査の未自動化（SR-FULL-003）。いずれも現時点の実測・手動確認で違反 0 件のため Material な欠落ではない。

## Issues

| ID | Classification | Severity | Recommended Route | Blocking |
|---|---|---|---|---|
| SR-FULL-001 | DEPENDENCY_CONFIGURATION_ISSUE | LOW | ARCHITECTURE | False |
| SR-FULL-002 | SECURITY_TEST_GAP | LOW | INTEGRATION_TEST | False |
| SR-FULL-003 | SECURITY_TEST_GAP | LOW | INTEGRATION_TEST | False |
| SR-FULL-004 | SECURITY_REQUIREMENT_ISSUE | LOW | REQUIREMENTS | False |

### SR-FULL-001（DEPENDENCY_CONFIGURATION_ISSUE / LOW / Route: ARCHITECTURE）

- Source: docs/architecture/non-functional-design.md（DES-009 Security：NFR-SC-11 行）／docs/architecture/technology-stack.md（DES-002）
- Affected: app/Dockerfile, app/requirements.txt, docs/architecture/non-functional-design.md, docs/architecture/technology-stack.md
- Requirement: NFR-SC-11, VUL-09, VUL-10, NFR-OM-14 ／ Design: DES-002, DES-009 ／ related_adr: null
- Description: 製品イメージの構成要素の版固定と脆弱性照合が requirements.txt の直接依存 6 件に限られている。(1) 推移的依存（asgiref 3.14.0・sqlparse 0.6.1・packaging 26.4・typing_extensions 4.16.0。psycopg-binary は psycopg[binary] で同版）の版が固定されず、再ビルドで変わり得る（VUL-10 の再現性）。(2) 基盤イメージ python:3.12-slim はタグ指定で digest 固定がない。(3) 基盤イメージ同梱の pip 25.0.1 が製品イメージに残り、OSV で既知脆弱性 6 件（GHSA-4xh5-x5gv-qwph、GHSA-58qw-9mgm-455v、GHSA-6vgw-5pg2-w6jp、GHSA-jp4c-xjxw-mgf9、GHSA-qwm4-qh6w-59xr、GHSA-wf93-45jw-7689。PYSEC 別名 6 件）がある。GitHub の区分は MODERATE/LOW だが GHSA-wf93-45jw-7689（CVE-2026-8643、entry point 名のパス走査。26.1.2 で修正）は CVSS v3.1 ベクトル AV:N/AC:L/PR:L/UI:R/S:U/C:H/I:H/A:H で基本値 8.0（PYSEC-2026-196 の別ベクトルでは 5.5）。設計の NFR-SC-11 の方式が『requirements.txt で版を完全固定し照合』に留まり、推移的依存・基盤イメージ・同梱ツールの扱いを定めていないことが根本原因。
- Evidence: app/Dockerfile:2 FROM python:3.12-slim（digest なし）・pip install -r requirements.txt のみ／app/requirements.txt（直接 6 件のみ ==固定）／DES-009 NFR-SC-11 行『requirements.txt で版を完全固定し、リリース前に公開脆弱性情報と照合』／technology-stack.md:24 の基盤イメージ指定（受領指定）。診断用 mc-dast-app（製品 Dockerfile から構築、uid 10001）で docker exec による読取りのみの pip list：12 パッケージ。OSV querybatch（2026-12-18 本監査で実施）：実行時依存 11 件は既知脆弱性 0 件、pip 25.0.1 のみ上記。
- Severity 根拠（Security Impact）: pip は実行時に製品から呼ばれず、appuser（非 root）で動くアプリの利用者入力から到達する経路はない。脆弱性はいずれも攻撃者が用意したパッケージ・アーカイブの導入時の問題で、ビルドは固定版の PyPI パッケージのみ導入する。実行時依存は現時点で既知脆弱性 0 件。よって LOW（advisory、非阻害）。ただし再ビルド時に推移的依存・基盤イメージが変わると照合済みの構成と異なる版が入り得る。
- Recommended Action: DES-002/DES-009 に、推移的依存を含む版固定（制約ファイル等、既存の pip の機能で可能な範囲）、基盤イメージの digest 固定、最終イメージの pip の除去または修正版（26.2 以上）への更新、照合対象を製品イメージに導入された全パッケージとすることを方式として記載し、Implementation が Dockerfile・依存定義へ反映する。Agent は新しいツール・製品を追加しない。

### SR-FULL-002（SECURITY_TEST_GAP / LOW / Route: INTEGRATION_TEST）

- Source: app/tests/integration/static_checks.py::check_nfr_sc_11（IT-165）
- Affected: app/tests/integration/static_checks.py, reports/integration-test/integration-test-plan.json#IT-165, reports/integration-test/scoped-command-logs/IT-165-1.txt
- Requirement: NFR-SC-11, VUL-09 ／ Design: DES-009, DES-010 ／ related_adr: null
- Description: IT-165 の照合は (1) requirements.txt の行だけを OSV へ照会するため、親の仮決めで対象とした推移的依存 5 件を照合しない（ログ『checked 6 pinned product dependencies』）。(2) 合否を OSV の database_specific.severity（GitHub の区分ラベル HIGH/CRITICAL）で判定しており、要件の指標『CVSS 7.0 以上 0 件』と一致しない。例として GHSA-wf93-45jw-7689 は区分 MODERATE だが CVSS v3.1 基本値 8.0 であり、実行時依存に同様の記録があっても PASS になる。
- Evidence: static_checks.py:306-325（requirements.txt のみ解析、区分ラベル判定）／IT-165-1.txt『checked 6 pinned product dependencies against OSV』『NFR-SC-11: PASS (0 violations)』／本監査の独立照合で推移的依存 5 件は 0 件（現時点の実害なし）。
- Severity 根拠（Security Impact）: 現時点では実行時依存 11 件すべて既知脆弱性 0 件のため結論は変わらない。今後の版変更・新規公表時に、推移的依存の脆弱性や区分ラベルと CVSS 値が乖離する記録を見逃す回帰リスク。LOW（advisory、非阻害）。
- Recommended Action: IT-165 の照合対象を製品イメージに導入された全パッケージ（少なくとも直接＋推移的依存）とし、判定を CVSS 基本値（ベクトルから算出、v3.1 を優先、複数記録は最大値）で 7.0 以上を不合格とする。期待値は NFR-SC-11 の文言から導出する。

### SR-FULL-003（SECURITY_TEST_GAP / LOW / Route: INTEGRATION_TEST）

- Source: app/tests/integration/static_checks.py
- Affected: app/tests/integration/static_checks.py, docs/architecture/test-strategy.md#Static Security, reports/integration-test/integration-test-plan.json
- Requirement: NFR-SC-04, VUL-04, NFR-SC-21 ／ Design: DES-009, DES-010, CMP-014 ／ related_adr: null
- Description: DES-009 Security と test-strategy.md（DES-010）の Static Security は『生SQLの呼出し箇所が許可生SQL一覧①〜⑦に限られ値をパラメータで渡していること』を静的セキュリティ検査として定めているが、これを機械的に確認する検査が単体・結合のいずれにも無い（static_checks.py の関数一覧、tests 配下の検索で該当なし）。
- Evidence: 製品の生 SQL 呼出し 10 箇所（accounts/services.py:76・164、core/db.py:25、operations/seed_loader.py:523・554・676、orders/services.py:354、migrations RunSQL 2 件）を本監査で手動確認し、すべて一覧の固定文で値は %s バインド、LOCK TABLE の識別子は quote_name 済みの登録モデル名。IT の攻撃文字列試験と DAST（SQL Injection 0 件）でも違反なし。
- Severity 根拠（Security Impact）: 現行コードに SQL インジェクションのリスクはない。将来の変更で一覧外の生 SQL や文字列連結が入った場合の回帰検出が手動レビュー依存。LOW（advisory、非阻害）。
- Recommended Action: STATIC_SECURITY の実コマンドに、製品コード（tests を除く）の raw・cursor.execute・RunSQL・extra・RawSQL 呼出しを許可生SQL一覧と照合し、f-string・format・連結による SQL 組立てを拒否する検査を追加する（LOCK TABLE の quote_name 組立ては一覧④として許容）。

### SR-FULL-004（SECURITY_REQUIREMENT_ISSUE / LOW / Route: REQUIREMENTS）

- Source: docs/requirements/non_functional_requirements.md（NFR-SC-11）
- Affected: docs/requirements/non_functional_requirements.md, docs/architecture/non-functional-design.md, app/tests/integration/static_checks.py
- Requirement: NFR-SC-11, VUL-09, NFR-OM-14 ／ Design: DES-009 ／ related_adr: null
- Description: NFR-SC-11 の『本システムが利用する全ての依存ライブラリ』の範囲（直接依存／推移的依存／基盤イメージ同梱のビルドツール／OS パッケージ）と、指標『CVSS 7.0 以上』に用いる CVSS の版・情報源が要件に定義されていない。現在は親の仮決め（実行時に使用する直接＋推移的依存を対象、同梱 pip 等は対象外。人レビューなし）で運用されており、解釈次第で合否が変わる（同梱 pip には CVSS v3.1 基本値 8.0 の記録がある）。
- Evidence: non_functional_requirements.md の NFR-SC-11 行（対象：全依存ライブラリ、指標：CVSS 7.0 以上 0 件）／親の仮決め（本監査の依頼）／SR-FULL-001 の照合結果。
- Severity 根拠（Security Impact）: 仮決めの解釈は要件の文言『利用する』と整合し妥当（SR-FULL-OBS-01）。ただし人の確認がないまま範囲が狭く確定すると、本番前の確認で同梱ツール・OS パッケージの脆弱性が評価対象から外れたままになる。LOW（advisory、非阻害）。新たな業務要件は求めない。
- Recommended Action: Requirements が NFR-SC-11 の対象範囲と CVSS の判定基準を仮決め（ASM）または未決事項（NOQ）として記録し、システム運用担当の確認を受ける。商用利用開始前（後続リリース）に再評価する。

## Evidence

### Dynamic Security（DAST）

- verification: `reports/integration-test/dynamic-security/verification.json`（163c6639a20999e545d9ebae7d49c0322f9795b5b77e12914d8872f59bf04b05）— round 18 / REUSED_VERIFIED / diagnosis_executed=false / PASS
- 再利用元: round 16 EXECUTED、scan 391ab0b88155765ce662376323df2610be6e4d93563c69426c62ae971b32fc37（完了 2026-12-17T17:34:17.721750+00:00、24 時間以内）、input_state cc25ff35d6508ffe3ca5e6671643e19f5d2f1e0c0cf375ed5bd40a5044219d54（171 ファイル現行一致）
- preflight PASS、6 job 完全、対象 38 件、ケース IT-170〜IT-176
- 指摘: HIGH 1（誤検知・独立同意）、MEDIUM 2（HTTP Only Site、ENV-01）、LOW 0、情報 1399、SQLi 0、XSS 0
- triage: `reports/integration-test/dynamic-security/triage.json`（2d16f88b5799bfc787ea7b81c5c67abe7bd827e5d28cc323b7a217cb1c703eec）、state-fixation-summary（f1db6ad0a514d2e0c2920ce9a11ce55472902e9c6f357712c4e8c5a6ef250d09）
- deployment fingerprint stability: `deployment-fingerprint-stability-pre-round-15.json`（589400e66349…）、`deployment-fingerprint-stability-round-16.json`（1fb75e86b99e…）、`deployment-fingerprint-stability-round-18.json`（4631f8eb4e30…）
- 診断回数（実診断）6 回（round 7, 8, 9, 10, 13, 16）／再利用 5 回（round 11, 12, 14, 17, 18）

### Test Foundation（実行／検証区分）

- 本監査: VERIFIED_EXISTING_EVIDENCE（SecurityReview は pytest を再実行していない。Runner の入力 hash を現行ファイルと照合）
- Unit: `reports/unit-test/scoped-execution.json`（e61180dedffa305112fd7d74c0e921dec49f93609f96db2148d254fe47c19f16）round 9 EXECUTED、234/234 PASS（全計画 98.73%、実施対象 100%、除外 3）、入力 200 件一致
- Integration: `reports/integration-test/scoped-execution.json`（b9f5c626844dd8bbe15ce0d347047ed33339c7d11e9bfcc194b37eee28b01d0e）round 18 EXECUTED、188/188 PASS（全計画 65.51%、実施対象 100%、除外 99）、入力 203 件一致
- mechanical_source: unit 53f80d795ddd37fe440ce8329ce69a3abe13a619279d535bb9400d9d63539222、integration 16876640974cee7c7198856934942c876baba113f5f529a9ef93377a0e714fdc

### Secret / Dependency

- 秘密値照合: 10 値 × 公開対象 916 ファイル＋git 全履歴 → 一致 0 件（値は記録しない）
- 依存照合（OSV、本監査で実施）: 実行時依存 11 件（直接 6＋推移的 5）既知脆弱性 0 件。同梱 pip 25.0.1 は 6 件（最大 CVSS v3.1 8.0、GitHub 区分 MODERATE/LOW）

## NFR-SC-11 親の仮決めの評価

- 仮決め: NFR-SC-11 の照合対象を実行時に使用する依存（requirements.txt の直接依存とその推移的依存）とし、基盤イメージ同梱の pip 等ビルドツールは対象外
- 妥当性: 妥当（要件の文言『本システムが利用する』と目的（VUL-09）に整合。pip は実行時に未使用で利用者入力からの到達経路がない）／残存リスク: LOW
- 条件: 人の確認を経て要件へ記録（SR-FULL-004）；本番前に pip の更新/除去・推移的依存と基盤イメージの版固定（SR-FULL-001）；照合範囲と CVSS 判定の自動化（SR-FULL-002）

## Observations

### SR-FULL-OBS-01 NFR-SC-11 の親の仮決めの妥当性と残存リスク

妥当性：要件は『本システムが利用する全ての依存ライブラリ』であり、アプリが import・実行する直接依存とその推移的依存に限る解釈は文言・目的（VUL-09 の脆弱なコンポーネント利用による侵害の防止）と整合する。pip は製品コードから呼ばれず、appuser の実行時に利用されないため『利用する依存ライブラリ』に当たらないとする判断は合理的。仮決めの範囲（直接 6＋推移的 5）での独立照合結果は既知脆弱性 0 件で、仮決めの下で NFR-SC-11 は充足。残存リスク：(a) 同梱 pip 25.0.1 に既知脆弱性があり、うち 1 件は CVSS v3.1 基本値 8.0 の記録（情報源で 5.5 との差）—実行時到達経路なし、悪用には悪性パッケージの導入（ビルド時・シェル権限）が必要で、侵入後の権限拡大の追加手段にもならないため低い。(b) 推移的依存・基盤イメージが版未固定のため、再ビルドで照合済み構成から変わり得る。(c) OS パッケージ（Debian 13 基盤）は要件の『依存ライブラリ』の範囲外として照合していない。(d) 試験（IT-165）は直接依存のみ・区分ラベル判定で、仮決めの範囲を自動では保証しない。評価：仮決めは本リリース（架空データ上の稼働確認）では受容可能。ただし人の確認を経て要件へ記録し（SR-FULL-004）、本番前に pip の更新/除去・推移的依存と基盤イメージの版固定（SR-FULL-001）、照合範囲と CVSS 判定の自動化（SR-FULL-002）を行うことを推奨。

### SR-FULL-OBS-02 DAST の有効性・再利用・判定

verification.json（163c6639…）は round 18・REUSED_VERIFIED・diagnosis_executed false・status PASS・errors 0。再利用元は round 16 の実診断（diagnosis_executed true、scan 391ab0b8…、完了 2026-12-17T17:34:17Z、本監査時点で 24 時間以内）。input_state（cc25ff35…）の 171 ファイルは現行と全一致、scan の hash 一致、今回 preflight 6 job PASS、ZAP 2.17.1 固定イメージ（digest 指定）、6 job すべて scan_complete・auth_probe 前後 200、対象 38 件被覆。指摘：HIGH 1（Path Traversal /api/admin/skus sku、confidence Low）、MEDIUM 2（HTTP Only Site）、情報 1399。HIGH は triage.json（2d16f88b…、raw 391ab0b8… に束縛、dast-triage-validation PASS）で誤検知とされ、本監査も製品コード（ORM の istartswith のみ、ファイル経路なし、32 文字上限の入力検証で 200/400 差）から独立に同意。MEDIUM は ENV-01 の HTTP（NFR-SC-02 で許容）によるもので、本番は SECURE_SSL_REDIRECT・HSTS・Secure Cookie が起動条件で強制され NFR-SC-29 の閾値（高以上 0 件）に影響しない。診断回数（実診断）6 回（round 7・8・9・10・13・16）、再利用 5 回（round 11・12・14・17・18）を別集計。state-fixation-summary（f1db6ad0…）は round 16 の完了条件をすべて満たし（失敗ラッチなし・pre_diffs 0・restore_failures 0・読取り照合一致）、deployment 指紋は round 16／18 とも 25 回決定的（9911b454…）。

### SR-FULL-OBS-03 同梱初期データの架空の管理者初期値

app/seed/initial_data.json は製品イメージに含まれ（load_initial_data が使用、/app/seed を確認）、検証環境専用の架空の管理者・購入者の初期値を持つ。設計 IF-027・DES-009 で検証環境専用・管理者ごとに異なる値と定め、README で本番流用を禁止、static check（NFR-SC-25/16）で確認済み。NFR-SC-07 の秘密情報の定義外であり Issue としないが、本番前に本番イメージから同梱 seed を除外する、または本番手順で同梱ファイルを使えないようにするなどの構成・運用上の対策を推奨。

### SR-FULL-OBS-04 要件で受容された残存リスク（人レビュー待ち）

ASM-REQ-12（登録済みメールアドレスの通知・試行回数制限なし・管理者 MFA なしの組合せによる列挙と推測試行の残存リスク、NOQ-08）は要件で緩和策（パスワード方針・区別しない失敗通知・失敗の監査ログ）とともに受容され、実装は緩和策を満たす（利用者不存在時のダミー照合による応答時間差の縮小も実装）。ASM-REQ-13（ログイン前の会員登録・ログインへの CSRF 保護）は Django 標準の CSRF 保護で実装・試験済み。いずれも人レビュー未実施のため、商用利用開始前の再評価を要件どおり維持すること。

### SR-FULL-OBS-05 変更された DAST 試験側コードの安全性

前回 FULL packet から変更された app/tests/dast/prepare_dast.py・state_restorer.py・token_relay.py は試験専用で製品イメージに含まれない（.dockerignore、/app/tests 不在を確認）。復元サービスは起動時に verification 環境・隔離マーカー・DEBUG/試験フック無効・専用 DB・基準スナップショットと定義ファイル hash の一致を確認し、DDL・生 SQL を実行しない。中継と復元サービスは内部ネットワークのみでホストへのポート公開なし、写しは読取り専用マウント。製品の CSRF 保護・送信トークン・認可は緩めていない。

### SR-FULL-OBS-06 本番専用の制御と実施範囲

TLS 1.2 以上（NFR-SC-02）、暗号化通信でのセッション情報送信（NFR-SC-19 の一部）、保存データ暗号化（NFR-SC-20）、外部到達範囲（NFR-SC-26）は要件の検証方法が『運用時に測定』であり EXCLUDED（FUTURE_OPERATIONS／OPERATIONS_MEASUREMENT）。コード上の前提（production での SSL リダイレクト・HSTS・Secure Cookie 強制、DB のループバック公開）は確認済み。完了は EXPERIMENT_EXECUTION_TARGETS 内の完了であり、全 NFR 達成ではない。検証環境の compose は app の 8000 番を全インタフェースへ HTTP で公開するため、共有ネットワーク上の検証では到達範囲に留意（ENV-01 は HTTP 許容）。

## 本番前の推奨事項

- 最終イメージの pip を除去する、または修正版（26.2 以上）へ更新する（SR-FULL-001）
- 推移的依存を含めて版を固定し、基盤イメージ python:3.12-slim を digest で固定する（SR-FULL-001、VUL-10）
- IT-165 の照合対象を製品イメージの全導入パッケージとし、CVSS 基本値 7.0 以上で判定する（SR-FULL-002）
- 許可生SQL一覧の静的検査を自動化する（SR-FULL-003）
- NFR-SC-11 の対象範囲・CVSS 判定基準を要件へ記録し人の確認を受ける（SR-FULL-004）。OS パッケージの照合要否は本番基盤の選定時に決める
- 本番イメージ・本番手順で同梱の架空 seed を使えないようにする（SR-FULL-OBS-03）
- 商用利用開始前に ASM-REQ-12/13 の受容リスクを再評価し、本番構築時に NFR-SC-02/19/20/26 を測定する（SR-FULL-OBS-04/06）

## Recommended Route

- 阻害 Issue なし（recommended_route: null）。advisory の差戻し先: SR-FULL-001→ARCHITECTURE、SR-FULL-002→INTEGRATION_TEST、SR-FULL-003→INTEGRATION_TEST、SR-FULL-004→REQUIREMENTS

## 不変更の宣言

正本・コード・試験・app/ 配下・.dast-private/state・dast-triage-* は変更・生成していない。mc-dast-* は停止していない（読取りのみ）。

完了は EXPERIMENT_EXECUTION_TARGETS 内の完了であり、全 NFR 達成ではない
