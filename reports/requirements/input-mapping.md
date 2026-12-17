# 入力対応記録（Requirements）：MiniCommerce

| 項目 | 内容 |
| --- | --- |
| run_id | SDD-MC-20261217-001 |
| workflow_profile | SPEC_DRIVEN_DESIGN（condition_id=SDD） |
| phase | REQUIREMENTS |
| 作成 | Requirements Agent（2026-12-17）。本記録はAgentの作業記録であり、人レビュー・承認の記録ではない |
| 起動指示 | 「仕様書を入れたにすぎないので、requirement工程を実施して不足ファイルを作成してください。人のレビューは実施しないため要件等で確認が必要な項目はそちらで仮決めして進めてください。」（SDLC Orchestrator経由のユーザー指示） |
| 試験実施範囲 | `docs/requirements/test-execution-scope.json`（scope_id FUNCTIONAL_STATIC_20261215。FR/NFRの出典hashのみ再生成、対象／対象外の判定は不変） |
| 関連記録 | 設計引継ぎ：[design-handoff.md](design-handoff.md)／Agent自己確認：[self-check.md](self-check.md)／返却：[producer-result.json](producer-result.json)／診断対象：[dynamic-security-targets.json](dynamic-security-targets.json) |
| 修正履歴 | repair cycle 1（2026-12-17、UNRESOLVED-84e01f1362404bbb）：独立 Quality Review QR-REQ-001（MEDIUM）・QR-REQ-002（LOW）、Security Review SR-REQ-001（LOW）・SR-REQ-002（LOW）に対応（R-08・R-09、ASM-REQ-12・ASM-REQ-13）。repair cycle 2（2026-12-17）：Quality Review QR-REQ-003（LOW、producer-result.json の文字化けを UTF-8 で再記入）・QR-REQ-004（LOW、NFR v1.6 14章に NOQ-08・NOQ-09 を登録し冒頭を整合）に対応（R-10・R-11） |

## 1. 処理区分と分類の凡例

- 処理：再配置／既存参照／重複整理／設計引継ぎ／対象外／未決／矛盾（SKILL 1章）。
- RESOLVED：客観的な出典で解決（R-xx）。ASSUMPTION：人レビュー未実施のため根拠付きで仮決め（ASM-REQ-xx）。BLOCKED：なし。
- 設計引継ぎ（DH-xx）は要求の未決ではなく、業務条件が確定済みで実現方式を設計へ委ねる事項。詳細は [design-handoff.md](design-handoff.md)。
- 各文書の版は入力時→出力時で記す。数値・権限・Scope・既存IDは変更していない。AC は repair cycle 1 で AC-UC-002-003 Then (b) に管理者の氏名表示の判定を1項目加えた（ASM-REQ-10 の反映。AC ID・Given・When・Pass/Fail 規則は不変）。

## 2. 入力→出力の対応

