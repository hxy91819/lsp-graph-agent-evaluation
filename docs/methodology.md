# 推荐评测方法

## 1. 先固定 estimand

不要用一个“LSP 有用吗”覆盖四个不同问题：

1. **后端能力**：definition/references/hover/diagnostics 的 precision、recall、
   freshness、错误率和延迟；
2. **采用**：工具在场时是否调用、调用是否真的到达语义后端、结果是否被答案引用；
3. **检索过程**：工具结果字节、重读、turns、阶段时间和服务器资源；
4. **端到端结果**：隐藏行为测试、patch correctness、critical error、tokens-to-success、
   wall-clock 和费用。

调用是 treatment 之后的变量。主分析应使用 assignment-level ITT；“实际调用者更好”
只能作为次级观察，不能当作随机因果效应。

## 2. 2×2 capability × guidance

四臂使用同一优化过的 lexical baseline：

| 条件 | LSP | 等强导航 guidance |
|---|---|---|
| A | 无 | 无 |
| B | 无 | 有 |
| C | 有 | 无 |
| D | 有 | 有 |

预注册并报告：

- `C−A`：无引导下 LSP availability 的 ITT；
- `D−B`：同等 guidance 下 LSP 的增量；
- `B−A`：guidance 主效应；
- `D−C`：有 LSP 时 guidance 的效应；
- 交互：`[(D−C)−(B−A)]`。

“强制 semantic”或“static repo-map”可以作为额外臂，但不能混入上述四臂。

## 3. 任务分层

至少预注册以下 strata，并分别给读/写 oracle：

- 唯一符号和 negative control；
- 同名、注释、字符串、生成文件噪声；
- 全量 references/implementations、高 fan-out rename；
- 无地标的 issue-to-symbol 定位；
- 跨包接口、配置、反射、动态 registry 和运行时边；
- 无可靠 compiler/test 的动态语言任务；
- cold vs warm server、短 vs 长 session；
- 行为修改、负事实和“是否应该修改”的决策题。

LOC 不是充分的难度指标；应记录词法噪声、扇出、入口未知度、动态边和验证强度。

## 4. 健康门禁和可观测性

每个 server 在正式任务前必须通过 workspace root、initialize、symbols、definition、
references、hover 和 diagnostics 的 backend-valid probe。每次调用记录：

```text
attempted | backend_valid | backend | fallback | server_starting | no_server |
empty_result | error_class | response_bytes | server_id | index_age_ms
```

tree-sitter、server_starting、空结果和失败不能冒充有效语义 adoption。若健康门失败，按预先
规则单列 treatment-unavailable，不静默换后端。

## 5. 隔离、随机化和失败规则

- 固定 commit、依赖锁、模型版本、effort、seed、prompt/schema/runner hash；
- 每个 run 独立 worktree 或容器，oracle/raw 置于不可见挂载；
- 条件顺序随机或反平衡；cold/warm 分开，server/cache 生命周期写入 manifest；
- 每个 task-condition 至少 5 次，最好按 task cluster 做重复；
- 失败、超时、无 final、schema 违规和 provider error 留在固定分母；
- 只有预注册且可证明的 transport/harness invalid 才可同配置重试，原尝试保留；
- 不根据中途输赢改 prompt、题目、timeout 或 verifier。

## 6. 质量和成本

读任务：独立 oracle 计算 retrieval precision/recall/F1，再做 condition-blind 逐事实
评分。写任务：hidden behavior tests、mutation/metamorphic tests、AST/符号检查和人工
盲评；`go build`/`go test` 只能算一层门禁。

成本至少拆为 input、output、reasoning、cache read/write、tool-result tokens、turns、
wall 和 server CPU/RSS。主要成本指标使用等成功率的 `tokens-to-success`；失败不从分母
消失。供应商未返回的字段写 `null`/`unknown`，不把 0 当真实零。

## 7. 统计与停止

在预注册中声明最小实际效应或等价区间；可使用配对置换、cluster bootstrap、混合效应
模型或 TOST。`p > 0.05` 不是“零效应证明”，而“未观察到收益”也应附置信区间和覆盖率。
若某 strata 健康/完成覆盖不足，结论标签应是 `Inconclusive`，而不是替换分母。
