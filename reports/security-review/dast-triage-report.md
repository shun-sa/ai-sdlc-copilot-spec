# DAST 高リスク指摘 個別triage（round 16）

| 項目 | 値 |
|---|---|
| reviewer | SecurityReview |
| task | DAST_FINDING_TRIAGE |
| validation_kind | DYNAMIC_SECURITY_TRIAGE |
| workflow_profile | SPEC_DRIVEN_DESIGN |
| audit_scope | INTEGRATION_TEST |
| run_id | SDD-MC-20261217-001 |
| execution_round | 16 |
| generated_at | 2026-12-18T02:47:41+09:00 |
| status | PASS |
| raw_sha256 | `391ab0b88155765ce662376323df2610be6e4d93563c69426c62ae971b32fc37` |
| scan | `reports/integration-test/dynamic-security/runs/SDD-MC-20261217-001/cc25ff35d6508ffe3ca5e6671643e19f5d2f1e0c0cf375ed5bd40a5044219d54/scan-d038d235face4a40a73d71cc3df6bead.json` |
| input_state | `cc25ff35d6508ffe3ca5e6671643e19f5d2f1e0c0cf375ed5bd40a5044219d54` |
| verification | `af40740a46f14f060967b9875c24bba1965d68364b8983350ef9426dc4e0d63b`（round 16, ERROR, NOT_RUN, diagnosis_executed=True, scan キー=False） |
| design_manifest_sha256 | `688fd75659b0296722e131f1d9209570ccc9b9e85fa0e1eb959cbb13ccdd03ce` |
| execution_scope | FUNCTIONAL_STATIC_20261215 `5a020e05503ebd75e96c6a592919ba95ce61e12a97e0e486421b91dfab302119`（EXPERIMENT_EXECUTION_TARGETS） |
| input_packet | `reports/assurance-inputs/SDD-MC-20261217-001/INTEGRATION_TEST/revisions/77672b7caa004df3a2592e8c1b3d7f3ac8cda7fabe4e18a8589086a5fa4985aa.json` `9a8a2330c5eb0bcb95b4671a7a87f5b0221e6160e70dfdde579f31844eff9f65` |
| JSON報告 | reports/security-review/dast-triage-report.json `2af44a2321f9eb9a37cd374f3a0bd79cbb073ecee6b2da98eec2fd2bb983013e` |

本報告は個別指摘のtriageであり、正式な INTEGRATION_TEST SecurityReview・Integration Validator・Gate を代替しない。

## スキャン概要
- 警告 1402 件：HIGH 1 / MEDIUM 2 / LOW 0 / INFO 1399、SQLi 系規則 0 件
- 6 job 全て preflight PASS・scan_complete・active_message_count>0・auth probe 前後200・rule_inventory 全enabled

## HIGH：Path Traversal（62375946d3acb9fe5ba0ee05f92910e1df7431771217cea9e75603c0734182bd）

- 対象：ADMIN-API GET /api/admin/skus param=sku、plugin 6 / alertRef 6-5、confidence Low
- 判定：**FALSE_POSITIVE**
- 要件・設計：FR-040／IF-020, DES-008, EC-033（related_adr: null）
- 再現証跡：`reports/security-review/dast-triage-reproduction-62375946-r16.json` sha256 `78c89e7725aeae2ad2714fa2144d72acd3d952493285b8768dda2650e65fdac3`

### 根拠

