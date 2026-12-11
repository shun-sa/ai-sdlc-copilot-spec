# Agent構成と工程連携

入口はSDLCOrchestrator、子はRequirements/Architecture/Implementation/UnitTest/IntegrationTestと独立Quality/Security/Traceability、助言用FailureTriageです。
子同士は直接呼び出しません。親が入力版・run_id・成果物・未解決issue/修正回数を渡し、実結果を回収します。

Requirements → Architecture（11設計書/Task/manifest）→ 独立Assurance/設計Gate → Implementation → Unit → Integration → FULL。
ADDR Agent/Skill入口はありません。Human Acceptanceの準備/実行とEvaluationは開発終了後に別に扱います。

子のSUCCESSは工程品質PASSを意味しません。Validator実結果、全必須Assurance、Gate/継続判定を親が確認します。
要求の問題はRequirements、設計の不足/矛盾はArchitecture、コードはImplementation、Test Codeは担当Test Agentへ戻します。
Sourceの変更後は旧PASS/実行版/派生表を無効化し、影響範囲を再検査します。
初回失敗0＋最大3修正後の未解決継続を維持し、同じ原因の回数をリセットしません。
設計11正本とID、実装引渡し、Trace、二時点JSON、計測は[仕様駆動開発の契約](spec-driven-design.md)を参照します。
