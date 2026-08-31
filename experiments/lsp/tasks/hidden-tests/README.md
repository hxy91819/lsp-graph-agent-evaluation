# Hidden-test examples

仓库提供了一个可复制的参考测试 `order_failure_test.go`。在真实盲测中，把它从私有
挂载复制到 fixture 的测试包后再执行，并确保 Agent 运行时不可见；若你修改了
`fixtures/go-navigation/go.mod` 的 module path，先按该文件同步替换参考测试中的 import。
公开仓库中的文件
用于让第三方复核验收逻辑，不应直接挂进答题 Agent 的工作区。
示例断言包括：

```text
Create persists the order before invoking a failing notifier.
The returned error wraps the notifier failure and preserves errors.Is.
```

这里不放可被 Agent 直接读取的完整答案或生产代码；它只是验收契约示例。