| 入力Path・版・箇所 | 入力IDまたは要点 | 出力Path・章・ID | 処理 | 根拠・理由 |
| --- | --- | --- | --- | --- |
| 起動指示（親委譲、run SDD-MC-20261217-001） | Requirements工程の実施、不足ファイルの作成、人レビューなし・確認事項は仮決め | reports/requirements/（本記録、design-handoff.md、self-check.md、producer-result.json、dynamic-security-targets.json）、各文書の未決事項欄（ASM-REQ-01〜09）、ui_report_requirements.md UI-06（ASM-REQ-10） | 既存参照 | 要件正本は準備済みのため再作成せず、SKILL必須の作業記録・引継ぎ・検証結果を追加。仮決めは内容・理由・影響・本来の確認先を記録し、状態は「確認中」とした（解決済にしない） |
| 修正委譲（親、repair cycle 1） | reports/quality-review/quality-review-report.md QR-REQ-001・QR-REQ-002、reports/security-review/security-review-report.md SR-REQ-001・SR-REQ-002 | use-cases/UC-002.md v1.4、data_requirements.md v1.5、non_functional_requirements.md v1.5、本記録、self-check.md、design-handoff.md DH-07、test-execution-scope.json・dynamic-security-targets.json の再生成 | 矛盾／既存参照 | R-08・R-09、ASM-REQ-12・ASM-REQ-13。新機能・要件IDの追加なし |
| docs/requirements/business_requirements.md v1.2 1章 | 目的・読み手・適用範囲・本比較実験の利用範囲（BCN-02） | business_requirements.md v1.3 1章（変更なし）、Steering 2.1、requirements.md 冒頭 | 既存参照 | 背景・目的・対象者・Scopeは独断で変更しない |
| business_requirements.md v1.2 2〜4章 | CUR-01〜CUR-04、OBJ-01〜OBJ-06、ISS-01〜ISS-07 | 同 v1.3（変更なし）、use-case-user-story-index.md 3章の価値・目的 | 既存参照 | US の価値・目的が OBJ/ISS の数値（12件/月、6件/月 等）と一致することを確認 |
| business_requirements.md v1.2 5.1 | BP-01〜BP-12 | functional_requirements.md 2.1・4章、UC-001〜UC-013。BP-11・BP-12 は対象外 | 既存参照 | BP-11（入荷・在庫補充）・BP-12（返品・返金）はシステム化対象外（5.1 の区分） |
| business_requirements.md v1.2 5.2 | BEX-01〜BEX-17 | functional_requirements.md 2.3 OOS-01〜OOS-16、FCN-04（BEX-17）、Steering 7章 | 重複整理 | 業務の対象外（BEX）と機能の対象外（OOS）は同一事項の別視点。BEX-01〜16 は OOS-01〜16 に1対1、BEX-17 は FCN-04・BCN-04。正本は機能要件2.3 |
| business_requirements.md v1.2 5.3・6章 | BCH-01〜BCH-09、EFF-01〜EFF-06（KPI） | 同 v1.3（変更なし） | 既存参照 | 期待効果の測定は稼働後の業務評価であり、本比較実験の試験対象ではない（EXCLUDED と区別し、要件は保持） |
| business_requirements.md v1.2 7章 | BR-01〜BR-19 | functional_requirements.md 6章・7章（CMN-29〜CMN-32 等）、UC詳細のBR-UC-xxx・AC | 既存参照 | 参照される BR ID はすべて実在（self-check SC-05） |
| business_requirements.md v1.2 8章 | STK-01〜STK-08、SRQ-01〜SRQ-14 | use-case-user-story-index.md 2章 ACT-001〜ACT-005、3章 US-001〜US-020。SRQ-10〜SRQ-14 は対象外 | 既存参照 | SRQ-10〜14 は【不採用】（対応する対象外は BEX-14・BEX-10・BEX-08・BEX-02・BEX-05）。STK-07（決済代行）・STK-08（配送業者）はシステムActorにしない |
| business_requirements.md v1.2 9章 | VOL-01〜VOL-11、USN-01〜USN-04、BH-01〜BH-06、SEA-01〜SEA-03 | non_functional_requirements.md 2章・5章（NFR-PF-01〜NFR-PF-17 の測定条件） | 既存参照 | 業務量は NFR の測定条件として保持。性能・負荷の実測は試験実施範囲で EXCLUDED（要件値は維持） |
| business_requirements.md v1.2 10章 | BCN-01〜BCN-09 | functional_requirements.md 11章 FCN、non_functional_requirements.md 13章 NCN、external_interface_requirements.md 8章 XCN、Steering 4章・6章 | 既存参照 | 制約は出典付きで各文書に保持済み |
| business_requirements.md v1.2 11章 | BOQ-01〜BOQ-04、BOQ-06、BOQ-07（BOQ-05 は欠番。再利用しない） | business_requirements.md v1.3 11章：BOQ-01→ASM-REQ-01、BOQ-02→ASM-REQ-07、BOQ-03→ASM-REQ-05、BOQ-04→ASM-REQ-08、BOQ-06→ASM-REQ-09、BOQ-07→ASM-REQ-04（状態「確認中」） | 未決 | 担当・期限は本来の確認先として保持。いずれも本リリースの範囲外の将来判断であり、本リリースの要件・ACに影響しない仮決めとした |
| docs/requirements/functional_requirements.md v1.2 1〜3章 | 適用範囲、ACT-001〜ACT-005、システム境界、OOS-01〜OOS-16 | 同 v1.3（変更なし）、use-case-user-story-index.md 2章、expected-fr.txt 注記 | 既存参照 | Actor 定義と UC 一覧の Actor は一致 |
| functional_requirements.md v1.2 4章 | FR-001〜FR-004、FR-010〜FR-012、FR-020〜FR-026、FR-030〜FR-034、FR-040〜FR-045、FR-060（26件、必須25・推奨1） | docs/requirements/expected-fr.txt（26件すべて実装対象、EXCLUDE 0件）、requirements.md 機能要件、test-execution-scope.json | 既存参照 | FR母集団を縮小しない。推奨（FR-004）も対象。対象外は FR ID を持たない OOS 系列 |
| functional_requirements.md v1.2 5章 | 権限表、PRM-01 | 同 v1.3（変更なし）、UC詳細のAC（権限エラー・対象なし） | 既存参照 | 権限は変更しない |
| functional_requirements.md v1.2 6章 | 各FRの事前条件・入力・処理・出力・事後条件・例外（E-001-01 等 116件）・検索・排他 | 同 v1.3（変更なし）。AC/Pass-Fail は UC-001〜UC-013 詳細が正本。API物理表現は DH-04 | 既存参照／設計引継ぎ | 観測可能な振る舞いは要件に確定済み。エンドポイント・APIエラーコード・context は設計で具体化（DH-04） |
| functional_requirements.md v1.2 7章 | CMN-01〜CMN-39 | 同 v1.3（変更なし）。CMN-19〜CMN-23（同時実行・二重送信）の実現方式は DH-06、CMN-09〜CMN-12（ログイン状態）は DH-07、CMN-24〜CMN-27（監査ログ・状態履歴）は DH-06・DH-08 | 設計引継ぎ | 結果条件は確定済み、排他・トークン等の方式は設計へ委ねる |
| functional_requirements.md v1.2 8〜10章 | ST-PO-01〜ST-PO-06、ST-CART-01〜02、バッチなし、ERR-01〜ERR-08、MSG-01〜MSG-07 | 同 v1.3（変更なし）、data_requirements.md CD-02・CD-04、DH-04（エラー表現） | 既存参照 | 状態遷移と UPD-11・UPD-20〜25 の整合を確認（2026-12-14 解消済みのカート生成条件を含む） |
| functional_requirements.md v1.2 11章 | FCN-01〜FCN-11 | 同 v1.3（変更なし）、Steering 6.1 | 既存参照 | 模擬決済・実出荷なし（BCN-02）を保持 |
| functional_requirements.md v1.2 12章 | FOQ-01（在庫補充の反映手段） | functional_requirements.md v1.3 12章 FOQ-01→ASM-REQ-04（確認中） | 未決 | 本リリースの実装に影響しないと原文に明記。補充機能を追加しない仮決め |
| docs/requirements/non_functional_requirements.md v1.3 1〜3章 | 適用範囲、比較実験の実施範囲、システム特性、記述規則 | non_functional_requirements.md v1.4（改訂履歴表の分断のみ修正）、test-execution-scope.json | 既存参照 | 実施範囲は既存 policy から再生成（判定内容は不変） |
| non_functional_requirements.md v1.3 4章 | NFR-AV-01〜NFR-AV-12（11件） | 同 v1.4（変更なし）、test-execution-scope.json（区分どおり） | 既存参照 | 本番運用の測定は ASM-REQ-02 の範囲で EXCLUDED、値は維持 |
| non_functional_requirements.md v1.3 5章 | NFR-PF-01〜NFR-PF-17 | 同 v1.4（変更なし）、DH-10（性能・差替え容易性を満たす構成） | 既存参照／設計引継ぎ | 実測は EXCLUDED、NFR-PF-07（同時実行の整合性）・NFR-PF-08（件数上限）等の機能的観点は実施対象（scope正本どおり） |
| non_functional_requirements.md v1.3 6章 | NFR-OM-01〜NFR-OM-19、MON-01〜MON-10、LOG-01〜LOG-07 | 同 v1.4（変更なし）、DH-08（ログ出力方式）、ASM-REQ-02（本番監視） | 設計引継ぎ | ログの必須項目・禁止項目は確定済み。監視は本番のみ（ENV-01 対象外） |
| non_functional_requirements.md v1.3 7章 | NFR-MG-01〜NFR-MG-08 | 同 v1.4（変更なし）、FR-060、data_requirements.md 10章、DH-09 | 既存参照 | 移行は初期データ一括投入のみ（DCN-04） |
| non_functional_requirements.md v1.3 8章 | NFR-SC-01〜NFR-SC-29、VUL-01〜VUL-13 | 同 v1.4（変更なし）→【repair cycle 1】v1.5：NFR-SC-14 根拠に残存リスクの受容（ASM-REQ-12、SR-REQ-001）、NFR-SC-13 根拠から参照。NFR-SC-05 要件内容・目標値・検証方法・根拠と VUL-06 に、ログイン前の会員登録（SCR-003）・ログイン（SCR-004）を他サイトからの要求の対策範囲に含め、Web API を対象外とする理由を明記（ASM-REQ-13、SR-REQ-002）。DH-07（認証・セッション・CSRF/XSS 等の方式）、reports/requirements/dynamic-security-targets.json（NFR-SC-29） | 設計引継ぎ／矛盾（範囲の不明確さの解消） | 診断対象は既存要件から共通Helperで生成（全14画面・24 API操作）。新機能・要件IDの追加なし |
| non_functional_requirements.md v1.3 9〜11章 | NFR-US-01〜NFR-US-10、NFR-EN-01〜NFR-EN-13、NFR-LG-01〜NFR-LG-10 | 同 v1.4（変更なし）、ui_report_requirements.md UI-39〜UI-43、Steering 3章（技術制約） | 既存参照 | 製品・版の指定（Python 3.12、Django 5.2 LTS、DRF 3.15以上、PostgreSQL 16、Docker Compose）は指定元付きで Steering に保持 |
| non_functional_requirements.md v1.3 12〜13章 | ENV-01・ENV-02、VDC-01〜VDC-06、DIF-01〜DIF-09、NCN-01〜NCN-10 | 同 v1.4（変更なし）、test-execution-scope.json | 既存参照 | VDC-01〜03 の大規模データを開始条件にしない（12.2 既存記載） |
| non_functional_requirements.md v1.3 14章 | NOQ-01〜NOQ-07 | non_functional_requirements.md v1.4 14章：NOQ-01〜04・NOQ-07→ASM-REQ-02、NOQ-05→ASM-REQ-01、NOQ-06→ASM-REQ-03（確認中）。v1.6 で NOQ-08→ASM-REQ-12、NOQ-09→ASM-REQ-13（確認中）を追加 | 未決 | 原文に NOQ-01〜07 は「本リリースの実装内容には影響しない」と明記。担当・期限を確認先として保持。NOQ-08・09 は実装範囲・試験範囲に影響するため仮決め内容で実装・試験する（repair cycle 2、R-11） |
| docs/requirements/data_requirements.md v1.3 2.1 | DR-001〜DR-015（意味・説明欄に関連FRの明記なし） | data_requirements.md v1.4 2.1 各行の「意味・説明」に「（関連FR：…）」を追記。【repair cycle 1（QR-REQ-002）】v1.5 で DR-006 の関連FRに FR-011（手順6・9）・FR-020・FR-026（手順1）を追記 | 再配置 | R-03・R-08。テンプレートの記入ガイド（2.1 の関連FR明記）に従い、機能要件6章の出力・データ更新と本書9.1 UPD・9.2 REF（REF-10）の記載から対応を特定（推測で埋めていない） |
| data_requirements.md v1.3 2.2・3章 | REL-01〜REL-18、D-01-01〜D-15-06、3.13〜3.15 の識別子「設計で決定」 | 同 v1.4（変更なし）、DH-03、DH-06 | 設計引継ぎ | 論理項目・値域は確定済み。物理設計・識別方法は設計で決定 |
| data_requirements.md v1.3 4章 | CD-01〜CD-08（コード値「設計で決定」） | 同 v1.4（変更なし）、DH-02 | 設計引継ぎ | 表示名・意味は確定済み。コード値は受領指定（buyer/admin 等）と整合させて設計で決定 |
| data_requirements.md v1.3 5〜9章 | DQ-xx、データ量、RET-xx、CLS-01〜CLS-04・PI-01〜PI-10、UPD-01〜UPD-33、DEL-01〜DEL-05、REF-01〜REF-29 | 同 v1.4（変更なし）、Steering 6.3、DH-06、DH-13 | 既存参照／設計引継ぎ | 更新・参照の条件は確定済み。保存期間経過データの手動削除手順の実現手段は設計・運用手順へ（DH-13） |
| data_requirements.md v1.3 10〜11章 | INI-01〜INI-08、DCN-01〜DCN-15 | 同 v1.4（変更なし）、DH-09 | 既存参照／設計引継ぎ | 定義ファイル形式は受領指定（seed/initial_data.json）を踏まえ設計で決定 |
| data_requirements.md v1.3 12章 | DOQ-01〜DOQ-03 | data_requirements.md v1.4 12章：DOQ-01・DOQ-02→ASM-REQ-05、DOQ-03→ASM-REQ-06（確認中） | 未決 | いずれも原文で本リリースの実装に影響しないと明記 |
| docs/requirements/external_interface_requirements.md v1.3 1〜3章 | 外部連携1件、EXT-01、OVW-01〜OVW-04 | 同 v1.4（変更なし）、Steering 6.1 | 既存参照 | 外部ネットワークに接続しない模擬機能 |
| external_interface_requirements.md v1.3 4章 | IFR-001（連携目的に「関連FR: FR-031」記載済み、方式「設計で決定」） | 同 v1.4（変更なし）、DH-01 | 設計引継ぎ | 関連FRは既存欄に明記済み（追記不要）。方式のみ設計へ |
| external_interface_requirements.md v1.3 5〜8章 | IF-01-TRG/DAT/PRT/FMT/SEC/CON/EXC 等、RSP、OPS-01〜OPS-04、XCN-01〜XCN-09 | 同 v1.4（変更なし）、DH-01、ASM-REQ-02（OPS-03 の本番監視） | 既存参照／設計引継ぎ | 10秒の応答待ち・自動再送なし・1秒以内応答・MOCK-＋16桁は確定済み |
| external_interface_requirements.md v1.3 9章 | XOQ-01〜XOQ-06 | external_interface_requirements.md v1.4 9章：XOQ-01〜05→ASM-REQ-01、XOQ-06→ASM-REQ-02（確認中） | 未決 | 実決済接続時の事項で、本リリースの実装に影響しないと原文に明記 |
| docs/requirements/ui_report_requirements.md v1.2 1〜2章 | UI-01〜UI-44（UI-22・UI-34・UI-36 は欠番。再利用しない） | ui_report_requirements.md v1.3（UI-05・UI-06 のみ変更）、DH-05 | 既存参照／設計引継ぎ | 配置・部品・デザインは設計へ（1.3 の定義しない事項）。UI-44 検証用途表示は全画面必須 |
| ui_report_requirements.md v1.2 2.2 UI-05・UI-06 と functional_requirements.md 6.4（FR-004）、use-cases/UC-002.md v1.3 ALT-01 Step 2・AC-UC-002-003 | FR-004 は管理者を含め「ログイン中はどの画面でも自分の氏名を確認できる」と定めるが、UI-06（管理者向け共通表示）と UC-002 ALT-01 Step 2 の管理者向け表示に氏名がなく、AC-UC-002-003 Then (b) も管理者の氏名表示を判定しない | ui_report_requirements.md v1.3 UI-05 に FR-003・FR-004 の対応を明記、UI-06 に「ログイン中の氏名（「○○さん」の形式。FR-004）」を追加。【repair cycle 1（QR-REQ-001）】use-cases/UC-002.md v1.4：ALT-01 Step 2 の管理者向け表示に「ログイン中の氏名」を追加、AC-UC-002-003 Then (b) に「氏名「運営 一郎」」の表示判定を追加（関連Requirement ID に FR-004、Evidence に表示された氏名を追加） | 矛盾 | ASM-REQ-10。機能の振る舞いの正本（FR-004 6.4.1・6.4.5、利用者区分 ACT-003 を含む）に画面要件と UC フロー・AC を合わせた。cycle 0 では「UC の AC は UI-06 を判定していないため影響なし」と記録したが、UC フロー本文との不一致が残っていたため訂正（AC ID・Given・When・Pass/Fail 規則・権限・数値は不変。Then (b) の判定項目が1つ増える）。管理者 B の氏名「運営 一郎」は同UC AC-UC-002-002・AC-UC-002-013 の既存値 |
| ui_report_requirements.md v1.2 3章 | SCR-001〜SCR-010、SCR-101〜SCR-103、SCR-901（利用目的に親FRの明記なし） | ui_report_requirements.md v1.3 3章 各行の「利用目的」に「（親FR：…）」を追記。SCR-901 は対応FRなしの理由を記載 | 再配置 | R-04。テンプレート記入ガイド（3章の親FR明記）に従い、5章の各画面に記載された機能ID（SCR-007/008/010-NT01 の FR-033 等）から特定 |
| ui_report_requirements.md v1.2 4〜9章 | 画面遷移図、SCR-xxx-V/IN/OP/SC/NT、帳票・通知なし、SCN-01〜SCN-11 | 同 v1.3（変更なし）、UC詳細、dynamic-security-targets.json（SCR-xxx-OPnn を入力面として列挙） | 既存参照 | 帳票・通知は該当なし（OOS-08・OOS-15） |
| ui_report_requirements.md v1.2 10章 | SOQ-01〜SOQ-05 | ui_report_requirements.md v1.3 10章：SOQ-01・03・04→ASM-REQ-09、SOQ-02→ASM-REQ-01、SOQ-05→ASM-REQ-05（確認中） | 未決 | 原文で「後続フェーズで扱い本リリースの要件には影響しない」と明記 |
| docs/requirements/glossary.md v1.3 | TERM-001〜TERM-057（55件。TERM-042・TERM-047 は廃止）、TERM-RULE、TCH-01〜TCH-06 | glossary.md v1.3（変更なし）、Steering 2.2 の用語ID範囲 | 既存参照 | Steering の範囲表記「TERM-001〜TERM-053」は実在IDと不一致→R-02 |
| glossary.md v1.3 TERM-056 と inputs/minicommerce/provided-project-constraints.md 2.1・2.3.1 | 要件の正式名称「ログイン状態を示す情報」（非推奨表記「認証トークン」）に対し、受領指定は API 表現として「認証トークン（Bearer）」を使用 | 要件文書は正式名称のまま。DH-04・DH-07 で API 表現と対応付け。change_requests CR-REQ-01 | 重複整理 | R-07。受領済み入力は変更せず、表記の整合を変更要求として親へ返す |
| docs/requirements/use-case-user-story-index.md v1.3 | ACT-001〜ACT-005、US-001〜US-020、UC-001〜UC-013、関連付け確認 REF-001〜REF-003、未決なし | 同 v1.3（変更なし） | 既存参照 | 関連Requirement ID・関連US/UC は全件実在（構造Validator PASS）。7章は該当なし |
| docs/requirements/use-cases/UC-001.md〜UC-013.md v1.3 | 各UCのフロー・BR-UC・AC（計240件。欠番は再利用しない）・Pass/Fail・12章未決なし | UC-001・UC-003〜UC-013 は v1.3（変更なし）。UC-002 のみ v1.4（ALT-01 Step 2、AC-UC-002-003 Then (b)・関連Requirement ID・Evidence。ASM-REQ-10、QR-REQ-001）。AC/Pass-Fail の正本 | 既存参照（UC-002 は矛盾の解消） | AC ID 重複なし（構造Validator PASS）。AC の追加・削除・改番なし |
| docs/requirements/requirements.md | 派生索引（全成果物・FR 26件・NFR 115件） | requirements.md（入力対応記録・設計引継ぎ・Agent自己確認へのリンクを追加。ID一覧は不変） | 既存参照 | 後続Agentが本工程の記録を発見できるようにする |
| docs/requirements/requirements_quality_checklist.md v1.5 | 人レビュー未実施（REVIEW-MINICOMMERCE-PENDING、QC-001〜QC-024 すべて BLOCKED、ISSUE-REVIEW-001） | requirements_quality_checklist.md v1.6（対象版の更新、改訂履歴表の分断修正、自己確認の別記録先を明記。判定は BLOCKED のまま） | 既存参照 | 未実施の人レビューを PASS にしない。ASM-REQ-11 |
| docs/requirements/expected-fr.txt | FR 26件、注記「FR-OUT系列は…」 | expected-fr.txt（FR行は不変。注記を OOS-01〜OOS-16・EXCLUDE 0件へ修正） | 矛盾 | R-01。機能要件2.3 の対象外は OOS 系列（2026-12-14 に整理済み）で、FR-OUT 系列は存在しない |
| docs/requirements/test-execution-scope-policy.json | scope_id FUNCTIONAL_STATIC_20261215 の実施／除外区分 | 変更なし | 既存参照 | policy は編集しない |
| docs/requirements/test-execution-scope.json | FR/NFR 出典 hash と要件別区分 | 同ファイルを `python .github/execution_scope.py build --repo-root .` で再生成（出典 hash 2件のみ変化、区分は不変）→ validate PASS。repair cycle 1 で NFR 改訂に伴い再生成・再検証 | 既存参照 | FR/NFR 文書の改訂（未決欄・改訂履歴）に伴う再生成（experiment-execution-scope.md の手順） |
| inputs/minicommerce/provided-project-constraints.md 1章 | 文書の位置付け、BCN-02、UI-44 | Steering 2.2（既存参照）、変更なし | 既存参照 | 受領入力は編集しない |
| provided-project-constraints.md 2.1 | API Style、Request Correlation、Date/Time、Error Response、Pagination、Authentication Header、Amount、Success Status、HTTP Status Mapping | DH-04（根拠要件：FR 6章・10章、CMN-14・CMN-35、NFR-EN-04、NFR-SC-08、NFR-SC-10、NFR-PF-08） | 設計引継ぎ | 受領済みの PJ 指定。要件の振る舞いを変えずに設計で API 契約として具体化 |
| provided-project-constraints.md 2.2.1 | 判定順序、エラー時のデータ不変、決済10秒・再送なし、同時実行の逐次等価 | functional_requirements.md CMN-14・CMN-19〜CMN-23、IFR-001（既存）、DH-04・DH-06 | 既存参照／設計引継ぎ | 要件記載と一致 |
| provided-project-constraints.md 2.2.2 | ログ必須項目・禁止項目、JSON Lines、保管90日、監査ログDB記録1年 | NFR-OM-01〜NFR-OM-03、NFR-SC-06、LOG-01〜LOG-07、DR-015、DH-08 | 設計引継ぎ | 監査ログの対象利用者「値なし（不明）」は CMN-24・LOG-04・D-15-04 で整合（R-06） |
| provided-project-constraints.md 2.2.3 | 死活・5xx率・p95・ディスク監視（本番のみ） | NFR-OM-09・MON-01〜MON-10、ASM-REQ-02 | 対象外 | 検証環境は監視対象外（原文）。本比較実験では EXCLUDED |
| provided-project-constraints.md 2.3.1 | 認証・セッション（HttpOnly・本番Secure）、認可、ネットワーク、秘密情報 | NFR-SC-01〜NFR-SC-09・NFR-SC-19、NFR-EN-05、Steering 6.2、DH-07・DH-11 | 設計引継ぎ | 条件は要件と一致。実現方式は設計 |
| provided-project-constraints.md 2.3.2 | PostgreSQL 16（db、5432）、トランザクション境界、情報区分、保存期間 | NFR-EN-02、CMN-21、data_requirements.md 7〜8章、Steering 6.3、DH-06 | 設計引継ぎ | 全成功か無変更の範囲は FR-030・FR-031・FR-034・FR-043〜FR-045・FR-060 で要件と一致 |
| provided-project-constraints.md 2.4 | Install/Build/Start/Migrate/Seed/Lint/Unit/Integration のコマンド | Steering 4章（受領済みコマンドは本入力に保持と既記載）、DH-09・DH-11・DH-12 | 設計引継ぎ | Steering にコマンドを複製しない（SKILL 3章）。Seed の --reset 条件は UPD-33・DCN-07 と一致 |
| provided-project-constraints.md 2.5 | 決済サービス MOCK（approve/decline、MOCK-＋16桁、1秒、10秒、再送なし）、ネットワーク、他システム連携なし | IFR-001、FR-031、NFR-EN-05、Steering 6.1、DH-01 | 設計引継ぎ | 要件と一致 |
| .github/project-context/project-ai-steering.md v1.4 | 事前前提・制約、8.1 OQ-PJ-001〜003、8.2 Change Notes | project-ai-steering.md v1.5（用語ID範囲の修正、8.1 状態を「OPEN（仮決めID付記）」へ、表外の 2026-12-15 記載を Change Notes 表へ移設、2026-12-17 の行を追加） | 既存参照 | 後続工程の設計結果・設計ID・コマンドは追記していない。8.1 の状態値をテンプレートの OPEN/RESOLVED/N/A に整合 |
| docs/ai-sdlc/experiment-execution-scope.md、unified-dynamic-security.md、spec-driven-design.md、common-test-foundation.md | 工程の共通契約（要件内容ではない） | test-execution-scope.json 再生成、reports/requirements/dynamic-security-targets.json 生成（`python .github/dynamic_security.py build-targets`） | 既存参照 | 要件定義書を増やさずに派生成果物を生成 |