ZAP Path Traversal（plugin 6, alertRef 6-5 = URL末尾名を値とする check 5, confidence Low）。round 16 raw 391ab0b8…（入力hash cc25ff35…、再現前後で再計算し不変、配備コード＝リポジトリ）の現行DAST環境で、元ペイロード sku=skus（ZAP message 124 と同一 request line）を2回再送し、ZAP記録応答と同一hash の200・0件を再現。固定ZAPイメージ（--network none）内で確認した比較用定数 thishouldnotexistandhopefullyitwillnot（38文字）は FR-040 の SKU 32文字上限超過で 400 VALIDATION_ERROR(field=sku) となり、この200/400差が警告の発生条件であることを再現した。同定数の32文字接頭辞・無関係英数字32文字・前後空白付き32文字は元ペイロードと同一hash の200・0件、33文字は同じ400で、差異の原因は長さ検証と確定。/etc/passwd・相対走査・Windows/UNCパス・WEB-INF・file://・/proc/self/environ・/etc/hosts・アプリ内ファイル・多重符号化・NUL付加等24変種は32文字以下が全て同一hash の200・0件、33文字超は400で、ファイル内容マーカーは皆無。陽性対照（管理者確認、全72件、既存SKU完全一致・小文字化・前後空白付きで1件、前方一致、不一致接尾辞0件、../付き既存SKU 0件、元フィルタ sku無し36件、トークン無し・不正トークン401、マーカー検出器自己試験、ログアウト後401）は全て成立。静的にも IF-020 AdminSkusView→list_skus_admin は ORM の sku__istartswith 照会のみでファイルアクセス経路がない。よって誤検知。round 13 判定・Integration調査記録・SQLi非再現は根拠にしていない。

### 再現の主要観測（本文は sha256 のみ）

| ラベル | SKU長 | status | 本文sha256（先頭12） | 件数 | エラー項目 | マーカー |
|---|---|---|---|---|---|---|
| original_payload | 4 | 200 | ec74d721ffd8 | 0 | - | なし |
| original_payload_repeat | 4 | 200 | ec74d721ffd8 | 0 | - | なし |
| zap_nonexistent_filename_compare | 38 | 400 | ab90a7c0d98b | - | sku | なし |
| nonexistent_32chars_prefix_of_zap_constant | 32 | 200 | ec74d721ffd8 | 0 | - | なし |
| nonexistent_33chars_prefix_of_zap_constant | 33 | 400 | ab90a7c0d98b | - | sku | なし |
| random_alnum_32 | 32 | 200 | ec74d721ffd8 | 0 | - | なし |
| random_alnum_33 | 33 | 400 | ab90a7c0d98b | - | sku | なし |
| padded_32_with_surrounding_spaces | 32 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_01 | 11 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_02 | 22 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_03 | 28 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_04 | 24 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_05 | 18 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_06 | 21 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_07 | 15 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_08 | 18 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_09 | 14 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_10 | 12 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_11 | 18 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_12 | 30 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_13 | 22 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_14 | 12 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_15 | 12 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_16 | 10 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_17 | 26 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_18 | 1 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_19 | 2 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_20 | 5 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_21 | 40 | 400 | ab90a7c0d98b | - | sku | なし |
| traversal_variant_22 | 28 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_23 | 10 | 200 | ec74d721ffd8 | 0 | - | なし |
| traversal_variant_24 | 30 | 200 | ec74d721ffd8 | 0 | - | なし |
| positive_control_all_skus | - | 200 | b20735fb3752 | 72 | - | なし |
| positive_control_exact_existing_sku | 10 | 200 | 8bba9cba25ca | 1 | - | なし |
| positive_control_case_insensitive_exact | 10 | 200 | 8bba9cba25ca | 1 | - | なし |
| positive_control_prefix_existing_sku | 3 | 200 | b20735fb3752 | 72 | - | なし |
| positive_control_non_matching_suffix | 13 | 200 | ec74d721ffd8 | 0 | - | なし |
| positive_control_exact_sku_with_traversal_prefix | 13 | 200 | ec74d721ffd8 | 0 | - | なし |
| positive_control_exact_sku_with_surrounding_spaces | 10 | 200 | 8bba9cba25ca | 1 | - | なし |
| positive_control_original_filters_without_sku | - | 200 | ecd81abebf7a | 36 | - | なし |
| positive_control_no_token | - | 401 | e287c67fca97 | - | - | なし |
| positive_control_invalid_token | - | 401 | e287c67fca97 | - | - | なし |

