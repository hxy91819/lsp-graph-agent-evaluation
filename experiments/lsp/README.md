# LSP 复现实验入口

本目录提供公开 fixture 上的可复现实验设计。它不绑定某个 Agent CLI 或供应商，
因此真实模型调用必须由研究者显式提供命令并自行记录成本。

## 快速路径

```bash
(cd fixtures/go-navigation && go test ./...)
python3 experiments/lsp/runners/run-agent.py --help  # 仅查看契约
python3 scripts/validate_public_bundle.py
```

完整实验应按 [`protocol-v1.md`](protocol-v1.md) 执行；这里提供的是协议与 runner
skeleton，不是自动编排的 benchmark。最小题库在
`tasks/tasks.jsonl`，评分 oracle 在 `tasks/oracle.jsonl`，配置示例在 `configs/`。
`run-agent.py` 是非 shell 命令包装器：默认把 Agent 的 cwd 设为公开 fixture（可用
`--working-directory` 覆盖），但不会提供文件系统、网络、凭据或 oracle 隔离，也不会
从 stdout 猜测 LSP telemetry；运行者必须自行隔离并在事后填充 events/manifest。

示例（默认只 dry-run，不启动 Agent）：

```bash
python3 experiments/lsp/runners/run-agent.py \
  --condition D --task-id LSP-001 \
  --task-file experiments/lsp/tasks/tasks.jsonl \
  --output-dir artifacts/demo
```

## 条件

主设计是 LSP capability × guidance 的 2×2，不把强 guidance 的收益误归因于 LSP：

```text
A  no LSP + no guidance
B  no LSP + equally strong navigation guidance
C  LSP + no guidance
D  LSP + the same guidance
```

每个条件都允许普通源码工具；LSP 结果必须记录 backend-valid/fallback/`server_starting`/
`empty_result`/error。
主 2×2 不会在 C/D 额外塞入“请优先用 LSP”的提示；如要研究这种策略，应另标为
exploratory guidance arm，不能把它并入 `C−A` 或 `D−B`。
