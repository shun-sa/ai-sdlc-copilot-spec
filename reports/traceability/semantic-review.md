# Traceability Semantic Review（助言。機械結果は上書きしない）

- run_id: SDD-MC-20261217-001
- workflow_profile: SPEC_DRIVEN_DESIGN
- audit_scope: FULL（最終。独立再監査）
- input_packet: reports/assurance-inputs/SDD-MC-20261217-001/FULL/revisions/134d2d9076083c16f48d395d38ec72b211aa10fd58e758f1844769aa6226c0de.json（sha256 19bfe21c7e82371e892adfd502dff6017bbeebd89eef54902575e93923037fab）。監査開始時と終了時でhashは同一。current-FULL.json もこのrevisionを指す。trace_check C01 の packet 照合は4回とも合格（全390ファイルのhashが一致）。
- design_manifest_sha256: 688fd75659b0296722e131f1d9209570ccc9b9e85fa0e1eb959cbb13ccdd03ce
- design-gate: reports/architecture/design-gate.json（sha256 1dc83b78c102fa57bda3c705979acb5750b2420daac90168520b6ae1ec367e2b、status PASS、phase ARCHITECTURE、上記manifestに束縛）。C01 の validate_gate と validate_design はどちらも不合格0件。
- execution_scope: docs/requirements/test-execution-scope.json（scope_id FUNCTIONAL_STATIC_20261215、sha256 5a020e05503ebd75e96c6a592919ba95ce61e12a97e0e486421b91dfab302119、completion_basis EXPERIMENT_EXECUTION_TARGETS）
- 実行環境: Runner Python（.venv\Scripts\python.exe）、trace_check.py sha256 757f4b8cd5b930773a7a4d48cc129e336bb58be1e2b1d7f231d2117ee5d5f019。--commits は指定していない（指示どおり。C08 は範囲未指定のため実施していない。FULL では WARN 区分）。
- 正本・Source・試験・期待値・JUnit・app/ 配下は変更していない。書込みは reports/traceability/ 配下の派生物と本書だけである。app/ 配下に監査開始後の更新ファイルはない。
- 本書は助言である。機械判定は reports/traceability/validation-result.json と traceability-report.json を正とし、本書で上書きしない。
- 前版の本書（audit_scope INTEGRATION_TEST、TR-IT-001〜003）は本書で置き換える。各指摘の現状は第5節に記す。

## 1. 機械実行の記録（コマンドと終了コード）

| # | コマンド | 終了コード | 結果 |
| ---: | --- | ---: | --- |
| 1 | `.venv\Scripts\python.exe .github\skills\traceability-audit\scripts\trace_check.py --scope FULL`（生成） | 0 | PASS（不合格0件・警告0件） |
| 2 | 同 `--no-write`（1回目） | 0 | PASS（不合格0件・警告0件） |
| 3 | 同 `--no-write`（2回目） | 0 | PASS（不合格0件・警告0件） |
| 4 | 同 `--no-write`（3回目） | 0 | PASS（不合格0件・警告0件） |

- no-write 3回とも validation-result.json の sha256 は cae67b6d20d1b9c2029ee629050aee08a3999d1ca4a52e6428f7659ef8c590fd で同一だった。生成結果とno-writeの再生成結果は一致した（C11 合格）。非決定的な結果の再発はない。
- 生成物の sha256:
  - traceability-report.json: ba11b7ca4d8734e5a55cf46d9eacfcfeaa9e5d241a0e27b997f9c6ed60aecad1（validation-result の report_sha256 と一致）
  - traceability-report.md: 5e6aa947049285f6fac01f8ab53338db4624083a5b7f068ae663cb0b14c36194
  - trace-map.json: 4106ccb51183bfb095c0cafe8b475f953ee5f2823fee0d5bb8b187947e779496
  - requirements-traceability-check.csv: e91095502ea47229abeb915dc5d3d010ffa5bd814ec5053477e93934a386e3df
  - requirements-traceability-check.md: 03c396ee10e0514dc0443243357d47b633126db0e411eb30cbf69f1df34b39fd
  - requirements-traceability-matrix.csv: 420a858bfddba183a895fd5fff0ad58f4ddadef98110d254f12fae7036e93157
  - requirements-traceability-matrix.md: 9aa1b5f8d31447ead0ef842080d0e6ea002a77e9ba88350b316a4441a80c3d37
  - design-index.csv: d9847b06bf32d72a1a79bcc436a517bfa073d5e516acf0c690942e428be22d8b
  - design-index.md: 5cbbb0a68fe9eaf4abe199d82dc8c2705be2863cd1322c9c2f11734ec9bab849