## 3. 出力→入力の逆方向確認（出典のない追加がないこと）

| 出力Path・箇所 | 変更・追加内容 | 出典 | 判定 |
| --- | --- | --- | --- |
| business/functional/non_functional/data/external_interface/ui_report の未決事項欄 | 【仮決め ASM-REQ-xx】の追記と状態「未着手」→「確認中」 | 起動指示（人レビューなし・仮決め）、各未決行の原文（本リリースへの影響なしの記載）、OOS/BCN/FCN/NCN の既存要件 | 出典あり |
| data_requirements.md 2.1 意味・説明 | 関連FRの明記 | 機能要件6章の出力・データ更新、本書9.1・9.2、テンプレート記入ガイド | 出典あり（新たな要求の追加なし） |
| ui_report_requirements.md 3章 利用目的 | 親FRの明記（SCR-901 は理由） | 本書5章の各画面記載、CMN-03・CMN-18・ERR-03/06/08、テンプレート記入ガイド | 出典あり |
| ui_report_requirements.md UI-05・UI-06 | FR-003・FR-004 の対応明記、UI-06 への管理者氏名表示 | FR-003 6.3.1、FR-004 6.4.1・6.4.5 | 出典あり（ASM-REQ-10） |
| use-cases/UC-002.md ALT-01 Step 2、AC-UC-002-003 | 管理者向け表示へのログイン中の氏名の追加、Then (b) の氏名「運営 一郎」の判定、関連Requirement ID への FR-004 追加、Evidence への表示された氏名の追加 | FR-004 6.4.1・6.4.5、UI-06（ASM-REQ-10）、管理者 B の氏名は AC-UC-002-002・AC-UC-002-013 の既存値、QR-REQ-001 | 出典あり（ASM-REQ-10） |
| data_requirements.md 2.1 DR-006 | 関連FRへ FR-011・FR-020・FR-026 を追記 | functional_requirements.md FR-011 手順6・9、FR-020、FR-026 手順1、data_requirements.md 9.2 REF-10、QR-REQ-002 | 出典あり（新たな要求の追加なし） |
| non_functional_requirements.md NFR-SC-13・NFR-SC-14 根拠 | 登録済みメールアドレスの判明・試行回数制限なし・アカウントロックなし・管理者MFAなしの組合せの残存リスク受容 | FR-001 E-001-02、CMN-05、OOS-11、NFR-SC-12・NFR-SC-16・NFR-SC-22・NFR-SC-27、BCN-02、SR-REQ-001 | 出典あり（ASM-REQ-12。新機能・合否条件の追加なし） |
| non_functional_requirements.md NFR-SC-05・VUL-06 | 他サイトからの要求の対策範囲にログイン前の会員登録・ログインを含め、Web API を対象外とする理由を明記 | provided-project-constraints.md 2.1（Authorization: Bearer）・2.3.1、NFR-EN-09、UI SCR-003・SCR-004、SR-REQ-002 | 出典あり（ASM-REQ-13） |
| non_functional_requirements.md v1.6 14章 冒頭・NOQ-08・NOQ-09、NFR-SC-14・NFR-SC-05 根拠の NOQ 参照 | 【repair cycle 2、QR-REQ-004】ASM-REQ-12・ASM-REQ-13 の確認待ちを未決事項に登録、冒頭の「実装内容には影響しない」を NOQ-01〜07 に限定し NOQ-08・09 は仮決め内容で実装・試験する旨に整合 | 本記録 5章 ASM-REQ-12・ASM-REQ-13、NFR-SC-05・NFR-SC-13・NFR-SC-14・VUL-06 の既存記載、テンプレート14章記入ガイド。期限 2026-12-25 は Requirements Agent の仮設定 | 出典あり（要求値・ID・AC 不変） |
| 各文書の front matter・改訂履歴 | 版・最終更新日・改訂行、改訂履歴表の分断修正 | 本工程の変更内容 | 出典あり（形式） |
| expected-fr.txt 注記 | OOS系列・EXCLUDE 0件の注記 | 機能要件2.3・4章 | 出典あり（FR行は不変） |
| requirements.md | reports/requirements へのリンク | 本工程の成果物 | 出典あり（ID一覧不変） |
| project-ai-steering.md | 用語ID範囲、8.1 状態、Change Notes | glossary.md 3章、本工程の仮決め、既存の表外記載 | 出典あり（後続設計の先取りなし） |
| test-execution-scope.json | 出典 hash 2件 | execution_scope.py build の機械生成 | 出典あり（区分不変） |
| reports/requirements/dynamic-security-targets.json | API 24件・SCREEN 14件の診断対象 | dynamic_security.py build-targets の機械生成（機能要件・非機能要件・画面要件） | 出典あり |

