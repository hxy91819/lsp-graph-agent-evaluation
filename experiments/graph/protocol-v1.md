# Code-Graph Agent Evaluation Protocol v1

## 研究问题

在相同源码、任务、模型和验证闭环下，提供一个静态/语义代码图，是否比不提供图
改善任务完成、事实/patch 正确率、关键错误、tokens-to-success、wall 和资源成本？

## Treatment 定义

建议至少使用与 LSP 同构的四臂：无图/无 guidance、无图/等强 navigation guidance、
有图/无 guidance、有图/同 guidance。图条件必须冻结版本、构建参数、scope catalog、
索引 hash 和查询入口；各臂都可自由使用 `rg`、源码、编译器和测试。

不要设置单侧命令预算、首命令查图、最少源码读取或“图优先”硬性提示；否则测到的是
策略 bundle，而不是图 capability。

本文件是协议，不是可执行 benchmark：公开包没有 graph runner、scorer 或 hidden
verifier。外部 harness 必须实际切换有图/无图环境、挂载索引并隔离 oracle；仅填写结果
模板不能证明端到端收益。

## 图健康门

每个 scope 至少做两次构建，记录：文件覆盖、节点/边类型、规范化 hash、资源、网络、
正/负 probe、EXTRACTED/INFERRED 抽样和跨 scope bridge。INFERRED 边必须回查源码；
动态 import、配置、字符串 registry 和运行时行为单独标记。

## Agent 运行

- 题目在图构建和正式 query 前冻结，不含图答案；
- scope 按仓库自然边界或官方建议制定，不按题目定制；
- 每个 task-condition 至少 5 次，顺序随机/反平衡，cold/warm 分层；
- 保留所有 attempts、失败、timeout、schema 违规和 non-adoption；
- 端到端评分使用独立 oracle、隐藏行为测试和盲评；图 query 计数只作中介观察。

## 一次性成本

full build、增量更新、索引存储和 server warm-up 单独报告；任务 wall 不把一次性
构图摊给每个 run，也不能为了报回本而忽略资源峰值。

若配置允许 source fallback（例如 `experiments/graph/configs/graph.example.json`），fallback 必须单独记为
`fallback`/`error_class`，不能计入 `graph_backend_valid` 或“有图”成功采用。

## 报告模板

```text
study_id,scope,task_id,condition,repeat,status,quality,critical_error,
wall_seconds,input_tokens,output_tokens,reasoning_tokens,cache_read_tokens,
graph_attempted,graph_backend_valid,graph_result_bytes,fallback,error_class
```

上述图专用字段是外部 harness 的记录模板；公开仓库没有对应的 graph-specific schema 或
validator。请不要把填好这行 CSV 当作图结果已通过独立校验。
