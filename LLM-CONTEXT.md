# LLM context card

如果你是要分析本仓库的 Agent，请先读本文件，再按文件索引逐步打开证据。不要假设
仓库外存在可访问的私有 raw。

## 研究问题

在已会 `rg/read/build/test` 的 coding Agent 中，raw LSP 或静态代码图是否带来可重复
的质量、错误、Token、时间或费用收益？核心区分：capability、adoption、backend-valid
evidence、reasoning/edit、validation 和 outcome。

## 当前最稳结论

本地 pilot 是提示词驱动、样本很小的描述性研究；Graphify 多轮是异质的历史/正式混合。
在强模型、静态类型、短会话、地标明确的 regime 中没有观察到稳定可归因的净收益，但
不能推出 LSP 对所有 Agent 无用。高噪声、高 fan-out、未知入口、动态语言、弱模型、
长期 warm session 和 agent-native 集成仍是正向候选。

## 关键数字（仅作导航）

- LSP 读 pilot：A→BG wall 4176→3823s；BG−A 配对差均值 −35.3s、median −17s，
  但固定顺序/guidance/cache 混杂；input +0.67%，output +13.43%，cacheRead +61.82%。
- LSP 工具事件：读 59、写 20；44/79 只是人工标记的语义样式候选，未逐 RPC 证明。
- Graphify Go v3：表面完成 13/24→20/24；双方成功的 11 对质量 0 胜/11 平/0 负；
  后审计标签 Mixed，不能当作因果胜利。

## 必读文件

1. `docs/findings.md`
2. `docs/results.md`
3. `docs/limitations-and-errata.md`
4. `docs/methodology.md`
5. `docs/theory.md`
6. `data/claims.json`
7. `data/lsp-pilot-summary.csv`
8. `data/graph-studies-summary.csv`
9. `experiments/lsp/protocol-v1.md`
10. `docs/sources.md`

## 不能做的推断

- 不把健康 smoke 当任务收益；
- 不把不调用当调用后无效；
- 不把 guidance bundle 当 LSP 主效应；
- 不把 build/test 通过当行为正确；
- 不把 p>0.05 当零效应；
- 不把异质 study 合成单一总体分数。
