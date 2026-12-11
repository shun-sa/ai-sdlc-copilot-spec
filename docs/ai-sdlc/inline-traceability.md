# 正本ID・注釈・派生トレーサビリティ

正本は要件/AC、11設計書のDESとCMP/DF/SEQ/IF/EC、TASK、Production/Test Codeのtrace注釈です。
要件→設計→コード、Task→要件/設計、テスト→検証対象要件の明示参照を使用します。
DR/IFR/SCR/UIRは要件本文の親FR参照から辿り、IDや機能を推測して補いません。

コード例: # trace: CMP-001
テスト例: # trace: FR-001, CMP-001
JS/TS/Javaは// trace:、Templateは言語に合うコメント構文を使用します。
Python複数定義の注釈と先頭ID集合を一致させ、検査対象globを実際の配置に合わせます。

Requirementsがexpected-fr.txtへ全FRを対象/承認理由付き対象外に固定します。監査結果から分母を逆算しません。
C12は固定FR全件のコード到達と逆引き、C04はTaskの根拠を検査します。ADDR固有C02/C03/C09だけを除外します。
Test Codeは要件IDと実在設計IDを持ち、設計IDだけをassert対象と見なしません。
実JUnit生成直後・入力変更前に--record-test-runを実行し、監査生成→同条件--no-writeで派生物を照合します。
Trace Map、要件表、確認結果、design-index、機械Reportは派生物です。手修正で正本へ合わせません。
構文上の到達と意味的な正しさは別で、Quality/Securityも実際のコードとAssertionを確認します。
詳細は[FR全件検査](traceability-fr-runbook.md)と[設計引渡し](spec-driven-design.md)を参照します。
