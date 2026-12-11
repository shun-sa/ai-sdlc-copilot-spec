# シーケンス図

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は`\[NEEDS CLARIFICATION\]`として明示する。

## シナリオ一覧

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831543&cot=14)*

| Sequence ID | シナリオ | 関連ユースケース／要件 | 正常／代替／異常 |
| --- | --- | --- | --- |
| SEQ\-001 | \[シナリオ\] | \[成果物名 \+ ID\] | \[種別\] |

## SEQ\-001 \[シナリオ名\]

```mermaid
sequenceDiagram
  actor User
  participant UI
  participant Service
  participant Store
  User->>UI: [操作]
  UI->>Service: [要求]
  Service->>Store: [参照&#xff0f;更新]
  Store-->>Service: [結果]
  Service-->>UI: [応答]
```

- 事前条件: \[条件\]
- 代替／異常フロー: \[内容\]
- トランザクション／非同期処理上の注意: \[内容\]

