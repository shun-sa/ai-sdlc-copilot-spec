# コンポーネント設計

## 記載ルール

- 他成果物が正本となる情報は重複記載せず、成果物名・節・IDを参照する。
- 図で表現する設計情報はMermaidを使用する。
- 未確定事項は`\[NEEDS CLARIFICATION\]`として明示する。

## コンポーネントと責務

*[Table view](https://miro.com/app/board/uXjVGoqMd4g=/?moveToWidget=3458764690333831546&cot=14)*

| Component ID | コンポーネント | 責務 | 入力 | 出力 | 依存先 | 関連要件 |
| --- | --- | --- | --- | --- | --- | --- |
| CMP\-001 | \[名称\] | \[責務\] | \[入力\] | \[出力\] | \[依存先\] | \[成果物名 \+ ID\] |

## コンポーネント間連携

```mermaid
flowchart LR
  A[Component A] --> B[Component B]
  B --> C[Component C]
```

## 依存ルール

- \[許可する依存／禁止する依存\]