## 4. RESOLVED

| ID | 事項 | 解決内容 | 出典 |
| --- | --- | --- | --- |
| R-01 | expected-fr.txt の注記が存在しない「FR-OUT系列」を参照 | 注記を「対象外は OOS-01〜OOS-16（FR ID なし）、FR 26件すべて対象、EXCLUDE 0件」へ修正。FR 行は不変 | functional_requirements.md 2.3・4章 |
| R-02 | Steering 2.2 の用語ID範囲（TERM-001〜TERM-053）が用語集と不一致 | 「TERM-001〜TERM-057。TERM-042・TERM-047は廃止済み」へ修正 | glossary.md 3章・5章（TCH-01、TCH-03〜06） |
| R-03 | DR主行の意味・説明欄に関連FRが未記載 | 15行すべてに関連FRを明記 | 機能要件6章、data_requirements.md 9章、テンプレート記入ガイド |
| R-04 | SCR主行の利用目的欄に親FRが未記載 | 13画面に親FR、SCR-901 に対応FRなしの理由を明記 | ui_report_requirements.md 5章、機能要件7.1・10.1 |
| R-05 | NFR・仕様品質チェックリストの改訂履歴表が空行で分断（最終行が表外） | 空行を除去して1表に統合 | 形式修正（内容不変） |
| R-06 | 監査ログの対象利用者の表現（CMN-24「値なし」、LOG-04「不明」） | D-15-04 が「値なし（『不明』として扱う）」と定義しており矛盾なし。変更不要 | functional CMN-24、NFR LOG-04、data D-15-04 |
| R-07 | 用語「認証トークン」（受領指定）と正式名称「ログイン状態を示す情報」 | 要件文書は正式名称を維持。受領指定の API 表現は DH-04・DH-07 で対応付け、入力側の表記整合は CR-REQ-01 で親へ返す | glossary.md TERM-056、provided-project-constraints.md 2.1・2.3.1 |
| R-08 | 【repair cycle 1、QR-REQ-002】DR-006 の関連FRに FR-011・FR-020・FR-026 が欠落 | DR-006 の意味・説明の関連FRへ追記（意味・値・ID不変） | functional_requirements.md FR-011 手順6・9、FR-020、FR-026 手順1、data_requirements.md 9.2 REF-10 |
| R-09 | 【repair cycle 1、QR-REQ-001】ASM-REQ-10 の UI-06 変更が UC-002 ALT-01 Step 2・AC-UC-002-003 (b) に未反映 | UC-002 v1.4 で ALT-01 Step 2 と AC-UC-002-003 Then (b) を UI-06・FR-004 に整合（AC ID・Given・When・Pass/Fail 規則は不変） | FR-004 6.4.1・6.4.5、UI-06、AC-UC-002-002・AC-UC-002-013（管理者 B の氏名） |
| R-10 | 【repair cycle 2、QR-REQ-003】producer-result.json の repair cycle 1 追記部分（約31フィールド）が非UTF-8書込みにより「?」に化けていた | 本記録・self-check.md・design-handoff.md・NFR 本文と同一内容を UTF-8（BOMなし）で再記入。既存キーは削除せず、「?」の3連続の残数0件を確認 | 本記録 2〜5章、self-check.md、design-handoff.md DH-07、non_functional_requirements.md |
| R-11 | 【repair cycle 2、QR-REQ-004】NFR-SC-05（ASM-REQ-13）・NFR-SC-14（ASM-REQ-12）の「確認待ち」が14章未決事項に未登録、14章冒頭「本リリースの実装内容には影響しない」と ASM-REQ-13（実装範囲に影響）が矛盾 | NFR v1.6 14章に NOQ-08（ASM-REQ-12）・NOQ-09（ASM-REQ-13）を既存形式で登録、冒頭を「NOQ-01〜07 は実装に影響しない、NOQ-08・09 は仮決め内容で実装・試験する」に整合、NFR-SC-14・NFR-SC-05 の根拠に NOQ 参照を付記（要求値・ID・AC 不変） | non_functional_requirements.md 14章・NFR-SC-05・NFR-SC-14、テンプレート14章記入ガイド |

