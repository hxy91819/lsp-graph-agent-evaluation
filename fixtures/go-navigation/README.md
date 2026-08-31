# Public Go navigation fixture

这是一个原创、可公开的小型多包 Go 项目（当前约十几个 Go 文件、约三百行），不代表
任何生产代码。它是协议/健康门/行为验收的透明机制 fixture，不足以估计仓库规模效应。
它故意包含：

- `domain.Repository.Save` 的 interface/多实现/service/batch/test 多点引用；
- `Save` 在注释和字符串中的词法噪声；
- `worker.Registry` 的字符串 dispatch（静态语义工具的已知盲区）；
- 可执行行为测试，避免把“编译通过”误当作 patch 正确；`OrderService.Create` 初始
  故意保留一个错误包装 bug，供行为编辑题和不可见测试验收。

验证：

```bash
go test ./...
go run ./cmd/demo
```

任务与独立 oracle 在 `experiments/lsp/tasks/`。正式 Agent 运行时应把 oracle 和
`hidden-tests/` 放在不可见挂载；本仓库公开它们是为了让研究者复核验收逻辑。公开
fixture 自带的测试不包含 failing-notifier 的断言；该断言只在参考 hidden test 中，
否则 Agent 可以读到答案或修改测试，不能称为盲测。