- 監査開始前の reports/traceability/ の Report は audit_scope INTEGRATION_TEST の結果（03:19 生成）だった。reports/loop-control/checks/full-traceability.json（01:53、FAIL）は前回FULLの記録である。どちらも本監査の判定には使っていない。checks/ 配下の記録は親の責務のため、本監査では更新していない。

## 2. Coverage（機械結果）

| 項目 | 件数 | 率 |
| --- | ---: | ---: |
| expected_fr_to_implementation（C12） | 26/26 | 100.0%（到達不能 0件、excluded_fr 0件） |
| requirement_to_design | 184/184 | 100.0% |
| requirement_to_implementation | 184/184 | 100.0% |
| requirement_to_unit_test | 68/184 | 37.0% |
| requirement_to_integration_test | 142/184 | 77.2% |
| requirement_to_addr | 0/0 | EXCLUDED_BY_PROFILE |

- 定義ID: 要件184・AC240・設計121・TASK19。
- 注釈: code は 116/116ファイル（注釈行497・定義単位の注釈332）、unit_test は 17/17（299・265）、integration_test は 17/17（256・169）。
- issues 0件、workflow_unresolved 0件。excluded_checks の C02/C03/C09 は EXCLUDED_BY_PROFILE。C01（設計Gate・baseline・packet・execution_scope・DAST束縛）、C04、C05/C06、C07、C10、C11、C12 はいずれも不合格0件。
- 固定FR（C12）: expected-fr.txt（sha256 eb41aa56…）は FR 26件をすべて対象とし、EXCLUDE 行は0件。26件すべてでコード到達と逆引きの両方が成立した。要件確認表でも FR 26行はすべて「合格・充足」で、単体または結合の実行版が記録されている。
- 試験到達（C10、require_test_for = FR/NFR/SEC）: 対象の FR 26件・NFR 157件はすべてテスト注釈または結合計画ケースへ到達した。結合計画287ケースはすべて related_adr が null で、related_design_ids には実在する設計IDの空でない配列が入っている。
- 要件確認表（184行）の内訳:
  - 合格・充足: 74行（FR 26、IFR 1、NFR 33、SCR 14）
  - 実施対象外・本実験では未検証: NFR 51行（EXCLUDED。失敗とは扱わない。ケース設計とトレースは保持されている）
  - 未実行あり・未確認: NFR 29行（TR-FULL-004。表示上の限界）
  - 合否「－」・未確認: NFR-EN-11、NFR-SC-29（TR-FULL-004）
  - テストなし・未確認: DR 15行、UC 13行（C10 の対象外prefix。TR-FULL-005）

## 3. 実JUnit・実行版の束縛

