# 実験測定結果 SDD-MC-20261217-001

- 試験範囲: FUNCTIONAL_STATIC_20261215 / EXPERIMENT_EXECUTION_TARGETS
- 全計画PASS率: 65.51%
- 実施対象PASS率: 100.0%
- 全計画／実施対象／対象外: 287 / 188 / 99
- 対象外は未検証。全NFR達成／本番受入を意味しない。

- Run状態: COMPLETE
- 設計開始→最後の結合試験終了（秒）: 55847.406631
- 結合試験の終了状態: PASS
- 手戻り総数: 9
- 分岐網羅率: 94.53 / MEASURED
- 受入テスト合格率: None / NOT_YET_IMPORTED
- トークン数: VSCodeで取得（未入力を0とみなさない）

## 工程別（待機・同一工程内の修正を含む。子活動は二重加算しない）

- REQUIREMENTS: None 秒 / 0 visits / NOT_ENTERED
- ARCHITECTURE: 11826.278187 秒 / 5 visits / MEASURED
- ADDR: None 秒 / 0 visits / EXCLUDED_BY_PROFILE
- IMPLEMENTATION: 9748.979002 秒 / 6 visits / MEASURED
- UNIT_TEST: 8020.863273 秒 / 5 visits / MEASURED
- INTEGRATION_TEST: 25046.87591 秒 / 6 visits / MEASURED
- FULL: 2216.718873 秒 / 2 visits / MEASURED

## 設計開始→最後の結合試験終了の区間内だけの工程時間

- REQUIREMENTS: None 秒 / NOT_ENTERED
- ARCHITECTURE: 11826.278187 秒 / MEASURED
- ADDR: None 秒 / EXCLUDED_BY_PROFILE
- IMPLEMENTATION: 9748.979002 秒 / MEASURED
- UNIT_TEST: 8020.863273 秒 / MEASURED
- INTEGRATION_TEST: 25046.87591 秒 / MEASURED
- FULL: 1200.318115 秒 / MEASURED

## 子活動（親工程へ加算しない）

- UNIT_TEST_EXECUTION: 326.183354 秒 / 9 visits
- architecture-assurance: 4302.80675 秒 / 8 visits
- full-assurance: 2170.267198 秒 / 2 visits
- implementation-assurance: 2959.073286 秒 / 6 visits
- integration-test-assurance: 2174.62807 秒 / 3 visits
- unit-test-assurance: 1573.456473 秒 / 3 visits

## 手戻り：実際に戻した工程別

- FULL → INTEGRATION_TEST: 1
- IMPLEMENTATION → ARCHITECTURE: 2
- INTEGRATION_TEST → ARCHITECTURE: 2
- INTEGRATION_TEST → IMPLEMENTATION: 1
- INTEGRATION_TEST → UNIT_TEST: 1
- UNIT_TEST → IMPLEMENTATION: 2

## 注意

nullは未取得・未確認・非該当。0や100%に補完しない。
計測は開発Gateや品質合格を代替しない。