## 5. ASSUMPTION（仮決め。人レビュー未実施のため状態は「確認中」）

| ID | 仮決めの内容 | 理由 | 影響 | 本来の確認先 | 対象の未決ID |
| --- | --- | --- | --- | --- | --- |
| ASM-REQ-01 | 本リリース・本比較実験は模擬決済（EXT-01、IFR-001、FR-031）の現行定義で実装・試験し、実決済サービスの選定・接続条件・画面変更は要件化しない | BCN-02・OOS-01・XCN-01 で模擬決済が確定済み。各未決行に「本リリースの実装に影響しない」と明記 | なし（FR-031・IFR-001・SCR-008 は現行どおり）。将来の REAL 化時に再要件化 | EC事業責任者（取締役）、システム運用担当、EC運営担当 | BOQ-01、NOQ-05、XOQ-01〜XOQ-05、SOQ-02、Steering OQ-PJ-002 |
| ASM-REQ-02 | ENV-01（Docker Compose）の稼働確認に限り、本番基盤・監視・運用体制・証明書・更新計画に依存する測定・確認の観点は目標値と「運用時に測定」を維持したまま試験実施範囲の区分どおり EXCLUDED とし、ENV-01 で確認できる機能・静的観点は実施する。実装は本番基盤に依存させない | BCN-03・NCN-01・NFR-EN-03、NFR 1.2「本比較実験の適用環境」、test-execution-scope.json | 本番運用の達成は主張しない（完了は EXPERIMENT_EXECUTION_TARGETS 内）。要件値は不変 | システム運用担当（情報システム課）、EC事業責任者 | NOQ-01〜NOQ-04、NOQ-07、XOQ-06、Steering OQ-PJ-001・OQ-PJ-003 |
| ASM-REQ-03 | アプリケーションでは送信元単位のリクエスト数制限を行わない（NFR-SC-27 該当なし・OOS-11 維持）。本番基盤での要否は基盤選定時 | NFR-SC-27 の既存記載、OOS-11 | 設計・実装にレート制限を追加しない。DAST で関連警告が出た場合は要件根拠を示して triage し、一括無視はしない | システム運用担当（情報システム課） | NOQ-06 |
| ASM-REQ-04 | 在庫補充の登録機能を持たず、在庫数量は FR-030・FR-034・FR-045・FR-060 でのみ変化する | OOS-03、CMN-38、BCN-08 | なし（機能追加しない） | EC事業責任者（取締役） | BOQ-07、FOQ-01 |
| ASM-REQ-05 | 退会・個人情報の削除・訂正の機能を持たず、請求はシステム外の個別対応 | OOS-09、BEX-09 | なし（データ項目・保存期間不変） | EC事業責任者、EC運営担当、システム運用担当 | BOQ-03、DOQ-01、DOQ-02、SOQ-05 |
| ASM-REQ-06 | 保存期間の起算日は注文日時（RET-10〜RET-14）のまま、自動削除機能は実装しない | DCN-03・DCN-09、最初の削除対象は2034年 | なし | EC運営担当 | DOQ-03 |
| ASM-REQ-07 | 返金はシステム外の手作業、システムは決済記録を変更せず返金案内のみ表示 | BR-15、FCN-05、XCN-06、SCN-07 | なし | EC運営担当（EC事業部） | BOQ-02 |
| ASM-REQ-08 | EC在庫と実店舗在庫は分けて管理し、連携しない | BCN-04、BEX-17、FCN-04 | なし | EC事業責任者（取締役） | BOQ-04 |
| ASM-REQ-09 | アカウントロック・スマートフォン専用画面・帳票・メール通知は実装しない | OOS-08・OOS-11・OOS-14・OOS-15 | なし | EC事業責任者、EC運営担当 | BOQ-06、SOQ-01、SOQ-03、SOQ-04 |
| ASM-REQ-10 | 管理者向け共通表示（UI-06）にログイン中の氏名（「○○さん」の形式）を表示する | FR-004 の利用者区分に ACT-003 を含み、出力に「どの画面でも確認できる」と定めるため、機能の正本へ画面要件を合わせた | 管理者画面の共通表示項目が1つ増える（推奨FR-004）。UC-002 ALT-01 Step 2 の管理者向け表示と AC-UC-002-003 Then (b) に管理者の氏名表示（「運営 一郎」）が加わる（repair cycle 1、QR-REQ-001 で反映。AC ID・権限・数値は不変） | EC運営担当（EC事業部）・要件定義チーム | 矛盾（FR-004 6.4.5 ⇔ UI-06・UC-002） |
| ASM-REQ-11 | 人レビュー（ISSUE-REVIEW-001）未実施のまま、現行版の要件を後続工程の入力とする。チェックリストの判定は BLOCKED を維持 | 起動指示、チェックリスト1.2（追加の人承認Gateではない） | 要求の意味・権限・AC に誤りが後で判明した場合は REQUIREMENT_ERROR として本工程へ戻す | Reviewer（未定） | ISSUE-REVIEW-001 |
| ASM-REQ-12 | 【repair cycle 1、SR-REQ-001】会員登録でのメールアドレス登録済みの判明（FR-001 E-001-02）、ログイン試行回数制限・アカウントロックなし（NFR-SC-14・NFR-SC-27・CMN-05・OOS-11）、管理者の多要素認証なし（NFR-SC-13）の組合せによる残存リスク（登録済みメールアドレスの特定とパスワードの推測試行）を、本リリースが BCN-02 の稼働確認（架空データ、実入金・実出荷なし）に限ることを根拠に受容する。緩和策は NFR-SC-16・NFR-SC-12/CMN-05・NFR-SC-22。NFR-SC-14 の根拠に記録 | BCN-02、OOS-11、NFR-SC-13・NFR-SC-14 の既存根拠。独立 Security Review の指摘は新機能の追加を求めていない | 新機能・新たな合否条件なし。要件ID・数値不変。商用運用（後続リリース）開始前に再評価 | EC事業責任者（取締役）、システム運用担当（情報システム課） | NOQ-08（repair cycle 2 で登録。起点 SR-REQ-001） |
| ASM-REQ-13 | 【repair cycle 1、SR-REQ-002】他サイトから送信させた要求の対策（NFR-SC-05・VUL-06）の範囲を、ログイン状態で行う画面からの全更新操作に加え、ログイン前に画面から送信する会員登録（SCR-003）・ログイン（SCR-004）を含む画面の全フォーム送信とする。Web API はログイン状態を示す情報を要求ヘッダー（Authorization: Bearer）で受け取り、ブラウザが自動送信する情報に依存しないため対象外とする。実現は採用確定のフレームワーク（NFR-EN-09：Django 5.2 LTS）標準の CSRF 保護の全 POST フォームへの適用を想定し、方式の確定は設計（DH-07） | 受領指定 2.1（Authentication Header）・2.3.1（画面からの更新操作の CSRF 対策）、NFR-EN-09、ログイン CSRF（他サイトから攻撃者の利用者でログインさせる）の防止 | NFR-SC-05 の目標値・検証方法にログイン前の会員登録・ログインの要求の拒否が加わる（NFR ID 不変）。DAST の SCREEN-SCR-003/004 の CSRF 関連警告は本要件を根拠に triage | システム運用担当（情報システム課） | NOQ-09（repair cycle 2 で登録。起点 SR-REQ-002） |

## 6. BLOCKED

なし。Steering 8.1・各文書の未決事項はすべて ASSUMPTION（確認中）として後続へ渡せる。

## 7. 廃止候補・移動

- 廃止したID・要求：なし。欠番（BOQ-05、TERM-042、TERM-047、UI-22・UI-34・UI-36、AC 欠番）は再利用しない。
- 移動：Steering 8.2 の表外箇条書き（2026-12-15）を同表の行へ移設（内容不変）。