| role | round | JUnit sha256（trace-execution の記録値＝実物） | scoped-execution sha256（一致） | trace-execution sha256 | 確認した版 | 実行集計（Runner出力をそのまま参照） |
| --- | ---: | --- | --- | --- | --- | --- |
| unit_test | 9（2026-12-17T18:10:44Z 完了） | 3b38ec49cfc9baf2e58ad22418552fec88e2016e117eade97d1c1d43351b468c | e61180dedffa305112fd7d74c0e921dec49f93609f96db2148d254fe47c19f16 | d1db97264138134e96d4a49dfeef0cc0494b142d0812c8dcdf92f2ed86ebdd89 | WORKTREE:fc97e176… | 計画237件／実施対象234件（PASS 234）／除外3件。実施対象PASS率 100.0%、全計画PASS率 98.73% |
| integration_test | 18（2026-12-17T17:59:29Z 完了） | 43b1f54be08db67ca5769bc9aadcb3d7b748c6f6d87a3a52ee305cacbaa30f10 | b9f5c626844dd8bbe15ce0d347047ed33339c7d11e9bfcc194b37eee28b01d0e | 64bc48d839466d12c76afe249c743867292b7efbf97105e717f93a7110c06259 | WORKTREE:6da5c5b8… | 計画287件／実施対象188件（PASS 188）／除外99件。実施対象PASS率 100.0%、全計画PASS率 65.51%（FAIL/ERROR/BLOCKED/SKIPPED/NOT_RUN は0件） |

- 両roleとも、execution_matches（input_fingerprint・test_foundation receipt・JUnit hash）が真だった。要件確認表のどの行にも「実行版未記録／再確認」は現れない。
- DAST: verification.json（sha256 163c6639a20999e545d9ebae7d49c0322f9795b5b77e12914d8872f59bf04b05）の内容は次のとおり。
  - status PASS、result_source REUSED_VERIFIED、diagnosis_executed false、execution_round 18、errors []、case_ids IT-170〜IT-176。
  - verified_at は 2026-12-17T17:58:18Z で、本監査時点から24時間以内である。
  - trace_check C01 は input_state の照合を含め、4回とも合格した。

## 4. 未解決事項の投影

- retry-ledger.json（sha256 46a59c7182cd8ec77aacbfb2d4a532518c48b47af15bf4a5fa6c0882ab114a4a）に state=UNRESOLVED の項目はない。このため workflow_unresolved は [] で、要件確認表に「未解決あり」の行もない。投影は正しい。
- UNRESOLVED-9576300a217315ed（origin FULL、ENVIRONMENT_ERROR、dast_deployment_fingerprint_nondeterministic、requirement_reference NFR-SC-29、cycle 0）は state=OPEN で、UNRESOLVED の投影対象ではない。
  - このissueで記録されたエラーは次の3件である: [C01] EXECUTION_SCOPE_INVALID、[C11] traceability-report.json、[C11] traceability-report.md。今回の生成とno-write（計4回）では、3件とも再発しなかった。
  - NFR-SC-29 の行は「合否 －」と表示されるが、これは TR-FULL-004 の表示上の限界による。対応する IT-176 は PASS である。
  - 本監査の結果は、このissueを解決と判定する根拠になる。ledger の状態変更は親の責務であり、本監査では行っていない。

## 5. 前回指摘（FULL）の現状

| 前回ID | 現状 | 根拠 |
| --- | --- | --- |
| TR-FULL-001（DASTデプロイ指紋の非決定によるC01誤検知） | **解消（再発なし）** | 生成1回とno-write 3回で C01 がすべて合格し、exit 0 だった。docker inspect の Mounts を独立に各10回採取した結果、mc-dast-restorer（mount 1）・relay（1）・app（0）・db（1）はいずれもhashが1種類（10/10）だった。共通Runner側の潜在原因は残る（TR-FULL-006）。 |
| TR-FULL-002（C11 report.json/.md の不一致。TR-FULL-001 に従属） | **解消** | 生成結果とno-writeの再生成結果が一致し、validation-result の hash は3回とも同一だった。 |
| TR-FULL-003（単体の実行版が現行入力に未束縛） | **解消** | 単体 round 9 の trace-execution が現行の JUnit・scoped-execution・input_fingerprint と一致した（第3節）。 |

## 6. 指摘（いずれも非ブロッキング）

