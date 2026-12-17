# DAST 高リスク指摘 個別triage（DYNAMIC_SECURITY_TRIAGE）— round 13

- reviewer: SecurityReview / task: DAST_FINDING_TRIAGE / workflow_profile: SPEC_DRIVEN_DESIGN
- run_id: SDD-MC-20261217-001 / audit_scope: INTEGRATION_TEST / execution_round: 13
- raw scan: `reports/integration-test/dynamic-security/runs/SDD-MC-20261217-001/fb0175a11a23af61ac5d9f24831ab1e52df792b806ec1802dbfdb35877593067/scan-a01e830fd20749ceb7bae71083847c4d.json` (sha256 `42f172ed588c6ed1956ef4a271604ddcacbaeff4a34b204a15806e12bf6f2dac`)
- verification: `reports/integration-test/dynamic-security/verification.json` (sha256 `0c9a9c5e2c20f005b2d87212bf9f0b08463d72eba9d463b98df8e81c7569b710`, EXECUTED, status FAIL)
- design_manifest_sha256: `688fd75659b0296722e131f1d9209570ccc9b9e85fa0e1eb959cbb13ccdd03ce` / execution_scope: FUNCTIONAL_STATIC_20261215 (`5a020e05503ebd75e96c6a592919ba95ce61e12a97e0e486421b91dfab302119`)
- input_packet（参照のみ）: `reports/assurance-inputs/SDD-MC-20261217-001/INTEGRATION_TEST/revisions/551a669672d7ace77f1afc43c2a8d14e0fa8b07580bcbe41a072e323f64f301a.json` — 本triageはscan raw・verification・private-findingsに直接束縛する限定作業。round 13 のValidator後packetは親が生成し、正式Security Reviewで使用する
- 判定: **PASS**（個別高リスク指摘triageの判定結果。正式なINTEGRATION_TEST SecurityReview・Integration Validator・Gateの代替ではない）

## 指摘一覧（raw）

- 全1403件: HIGH 1 / MEDIUM 2 / LOW 0 / INFO 1400。SQLi系ルールの警告 0件
- 6 job全て preflight PASS・scan_complete・active_message_count>0・auth probe 前後200・rule_inventory 全enabled

## HIGH: Path Traversal（FALSE_POSITIVE）

- finding_id: `62375946d3acb9fe5ba0ee05f92910e1df7431771217cea9e75603c0734182bd`（ADMIN-API GET /api/admin/skus, sku, plugin 6 / alertRef 6-5, confidence Low）
- 要件/設計: FR-040 / IF-020, DES-008, EC-033 / related_adr: null
- 再現証跡: `reports/security-review/dast-triage-reproduction-62375946-r13.json` (sha256 `38d572f049ed4d69cd23d809caddacd6985659967428ec9d020702eab612e046`)
- 理由: ZAP Path Traversal（plugin 6, alertRef 6-5 = URL末尾名を値とするcheck 5, confidence Low）。round 13 現行DAST環境（配備コード＝リポジトリ、入力hash fb0175a1…不変）で元ペイロード sku=skus を再送し、ZAP記録応答と同一hashの200・0件を再現。ZAPの比較値（固定イメージ内で確認した38文字の非存在名定数）はFR-040のSKU条件32文字上限超過で400 VALIDATION_ERROR(field=sku)となり、この200/400差が警告の発生条件であることを再現した。同定数の32文字接頭辞・無関係英数字32文字は元ペイロードと同一hashの200・0件、33文字は同じ400で、差異の原因は長さ検証と確定。/etc/passwd・相対走査・Windowsパス・WEB-INF・file://・/proc/self/environ・アプリ内ファイル・二重符号化・NUL付加等21変種は32文字以下が全て同一hashの200・0件、33文字以上は400で、ファイル内容マーカーは皆無。陽性対照（管理者確認、全72件、既存SKU完全一致・大小文字違いで1件、前方一致、不一致接尾辞0件、../付き既存SKU 0件、トークン無し・不正トークン401、マーカー検出器自己試験、ログアウト後401）は全て成立。静的にもIF-020→list_skus_adminはORMの sku__istartswith 照会のみでファイルアクセス経路がない。よって誤検知。SQLi非再現・過去round判定は根拠にしていない。

| 検査 | 値 | 結果 |
|---|---|---|
| 元ペイロード（ZAP message 124 と同一query） | sku=skus | 200・0件・本文hashがZAP記録と一致 |
| ZAP比較値（非存在名定数） | 38文字 | 400 VALIDATION_ERROR field=sku |
| 長さ境界 | 32文字（定数接頭辞・無関係英数字） | 元と同一hashの200・0件 |
| 長さ境界 | 33文字 | 400 field=sku |
| 走査変種21種 | /etc/passwd, ../, Windows, WEB-INF, file://, /proc/self/environ, NUL 等 | ≦32文字は全て同一hashの200・0件、>32文字は400。ファイル内容マーカー0 |
| 陽性対照 | 管理者確認・全件・完全一致・大小文字・前方一致・不一致・トークン無し/不正・検出器自己試験・ログアウト後 | 全て期待どおり |

