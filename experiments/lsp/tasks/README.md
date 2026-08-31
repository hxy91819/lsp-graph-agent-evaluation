# 任务与 oracle

`tasks.jsonl` 给答题 Agent；`oracle.jsonl` 只给独立评分器。每行都是一个独立 JSON
对象，便于随机化、hash 和逐任务审计。公开仓库把 oracle 一并发布是为了透明，实际
实验必须把它放在 Agent 不可见的挂载中。

任务刻意混合：已知地标、同名/噪声、一个可控的小型高 fan-out 示例、未知入口、动态
registry 和行为编辑。这里的 fan-out 只是机制演示，不代表生产仓库规模。
公开 oracle/参考 hidden test 仅用于复核契约；正式盲测须由外部 scorer/harness 隔离，
本目录不提供自动评分器。
不要因为 LSP 在某一类任务表现好，就删除其他 strata。