### TR-FULL-004 [ADVISORY / 表示上の限界 / route: 親 → Traceabilityツール保守（任意）]
- location: reports/traceability/requirements-traceability-check.(csv|md)
- 31行が「未確認」と表示されるが、命令型ケースは実行済みで PASS である。
  - 29行は「未実行あり（未実行・スキップ 1件）」と表示される。対象は NFR-AV-01、EN-01/02/03/04/05/07/08/09/12、LG-01/04/05、MG-01、OM-06/17/19、PF-16/17、SC-01/06/07/08/11/15/16/23/25/26。
    - 注釈先は app/tests/integration/static_checks.py の check_nfr_* 関数である。実行は命令型ケース IT-141〜IT-169（JUnit 上は scope_checks::IT-nnn）で行われるため、表は関数名とJUnitを照合できない。
  - 2行は「合否 －」と表示される。NFR-EN-11（IT-150、静的検査 PASS）と NFR-SC-29（IT-176、scope_dast PASS）で、関数単位の注釈がない。
- 実際の記録: scoped-execution の case_results では、IT-141〜IT-169 の29件と IT-150・IT-176 がすべて PASS（executed true）である。NFR-SC-16 は IT-004・IT-279（FUNCTIONAL）と単体テストでも PASS している。
- 試験・コードの修正は不要である。plan の case_id と JUnit の scope_checks/scope_dast を照合するよう表示を改善するかは任意。

### TR-FULL-005 [INFO]
- DR 15件と UC 13件には、テストへの直接注釈も結合計画ケースもない。これらは C10 の require_test_for（FR/NFR/SEC）の対象外であり、要件→設計・要件→コードの到達はある（184/184）。
- SCR 14件は、テスト注釈により「合格・充足」である。
- NFR 51件は実施対象外（EXCLUDED。本実験では未検証）である。ケース設計と参照の網羅は C10 で確認済みである。完了は EXPERIMENT_EXECUTION_TARGETS の範囲内での完了であり、全NFRの達成を意味しない。

### TR-FULL-006 [ADVISORY / 潜在欠陥 / route: 親 → 共通Runner保守（TOOL/INFRASTRUCTURE）]
- check: C01（DAST input_state の照合）
- classification: TOOL_NONDETERMINISM_LATENT
- location: .github/dynamic_security.py:295（inspect_deployment、sha256 c3bcb5acd7fc72334e9b7255ad9a55fa942ba14fd2734bff9701755d4b04daee）
- 事実: `objhash(r.get('Mounts', []))` は、今も Mounts を整列せずにhash化している。
- 今回再発しなかった理由: Integration Adapter が各DASTコンテナの mount を1個以下にまとめているため、並び順が1通りに決まる。
- 再発条件: いずれかのDASTコンテナに2つ以上の mount を追加すると、同じ誤検知（C01 → C11 の従属FAIL）が起こり得る。
- 推奨: 親の判断で、Mounts を Destination 等で整列してからhash化するよう保守することを検討する。保守した場合は動的証跡の input_state が変わるため、INTEGRATION_TEST の動的証跡の検証とトレースの再実行が必要になる。本監査の機械判定には影響しない。

## 7. 結論

- 機械判定は **PASS** である。生成とno-write 3回はいずれも exit 0 で、結果のhashは同一だった。
- 固定FR 26件はすべて C12 を充足した。対象要件の試験到達、実JUnitと実行版の束縛（単体 round 9・結合 round 18）、設計Gate、未解決事項の投影は、いずれも整合している。
- 前回指摘の TR-FULL-001・002・003 はすべて解消した。UNRESOLVED-9576300a217315ed（OPEN）を解決と判定できる根拠がそろっている。状態の更新は親が行う。
- ブロッキング指摘はない。残る指摘は助言2件（TR-FULL-004、TR-FULL-006）と情報1件（TR-FULL-005）である。
- ID到達はコードや Assertion の意味的な正しさを保証しない。意味の確認は Quality/Security が独立に行う。