SQLi系の非再現・過去round（8/10）の判定は根拠にしていない。

## MEDIUM: HTTP Only Site（2件、非阻害）

- `bcd2a9f2a3bb17103aca5c682733c6968d4563b2c88657a627d6f379e2aae561` ANONYMOUS-API POST /api/auth/login — ACCEPTED_ENVIRONMENT_BY_DESIGN（NFR-SC-02, NFR-SC-19, DIF-08, ENV-01）
- `8c42d34f830e43d38f74d01af73b34e281b4ef939d88c7d5c898c23f32b5631e` ADMIN-API POST /api/admin/orders/12/shipment — ACCEPTED_ENVIRONMENT_BY_DESIGN（NFR-SC-02, NFR-SC-19, DIF-08, ENV-01）

DAST専用の検証環境（MC_ENVIRONMENT=verification、--internal ネットワーク mc-dast-net）を HTTP で診断した結果。NFR-SC-02 は『ENV-01 は HTTP を許容する』と明記し、本番（ENV-02）のHTTPS限定・TLS1.2以上は運用時測定（DIF-08、実施範囲外）。製品構成は settings_base で production 時 SECURE_SSL_REDIRECT=True・HSTS 31536000秒・INCLUDE_SUBDOMAINS。高リスクではなく、一括IGNOREせず個別記録

## 状態固定の公開要約

- `reports/integration-test/dynamic-security/state-fixation-summary.json` (sha256 `45ad052db2101ad06f3815afe2f73b10549cc2255a6e2fcebd542615c11eca10`) — **CONSISTENT**
  - completion_criteria_all_true: True
  - restore_failures_zero: 8080/8081/8082 全0、restorer post_failures 全0
  - lock_timeouts_zero_and_latch_not_set: lock_timeouts 全0、latched=false、latched_rejections 全0、token_fetch_failed 0、upstream_errors 0
  - pre_diffs_zero: True
  - read_only_verification_match: baseline 6713028a… で BUYER-API/BUYER-SCREEN 差分0（prepare証跡の restorer_ready・verify_after_reload/seeds と同一baseline）
  - relay_id_matches_prepare_restart: 64228ecd… 一致
  - verification_binding: summary の verification.sha256 0c9a9c5e… = 現 verification.json = verifications/round-13.json、scan_sha256 42f172ed…・input_state fb0175a1… 一致
  - private_evidence_hashes: state-fixation-collect（3ff3e6a2…）・prepare-check（ca87b2b6…）の実ファイルhash一致。collect証跡の relay_counts・restorer_stats・read_only_verification は公開要約と完全一致
  - public_summary_privacy: 件数・真偽・識別子・hashのみ。本文・Cookie・トークン・攻撃文字列なし

所見（いずれも非阻害）:
- SR-DAST-R13-OBS-01 [INFO] restorer_post_processing の orders_created_structure_ok（31/40）は『構造一致した post 記録数』、orders_created_total（534/536）は『作成注文数の合計』で単位が異なる。完了条件には含まれず、ZAPが配送先等を改変した注文は shipping_matches_seed が偽になるため値の差自体は異常ではない。比率として読まれないよう名称・説明の明確化を推奨（任意）
- SR-DAST-R13-OBS-02 [INFO] 8081 で wait_over_1s=2072（wait_max 2.65秒）。lock_timeout 120秒に対し超過0・失敗0で状態固定の合否に影響しない。性能値は実施範囲外（EXCLUDED）として扱い、合否根拠にしない
- SR-DAST-R13-OBS-03 [INFO] 要約の verification.status=FAIL は本triage前の未解決HIGHを反映した round 13 時点の値。次の verify で verification.json が更新されると要約の verification.sha256 は現行ファイルと一致しなくなるが、archive round-13.json（同一hash）で追跡可能。親は再検証後の状態固定要約の扱い（再収集または round 13 束縛の明示）を判断すること

## 副作用・禁止事項

- triage用に1回ログインし POST /api/auth/logout で失効（以後 /api/auth/me 401）。DAST DB に当該診断用管理者のログイン成功・ログアウト監査記録が追加される（BUYER系の状態固定baseline対象外）
- 中継 8081/8082 不使用、コンテナ/ネットワーク停止なし、app/・scan・private入力・正本・試験の変更なし、DAST入力hash fb0175a1… 不変（再計算で確認）。秘密値・認証header・応答本文・個人情報は記録していない。

## 結論

round 13 raw（42f172ed…）の唯一のHIGH 62375946…（Path Traversal, ADMIN-API GET /api/admin/skus sku）を現行DAST環境で独立に再現し、元ペイロード・ZAP比較値・長さ境界・走査変種・陽性対照により誤検知（FR-040 SKU 32文字上限による400が差異の原因）と判定。MEDIUM HTTP Only Site 2件はENV-01のHTTP許容による環境起因で非阻害。状態固定要約は失敗0・超過0・照合一致で証跡と整合。実不具合なし。正式な統合Validator→Quality/Security/Traceability→Gateは別途必要。
