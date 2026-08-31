# 时间线（脱敏版）

| 阶段 | 发生了什么 | 留下的可迁移经验 |
|---|---|---|
| 动机 | 假设代码图能减少探索 Token、提升影响面判断 | 先定义端到端终点，不从工具调用数开始 |
| Graphify 早期轮 | 观察到源码读取下降、输入字段下降；随后发现 output/wall/错误没有同步改善 | input/output/cache 必须分列；图边要回查源码 |
| 多仓扩展 | 不同仓库的 scope、命令预算、prompt、schema 和评分不一致；部分轮次全军失败 | 跨仓数字不能混合；失败不能事后删除 |
| 统一 v2/v3 | 固定 treatment、prompt parity、无命令预算、失败分母、盲评和 manifest | 机械门禁比叙事承诺可靠；构图成本单列 |
| LSP health | 冷启动出现 fallback/`server_starting`；显式 known-position probe 在预热后成功 | health gate 只证明 capability，不证明任务收益 |
| LSP adoption | 无 guidance 几乎不调用，强用户 guidance 后调用明显增加 | availability、adoption、效用是三个 estimand |
| LSP formal pilot | A/BG 顺序固定、guidance 与 schema 绑定、n≈1；原始 wall/token 未显示稳定收益 | 只能做描述性 bundle 观察，不能声称纯 LSP 因果 |
| 红队收口 | 发现 denylist 漏项、backend 分类未核验、评分/写入 verifier/账本缺口和算术错误 | 公开结果必须并列 errata、反证和适用范围 |