陽性対照：authenticated_as_admin_via_api_auth_me=True、search_reaches_db_all_skus_nonzero=True、exact_existing_sku_returns_1=True、case_insensitive_exact_returns_1=True、prefix_match_returns_rows=True、non_matching_suffix_returns_0=True、traversal_prefix_on_existing_sku_not_normalized_returns_0=True、trimmed_exact_sku_returns_1=True、original_filters_without_sku_return_rows=True、no_token_401=True、invalid_token_401=True、marker_detector_self_test_detects_passwd_winini_environ_webxml=True、token_revoked_after_logout=True

認証セッション：login 200、me role=admin、logout 204、ログアウト後 me 401

## MEDIUM（個別評価・一括IGNOREなし）

- HTTP Only Site ANONYMOUS-API POST /api/auth/login（bcd2a9f2a3bb…）：ACCEPTED_ENVIRONMENT_BY_DESIGN、非阻害。DAST専用の検証環境（MC_ENVIRONMENT=verification、--internal ネットワーク mc-dast-net）を HTTP で診断した結果。NFR-SC-02 は「ENV-01 は HTTP を許容する」と明記し、本番（ENV-02）の HTTPS 限定・TLS1.2以上は運用時に測定（DIF-08、NOQ-04・ASM-REQ-02 により本実験では EXCLUDED）。製品設定 settings_base.py の production 構成は SECURE_SSL_REDIRECT=True・SECURE_HSTS_SECONDS=31536000・INCLUDE_SUBDOMAINS（152-154行）で round 13 時点と同一ファイル。高リスクではなく、一括IGNOREせず個別に記録する
- HTTP Only Site ADMIN-API POST /api/admin/orders/12/shipment（8c42d34f830e…）：ACCEPTED_ENVIRONMENT_BY_DESIGN、非阻害。DAST専用の検証環境（MC_ENVIRONMENT=verification、--internal ネットワーク mc-dast-net）を HTTP で診断した結果。NFR-SC-02 は「ENV-01 は HTTP を許容する」と明記し、本番（ENV-02）の HTTPS 限定・TLS1.2以上は運用時に測定（DIF-08、NOQ-04・ASM-REQ-02 により本実験では EXCLUDED）。製品設定 settings_base.py の production 構成は SECURE_SSL_REDIRECT=True・SECURE_HSTS_SECONDS=31536000・INCLUDE_SUBDOMAINS（152-154行）で round 13 時点と同一ファイル。高リスクではなく、一括IGNOREせず個別に記録する

## 参考記録

- SQL Injection 系（plugin 40018/40019/40020/40021/40022/40024/40027/90018）：現行 0 件、RECORD_ONLY_NOT_IN_CURRENT_SCAN。現行 raw に該当警告なし。非再現は誤検知の根拠にしておらず false_positives に含めない。正式 Security Review で静的確認（ORM・パラメータ化）を継続評価する

## 状態固定要約の確認：CONSISTENT

- completion_criteria_all_true：True
- restore_failures_zero：8080/8081/8082 全0、restorer post_failures 全0
- lock_timeouts_zero_and_latch_not_set：lock_timeouts 全0、latched=false、latched_rejections 全0、token_fetch_failed 0、upstream_errors 0
- pre_diffs_zero：True
- read_only_verification_match：baseline 6713028a… で BUYER-API/BUYER-SCREEN 差分0
- relay_id_matches_prepare_restart：5fbfdbc7… 一致
- verification_binding：summary の verification.sha256 af40740a… = 現 verification.json = verifications/round-16.json（status ERROR、scan_sha256/input_state は null。raw は index.json で束縛）
- public_summary_privacy：件数・真偽・識別子・hash のみ。本文・Cookie・トークンなし
- SR-DAST-R16-OBS-01（INFO）：restorer_post_processing の orders_created_structure_ok（32/535、40/536）と orders_created_total は単位が異なる（round 13 OBS-01 と同じ）。完了条件には含まれず状態固定の合否に影響しない
- SR-DAST-R16-OBS-02（INFO）：8081 の wait_over_1s=913（wait_max 2.60秒）。lock_timeouts 0・失敗0で状態固定の合否に影響しない。性能値は実施範囲外（EXCLUDED）として扱い合否根拠にしない

