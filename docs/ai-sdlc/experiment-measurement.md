# 実験の観測・記録と比較

本配布物はSPEC_DRIVEN_DESIGN、condition_id=SDDです。設計工程を維持し、ADDRだけを除外します。
観測器はexperiment_recorder.py。開発中の観測はHuman Acceptance/Evaluationの起動許可ではありません。

## 時間区間

主区間は要件確定後の最初のARCHITECTURE委譲から、最後の有効なINTEGRATION_TEST終了までです。
要件から始める場合はREQUIREMENTSも記録できますが、初回要件時間は主区間へ含めません。
設計開始後に要件へ実際に戻った時間は主区間に含みます。設計修正・待機・同工程内修正も実時間で残します。
ADDRはnull/EXCLUDED_BY_PROFILE。未取得はnullで、0秒実施済みや成功へ変えません。
FULL後の差戻しがあれば古い結合終了を最終値に使わず、必要な再実行後の最後の終了を採用します。

```text
python .github/skills/evaluation/scripts/experiment_recorder.py start --run-id RUN-001 --condition-id SDD --phase ARCHITECTURE
python .github/skills/evaluation/scripts/experiment_recorder.py enter --run-id RUN-001 --phase IMPLEMENTATION --event-id implementation-visit-1
python .github/skills/evaluation/scripts/experiment_recorder.py phase-end --run-id RUN-001 --phase IMPLEMENTATION --result PASS --event-id implementation-end-1
python .github/skills/evaluation/scripts/experiment_recorder.py summarize --run-id RUN-001
```

上は引数形式の例です。実際には各工程を開始/終了の順に記録し、開いた工程・子活動を閉じてから次工程へ進みます。
event-idは安定した実行ID、run_idは親/子/Plan/Evidence/snapshot共通です。profileをRun途中で変更しません。
最初のstart/各actionの詳細はexperiment_recorder.py --helpと各action --helpで確認できます。

## 手戻り・子活動

実際に上流へ再委譲するenterで分類・理由・検出Agent・前工程結果を記録します。
同工程内修正はcheckpointで、子Agent変更だけで手戻りを増やしません。
Validator/Assuranceはactivity-start/activity-endで主工程内の活動として記録し、親時間に二重加算しません。
journalの単調時刻/実時刻、不変のevent-id・連鎖hashを検証し、中断はinterruptへ記録します。時計異常や未終了を補間しません。
3修正ループのcycleと、結合テストのexecution_round、再訪回数、手戻り件数を混同しません。

## UnitとIntegration

Unitは記録器のrun-unitで分岐計測付き実コマンドを実行し、実coverage/JUnitを保存します。
既存80%閾値は維持し、欠測や古い実行版を推定で0/100へ補いません。
IntegrationのAI_INITIAL/INTEGRATION_PLAN/INTEGRATION_RESULTの観測と凍結を維持します。
初回実施後・修正前にexecution_round=1の項目表/実測PASS率、工程完了時に最終結果を追加保存します。
全計画項目分母の両時点件数/率/差分、追加項目、初回項目だけの完了時集計をindex.comparisonで比較します。
人手の結合項目表は入力しません。旧External集計キーは互換の0件/率nullで、受入試験と混同しません。

## Acceptance・Tokens・Git

人の受入表は開発終了後に承認・凍結・実行します。開発中にHidden表をリポジトリやAgentへ渡しません。
記録器のend/summarizeと、受入実行証跡・ソースfingerprintの照合を維持します。
VSCode由来の実トークンを外部入力として保持し、未取得を0、本文長を実トークンとして扱いません。
計測エラーは品質FAILの隠蔽や品質Gate緩和に使いません。
実験ブランチでreportsを保存し、実験後データをmainへマージしません。experiment-git-workflow.mdを参照します。

## 比較

同じ要件版・expected-frの対象/対象外・モデル・予算・言語/DB/試験環境・品質/試験/受入条件で比較します。
ADDRあり版はARCHITECTUREとADDR、SDDはARCHITECTURE、C0はIMPLEMENTATIONを要件確定後の開始工程とします。
条件名と開始工程・除外工程を併記し、設計の有無で時間/トークン/品質の母集団を隠してそろえません。
集計先はreports/experiments/<run_id>/metrics.jsonとmeasurement-report.md。個別snapshot/比較indexを証拠として併せて保持します。
