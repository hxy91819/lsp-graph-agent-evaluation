# Graph task template

每个任务应同时提供给 baseline 和 graph 条件，并由独立 oracle 维护。以下是设计模板，
不是可直接执行的 runner 或 schema：

```yaml
task_id: GRAPH-XXX
stratum: unknown-landmark | high-fanout | dynamic-boundary | negative-fact
mode: read | write
prompt: "从行为或需求出发，不泄露预选 scope/符号。"
required_facts: []
allowed_evidence: []
hidden_verification: []
critical_errors: []
```

建议覆盖：跨 scope 调用链、同名符号、全量 impact、动态 registry/配置、文档/DSL 和
负事实。不要用图自身输出生成 oracle。