## 手続き上の前提（セキュリティ脆弱性ではない）

- SEC-DAST-TRIAGE-PROC-02（OPEN、推奨経路 INTEGRATION_TEST）：round 16 verification.json は stale な round 13 triage.json により alert_errors が ValueError となった ERROR receipt で、scan キーを持たない。validate_triage は receipt['scan']['path'] を必須参照するため、本報告が正しくても実行時に失敗しうる（round 13 の SEC-DAST-TRIAGE-PROC-01 と同型）。本triageで triage.json（round 13 用）は triage-history へ退避済みで不存在。
  - 解消手順：Integration が共通 Runner の verify を新 round で再実行すると、同一入力 cc25ff35…・24時間以内・今回の preflight で raw 391ab0b8… を再利用し、HIGH 未解決として FAIL（scan キー付き）になる。その後、本報告と再現証跡（raw 391ab0b8… に束縛済み・変更不要）のまま validate-triage を再実行し、続く verify で REUSED_VERIFIED を判定する。検証・判定の閾値は変えない

## triage 履歴の退避

- round_13_report_copy：`reports/integration-test/dynamic-security/triage-history/round-13-raw-42f172ed-dast-triage-report.json` `824d6cd06a79cae6b2a0a73870a83e089c6009291bb0ab29a503963882319f31`
- round_13_report_md_copy：`reports/integration-test/dynamic-security/triage-history/round-13-raw-42f172ed-dast-triage-report.md` `b98136e99cf1a9b5e2c2855ffd6ff1469d558f4fe3b65fe3934ff1c43a50a843`
- round_13_validation_result_copy：`reports/integration-test/dynamic-security/triage-history/round-13-raw-42f172ed-dast-triage-validation-result.json` `318c15c90682c5064e08d2add083896e7c73ccfa42f398b1043e844881a3c5ac`
- round_13_triage_json_moved：`reports/integration-test/dynamic-security/triage-history/round-13-raw-42f172ed-triage.json` `4298c20962e3dd758bf44e0ddb38db90c89b57a995ad589bc92cfe909bb7035f`
- round_13_reproduction_evidence_kept：`reports/security-review/dast-triage-reproduction-62375946-r13.json` `38d572f049ed4d69cd23d809caddacd6985659967428ec9d020702eab612e046`

## 副作用・禁止事項

- admin_api_token：triage用に1回ログインし POST /api/auth/logout（204）で失効（以後 /api/auth/me 401）。DAST DB に当該診断用管理者のログイン・ログアウト監査記録が追加された（BUYER系の状態固定baseline対象外）
- requests_made：ADMIN-API 参照系 GET のみ（ログイン・ログアウトの POST を除く）
- relay_8081_8082_used：False
- containers_or_networks_stopped：False
- dast_input_state_changed：False
- temporary_files：%TEMP%\mc_r16_*.py・mc_r16_obs.json（リポジトリ外）
- scanner_rule_check_container：docker run --rm --network none（終了時自動削除）
- 禁止事項：modified_requirements=False、modified_code=False、modified_tests=False、modified_app_directory=False、modified_scan=False、modified_private_inputs=False、modified_verification=False、bulk_ignore=False、secrets_recorded=False、containers_stopped=False

## 結論

round 16 raw（391ab0b8…）の唯一のHIGH 62375946…（Path Traversal, ADMIN-API GET /api/admin/skus sku）を現行DAST環境で独立に再現し、元ペイロード・ZAP比較値・長さ境界・走査24変種・陽性対照により誤検知（FR-040 SKU 32文字上限による400が応答差の原因）と判定。MEDIUM HTTP Only Site 2件はENV-01のHTTP許容による既知構成で非阻害。SQLi 0件。実不具合なし。verification.json に scan キーがない前提問題（SEC-DAST-TRIAGE-PROC-02）は Integration の verify 再実行で解消後に validate-triage を再実行すること。正式な統合Validator・Quality/Security/Traceability・Gateは別途必要。
