# 設計引継ぎ記録（Requirements → Architecture）：MiniCommerce

| 項目 | 内容 |
| --- | --- |
| run_id | SDD-MC-20261217-001 |
| workflow_profile | SPEC_DRIVEN_DESIGN |
| 作成 | Requirements Agent（2026-12-17） |
| 位置付け | 要求の業務条件・結果は要件正本で確定済みで、実現方式の選定を設計へ委ねる事項の一覧。要求の未決（ASM-REQ-xx。[input-mapping.md](input-mapping.md) 5章）とは区別する。DH-xx は本記録の行IDであり、設計ID（DES/CMP/DF/SEQ/IF/EC/TASK）ではない。設計ID・方式は Architecture が各設計正本で決める |
| 試験実施範囲 | `docs/requirements/test-execution-scope.json`（scope_id FUNCTIONAL_STATIC_20261215） |

## 1. 引継ぎ一覧

| ID | 設計で決める事項 | 根拠要件ID（確定済みの条件） | 出典 | 守るべき制約（変更不可） | 参考：関連する設計テンプレート |
| --- | --- | --- | --- | --- | --- |
| DH-01 | 決済要求（IFR-001）の連携方式と、模擬決済を実決済へ差し替え可能にする境界 | IFR-001（方式「設計で決定」）、FR-031、NFR-PF-02、NFR-PF-17、XCN-01〜XCN-03、IF-01-TRG-01、IF-01-DAT-01〜08 | external_interface_requirements.md 4章・5.1、provided-project-constraints.md 2.5 | 本システム内の MOCK、外部ネットワーク非接続、模擬は1秒以内に応答、応答待ち最大10秒・自動再送なし、approve/decline（既定 approve）、承認時 MOCK-＋英数字16桁、否認・連携エラー時も決済記録を登録し注文は注文受付のまま、承認の決済記録は1注文1件まで | interface-contract、component-design、sequence-diagrams |
| DH-02 | コード値（CD-01〜CD-08）の値 | DR-001、DR-008、DR-010、DR-013、DR-015、CD-01〜CD-08（コード値「設計で決定」） | data_requirements.md 4章、provided-project-constraints.md 2.1・2.2.2・2.3.1（buyer/admin、approved/declined 等） | 表示名・意味・有効区分は要件どおり。画面にはコード値を表示しない（UI-27） | data-model |
| DH-03 | 決済記録・注文状態履歴・監査ログの1件ごとの識別方法 | DR-013、DR-014、DR-015（識別子「設計で決定」） | data_requirements.md 3.13〜3.15 | 利用者が指定する識別子は持たない。登録後は変更しない | data-model |
| DH-04 | Web API の契約（エンドポイント、要求・応答の項目、APIエラーコードと context、ステータスコード、ページング表現、相関ID） | FR-001〜FR-004、FR-010〜FR-012、FR-020〜FR-025、FR-030〜FR-034、FR-040〜FR-045（24操作）、CMN-13〜CMN-18、CMN-34、CMN-35、ERR-01〜ERR-08、MSG-04、MSG-05、NFR-EN-04、NFR-SC-08、NFR-SC-10、NFR-PF-08、UC-001〜UC-013 の AC | functional_requirements.md 4〜7章・10章、provided-project-constraints.md 2.1・2.2.1 | REST/JSON（UTF-8）、/api・/api/admin、X-Request-ID の引継ぎ・生成、ISO 8601（+09:00）、エラー応答形式（details 全項目列挙・内部情報なし）、page と 1ページ件数（FR-011・FR-032・FR-041 は20、FR-040 は50）、FR-010 は全件配列、Bearer 認証・24時間、認証不要は FR-001・FR-002・FR-010〜FR-012、判定順 401→403→400→404→409、201/204/200 の区別。他の購入者の注文は対象なしと同じ応答（PRM-01）。要件の振る舞い・AC を変えない | interface-contract、error-handling |
| DH-05 | 画面の配置・UI部品・デザイン、テンプレートの構成 | SCR-001〜SCR-010、SCR-101〜SCR-103、SCR-901、UI-01〜UI-44、NFR-US-01〜NFR-US-10 | ui_report_requirements.md 1.3・2〜5章 | 画面の項目・操作・遷移・メッセージは要件どおり。UI-44 の検証用途表示を全画面に常時表示。外部サイト（CDN・Webフォント）に依存しない（UI-35、NFR-EN-05）。PC・1280px 以上、Chrome/Edge 最新 | component-design、system-architecture |
| DH-06 | データの物理設計・トランザクション境界・同時実行制御・二重送信防止の実現方式 | DR-001〜DR-015、REL-01〜REL-18、UPD-01〜UPD-33、REF-01〜REF-29、CMN-19〜CMN-23、CMN-26、NFR-PF-07、NFR-EN-02 | data_requirements.md 2〜9章、functional_requirements.md 7.4・8章、provided-project-constraints.md 2.2.1・2.3.2 | PostgreSQL 16。FR-030・FR-031・FR-034・FR-045・FR-043・FR-044・FR-060 は全成功か無変更（例外：FR-031 否認・連携エラーの決済記録、FR-002 失敗・FR-060 失敗の監査ログ）。在庫数量は0未満にならない、同一カートの注文は1件、承認の決済記録は1注文1件、逐次実行と同じ結果 | data-model、sequence-diagrams、non-functional-design |
| DH-07 | 認証・ログイン状態・パスワード保存・CSRF/XSS 対策・認可判定の実現方式 | FR-002、FR-003、CMN-01〜CMN-12、PRM-01、NFR-SC-01、NFR-SC-03〜NFR-SC-05、NFR-SC-08、NFR-SC-09、NFR-SC-18、NFR-SC-19、VUL-01〜VUL-13 | functional_requirements.md 5章・7.1〜7.2、non_functional_requirements.md 8章、provided-project-constraints.md 2.3.1 | 画面は無操作30分で切断・Cookie HttpOnly（本番は Secure）、API は 128ビット以上相当・24時間・ログアウトで無効・多重ログイン可、ソルト付き一方向ハッシュ、アカウントロックなし（OOS-11）、全 API・全画面でサーバー側の利用者区分・所有者判定。【repair cycle 1】他サイトからの要求の対策（NFR-SC-05・VUL-06）は、ログイン後の画面からの全更新操作に加えログイン前の会員登録（SCR-003）・ログイン（SCR-004）を含む画面の全フォーム送信が対象、Bearer ヘッダーで認証する Web API は対象外（ASM-REQ-13。NFR-EN-09 のフレームワーク標準の CSRF 保護の全 POST フォームへの適用を想定し、方式は設計で確定）。登録済みメールアドレスの判明・試行回数制限なし・MFA なしの残存リスクは受容済み（ASM-REQ-12、NFR-SC-14）で、レート制限・ロック等を設計で追加しない | component-design、non-functional-design |
| DH-08 | ログ（アプリケーション・エラー・アクセス・外部連携・ジョブ）と監査ログの出力方式 | NFR-OM-01〜NFR-OM-03、NFR-SC-06、LOG-01〜LOG-07、CMN-24、CMN-25、DR-015 | non_functional_requirements.md 6.3・8章、provided-project-constraints.md 2.2.2 | JSON Lines・UTF-8、必須項目（timestamp・level・request_id・method・path・status・user_id・duration_ms）、禁止項目（パスワード・トークン・メールアドレス・氏名・住所・電話番号）は出力しない、要求先に検索条件を含めない、監査ログはDBへ別記録 | error-handling、non-functional-design |
| DH-09 | 初期データ一括投入の定義ファイル形式・実行手段 | FR-060、UC-013、NFR-OM-04、NFR-MG-01〜NFR-MG-08、INI-01〜INI-08、UPD-02〜UPD-07、UPD-10、UPD-33、DCN-06〜DCN-08 | functional_requirements.md 6.26、data_requirements.md 10章、provided-project-constraints.md 2.4（Seed） | 違反が1件でもあれば何も投入しない、--reset は監査ログ以外を削除（検証環境のみ）、成功・失敗とも監査ログ1件、終了コード成功0／失敗0以外、業務キーで参照・識別子はシステム付与、画面・API から起動させない | interface-contract、implementation-task-list |
| DH-10 | アプリケーションの構成（単一 Django プロジェクト内の分割）と性能目標を満たす構成 | NFR-EN-01、NFR-EN-09、NFR-PF-01〜NFR-PF-17、NFR-PF-17（決済差替え）、FR-026（画面と API で同一の業務ルール） | non_functional_requirements.md 5章・10章、Steering 3章・5章 | Python 3.12・Django 5.2 LTS・DRF 3.15 以上、画面は Django テンプレート（SPA・フロントビルドなし）、業務ルールを画面側に重複実装しない | system-architecture、technology-stack、component-design |
| DH-11 | 実行環境の構成（Compose サービス、環境変数・秘密情報の受け渡し） | NFR-EN-03、NFR-EN-05、NFR-OM-05、NFR-SC-07、NFR-SC-02 | non_functional_requirements.md 10章、provided-project-constraints.md 2.3.1・2.4 | Docker Compose（app・db）、コマンド1回で全サービス起動、外部インターネット非依存（取得時を除く）、.env はリポジトリに含めず .env.example は実値なし、検証環境は HTTP 可 | system-architecture、technology-stack |
| DH-12 | 試験戦略（実施対象／対象外の扱い、DAST の対象割当て） | test-execution-scope.json の全 FR/NFR、NFR-SC-29、NFR-OM-06、NFR-EN-11 | docs/requirements/test-execution-scope.json、reports/requirements/dynamic-security-targets.json、provided-project-constraints.md 2.4 | 全要件のケース設計を維持し、性能・耐久・負荷・運用系の実測は EXCLUDED。実施対象は run_scoped_tests.py の明示ノードで実行。ruff 指摘0件。全14画面・24 API 操作を診断対象とする | test-strategy |
| DH-13 | 保存期間経過データの削除（年1回・手動）の実現手段 | RET-01〜RET-15、UPD-19、UPD-30、UPD-32、DEL-02〜DEL-04、DCN-03、NFR-OM-19 | data_requirements.md 7章・9.1 | 自動削除機能は持たない（NFR 1.2）。対応する FR はない（運用手順）。ASM-REQ-06 の起算日を維持 | non-functional-design |

## 2. 設計へ委ねない事項（要件側で確定・変更不可）

- FR 母集団26件（expected-fr.txt）、権限（機能要件5章）、状態遷移（8章）、金額計算規則（CMN-30〜CMN-32、BR-06〜BR-09）、数量上限10・低在庫5・ページ件数20/50、UC 詳細の AC と Pass/Fail。
- 本比較実験の利用範囲（BCN-02：実金銭取引・実出荷なし、UI-44）。
- 要求の不明点が見つかった場合は REQUIREMENT_ERROR として親へ返す（設計で補完しない）。
