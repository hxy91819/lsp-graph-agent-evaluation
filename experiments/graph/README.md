# 代码图谱复现实验入口

Graphify 的真实 wheel、图文件和私有仓库没有随本仓库发布。这里提供的是不绑定某个
供应商的协议和结果记录模板，允许第三方把 Graphify、SCIP、Repo Map 或自研图谱放在
同一条件框架下比较。

不要把“图构建成功”当作 Agent 收益；图健康、采用、关系证据和端到端结果必须分栏。
本目录没有 graph runner、scorer 或盲测 hidden verifier，克隆后不能直接得到端到端
Graphify benchmark。`experiments/graph/tasks/tasks.jsonl` 中的 `GRAPH-004` 只是任务与
评分契约模板；其具体顺序/错误包装断言仍须由外部
harness 提供不可见的行为测试、图开关、索引挂载和隔离，并把失败保留在固定分母。
历史 `data/graph-studies-summary.csv` 的 B/G 数字来自不同轮次的脱敏二臂记录，不是本
协议四臂的 capability 主效应估计；不要把它们直接解读为 `有图−无图` 的因果结果。
