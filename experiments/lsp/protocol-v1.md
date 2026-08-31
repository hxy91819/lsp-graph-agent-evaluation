# LSP Agent Evaluation Protocol v1

状态：公开复现协议；不是对内部 pilot 的 retroactive 修复。

## 研究问题

在同一代码 fixture、模型、任务和验证闭环下，LSP capability 相对于 lexical baseline
是否改善：检索 precision/recall、patch/行为正确率、关键错误、tokens-to-success、
turns、wall 和资源成本？

## 固定因素

- fixture commit、Go 版本、gopls/adapter 版本和配置 hash；
- Agent、模型、effort、temperature/seed、最大 wall 和结束协议；
- 任务题面、schema、示例、oracle 和 hidden-test 版本；
- 读/写任务的分层、失败分类、重试和统计脚本。

每个 run 保存相对路径和 hash，不保存未经审阅的绝对路径、凭据或完整 session。

## 2×2 条件

| ID | LSP capability | navigation guidance | 说明 |
|---|---|---|---|
| A | off | off | lexical baseline |
| B | off | on | guidance 主效应 |
| C | on | off | LSP availability ITT |
| D | on | on | LSP 在同等 guidance 下的增量 |

所有条件均可运行 `rg`/`find`/`read`/编译器/测试；禁止限制某一条件的命令数或读取量。
LSP capability 通过环境/工具配置分配，不能只通过条件专属提示模拟；C 与 A 使用相同的
无 guidance 字节，D 与 B 使用相同的 guidance 字节（应保存 prompt-parity hash）。
`run-agent.py` 的 `assigned_lsp` 只是记录分配意图，不会替调用者
打开或关闭工具；A/B 必须由外部 harness 显式禁用并审计，C/D 显式启用并记录 server/
adapter/config hash。若四个条件复用同一 Agent 配置，就没有 2×2 capability 对照。
若额外加入 LSP-specific guidance，必须作为独立 exploratory arm。

预先报告：`C−A`、`D−B`、`B−A`、`D−C` 和 `[(D−C)−(B−A)]`。

## 任务与重复

使用 `tasks/tasks.jsonl` 的全部 strata。协议目标是至少每个 task-condition 5 次，按任务
cluster 做 bootstrap；随机化条件顺序，另分 cold（新 server/cache）与 warm（预热后批量）。
公开 `run-agent.py` 只包装一次显式 Agent 进程，不负责重复、随机化、反平衡或 cold/warm
编排；若只运行一次，结果只能算示范性记录。
正式题面不包含 oracle、其他条件结果或 hidden tests。

## Health gate

正式任务前按顺序、等待 ready 后验证 workspace root、initialize、symbols、definition、
references、hover、diagnostics。每项写入：

```json
{"seq":0,"kind":"lsp","at_ms":123,"attempted":true,"backend":"gopls",
 "backend_valid":true,"fallback":false,"server_starting":false,"no_server":false,
 "empty_result":false,"error_class":null,"index_age_ms":123}
```

每调用字段由 `schemas/event.schema.json` 约束；`schemas/health-gate.schema.json` 是
整次 probe 的聚合门禁，不替代逐调用事件。若 backend 不可用，标记
`treatment_unavailable`；不得把 tree-sitter、server starting、
空结果或 wrapper 成功冒充语义成功。`autoStart` 只是启动提示，不是 readiness gate。

## 运行和记录

每次 run 至少生成（runner skeleton 会先生成前五项；答案/验证文件由具体 Agent
harness 在不泄漏 oracle 的前提下补齐）：

```text
manifest.json       # schema/run.schema.json；assignment 与观测 telemetry 分开
prompt.sha256       # 实际发送字节
prompt.txt          # 实际发送的 prompt（公开/私有运行按隐私策略保存）
stdout.txt/stderr.txt  # 非 shell runner 的原始进程输出
events.jsonl        # harness 后处理；只保留相对路径、工具类别和结果摘要
answer.raw.json
answer.normalized.json
verification.json   # hidden tests/AST/人工裁决引用
```

`run-agent.py` 不会从 stdout 猜测 `adoption_attempted`、`backend_valid`、fallback 或
server 状态；这些字段在没有事件解析时必须保持 `null`。它也不会自动填充 fixture、
server、模型或配置 hash，调用者必须把这些 provenance 写入 manifest 或伴随文件。
它不会自动挂载 oracle/hidden tests，也不会阻止 Agent 修改公开测试；这些是外部
harness 的责任。

失败、超时、schema 违规、provider error 和 superseded attempt 均留在固定分母。只有
预注册的 transport/harness invalid 可同配置重试；原尝试不可覆盖。

## 质量与成本

- 读题：独立 oracle 计算 definition/reference precision、recall、F1；再做盲评。
- 写题：hidden behavior、mutation/metamorphic、AST/符号检查；build/test 仅为一层门。
- 成本：input/output/reasoning/cache/tool-result tokens、turns、wall、CPU/RSS 分列。
- 主效率结果：tokens-to-success；失败不可删除。

## 最小命令示例

仅做 fixture 检查：

```bash
(cd fixtures/go-navigation && go test ./...)
```

使用自有 Agent runner（示意，命令由用户填写）：

```bash
python3 experiments/lsp/runners/run-agent.py \
  --condition D --task-id LSP-001 \
  --task-file experiments/lsp/tasks/tasks.jsonl \
  --output-dir /tmp/lsp-eval-run \
  --agent-cmd 'YOUR_AGENT_COMMAND --stdin'
```

上例默认是 dry-run；要实际执行，追加 `--execute`，且命令必须从 stdin 读取 prompt。
执行会拒绝含有旧/未知文件的输出目录；可用 `--force` 覆盖五个已知运行文件，但更推荐
每次使用新目录。超时会尝试终止 Agent 的进程组；外部 server、文件系统、网络和 oracle
隔离仍由 harness 负责。
脚本不会替你猜测 provider 参数，也不会上传结果。
