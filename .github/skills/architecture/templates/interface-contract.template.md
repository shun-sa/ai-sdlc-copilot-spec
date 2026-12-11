# インターフェース契約

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は`\[NEEDS CLARIFICATION\]`として明示する。

## インターフェース／API契約一覧

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831534&cot=14)*

| IF ID | インターフェース／API | 呼出側 | 提供側 | プロトコル／形式 | 認証 | 関連要件 |
| --- | --- | --- | --- | --- | --- | --- |
| IF\-001 | \[名称\] | \[呼出側\] | \[提供側\] | \[方式\] | \[認証\] | \[成果物名 \+ ID\] |

## 契約詳細

### IF\-001 \[インターフェース名\]

- 契機／エンドポイント／操作: \[定義\]
- Request Schema: \[項目／スキーマ参照\]
- Response Schema: \[項目／スキーマ参照\]
- Validation: \[ルール\]
- Error Contract: \[Status／Code／Payload\]
- Timeout／Retry／Idempotency: \[ルール\]
- Consistency／Ordering: \[ルール\]

