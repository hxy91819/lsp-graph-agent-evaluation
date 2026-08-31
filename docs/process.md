# 实验过程：从“图谱应该有用”到可审计的负结果

本页保留过程中的决策和失败，因为它们本身是可复现性材料。项目名、业务符号、
主机路径和会话 ID 已移除；数字只引用已脱敏的聚合结果。

## 阶段 0：提出假设

最初假设是：结构化的符号/调用图可以减少 Agent 的源码探索、输入 Token 和漏改，
特别适合大型仓库。于是先用 Graphify 做小规模 A/B：同题、同模型、同仓库，
一组不装图，一组按当时的“graph-first + 少量源码读取”提示运行。

## 阶段 1：早期 Graphify 试点

早期试点观察到源码读取命令减少、输入字段减少，于是短暂得出“省 Token”的印象。
随后拆分 input/output/cache，发现输入减少伴随 output 增长，且任务总墙钟没有下降。
图的 INFERRED 边还出现假行号和影响面遗漏。这个阶段的主要产物不是正向结论，而是
以下规则：

1. 不把工具调用数当作结果；
2. 不把 input 总量当作费用；
3. 不允许 treatment 单方面限制调查次数；
4. 图边必须回查源码，动态事实不能由静态图代替。

## 阶段 2：多仓库与统一协议

为检验“也许只是语言/仓库类型不合适”，试验扩展到 Python、Go、Rails/动态 DSL
和大型 TypeScript 项目。过程中暴露了几类比工具本身更严重的问题：

- 输出 schema 没有在正式模型/入口上校准，出现整轮“答案写了但机器不收”；
- timeout、重跑和目录复用在观察结果后改变，造成选择性终点风险；
- 不同仓库的 prompt、scope、命令限制和评分口径不一致；
- 结果散落在项目目录，缺完整 manifest、版本和失败账本；
- 并发/共享缓存让 wall 和 token 难以解释。

因此早期跨仓数字被保留为 `historical`，不再合并成一个总体 effect。

## 阶段 3：Graphify v2/v3 统一评测

后续协议固定了：完整 treatment、同题同 prompt、自由 fallback、无命令预算、
固定模型和 timeout、失败进分母、独立盲评、一次性建图成本单列、原始/派生数据分离。
这一步显著提高了流程质量，但结果仍然异质：Go v3 的表面完成率优势在 shared-success
质量和失败机制敏感性分析后变成 `Mixed`；Rails v3 显示退化；Go v2 为低置信度
`No material benefit`；另一轮因 schema 全军失败只能 `Inconclusive`。

关键经验是：一个更好的图健康门只能证明“地图存在且部分边正确”，不能证明 Agent 会
采用它、会理解它，或会因此写出更好的 patch。

## 阶段 4：pi + LSP 健康和 adoption 试验

随后把 LSP 接入 pi，先做独立健康 smoke，再观察自然 Agent 行为：

1. 冷启动时曾看到 tree-sitter fallback、server starting 和 no-server；
2. 只加项目级 `autoStart` 并确保 gopls 在 `PATH` 后，已知位置的 symbols/
   definition/references/hover smoke 稳定返回；
3. 自然任务中工具在场但几乎不被调用；
4. 将强 LSP 指导放入用户提示后，调用率显著上升，证明“可用性”和“采用”是两件事；
5. 读写 pilot 没有观察到可归因的质量、Token 或防错改善。

正式 pilot 仍有 guidance、固定顺序、近似每格一次、非盲评分和后端分类不完整等问题，
所以它是 adoption/可行性 pilot，而不是最终因果试验。

## 阶段 5：红队审计与收口

在写结论前逐项审计了工具注册、denylist、后端标记、prompt 字节、manifest、缓存、
写入 verifier 和评分器。审计撤回了几句过强表述：

- “44/79 都是 gopls 有效返回”改成“人工标记为语义样式候选，未逐 RPC 证明”；
- “A 是严格 no-LSP”改成“排除清单有遗漏，A 不能称严格 no-LSP”；
- “BG 快/省 token”改成“原始数字受顺序、cache 和 guidance 混杂”；
- “写入均正确”改成“build/test 通过，行为验收不足”；
- “只剩动态语言是唯一边界”改成“动态语言只是尚未覆盖的边界之一”。

最终公开结论因此收敛为范围命题：在已有搜索和验证闭环的强 Agent 中，raw LSP/
图谱的平均净增量很小且不稳定；不宣称所有 Agent、语言或任务都无用。

## 可迁移的过程性检查表

启动任何新轮前，第三方 Agent 应逐项记录：

- 研究问题、estimand、主/次要终点和最小效应/等价区间；
- source commit、依赖、模型、seed、prompt bytes、schema 和 runner hash；
- baseline/treatment 唯一差异及 capability/guidance 是否拆开；
- server health、backend、fallback、server_starting、空结果、错误和重索引；
- 随机化/反平衡、冷/热策略、隔离 worktree/container、资源快照；
- 每次尝试（包括失败、超时、重试、superseded）唯一 ID 和完整状态；
- 质量 oracle、盲评、行为/隐藏测试和 raw-vs-normalized 输出；
- input/output/reasoning/cache/tool-result token 分栏及覆盖率；
- 预先声明的停止、重试和报告规则。
