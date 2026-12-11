# データフロー設計

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は`\[NEEDS CLARIFICATION\]`として明示する。

## データフロー

```mermaid
flowchart LR
  Source[入力元] --> A[Component A]
  A --> B[Component B]
  B --> Target[出力先]
```

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831526&cot=14)*

| Flow ID | データ | 入力元 | 出力先 | 契機 | 変換・処理 | 整合性／順序制約 | 関連要件 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DF\-001 | \[データ\] | \[入力元\] | \[出力先\] | \[契機\] | \[処理\] | \[制約\] | \[成果物名 \+ ID\] |

