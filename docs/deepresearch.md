# Deep Research：raw LSP/代码图谱对 Coding Agent 的条件性效用

> 版本：0.1.0（证据截点 2026-08-31）
>
> 这是一份面向独立复核者的研究底稿，不是系统综述，也不是“LSP 永远无用”的宣判。
> 本地 pilot 的原始源码、会话和 provider 账单没有公开；所有本地数字都只能按本仓库
> 的脱敏聚合表和限制说明引用。

> **规模口径（必须区分）**：本仓库附带的 `fixtures/go-navigation` 是当前快照中仅有
> 十几个 Go 文件、约三百行代码的小型原创 fixture，主要用于协议、健康门和验收逻辑
> 演示；它不支持对大型仓库或 LOC 规模效应的外推。文中“约十万行 Go 仓库”及相关
> pilot 数字来自未公开的私有内部审计记录，公开包不含该仓库源码或原始会话，无法由
> fixture 独立复算。

## 摘要

本研究要估计的不是“LSP 查询是否比 grep 更聪明”，而是把 raw LSP 或代码图谱放进一个
已经会 `rg/read/build/test` 的 coding Agent 后，是否改变最终可验证结果：patch/事实
正确率、关键错误、漏改、tokens-to-success、墙钟和费用。

当前证据支持一个范围受限的判断：在 LSP pilot 所覆盖的强模型、静态类型代码、短生命
周期会话、题面地标较明确且存在编译/测试闭环的 strata 中，LSP schema 与 guidance
bundle 没有形成稳定、可归因的端到端净收益；由于缺少 LSP-only 对照，不能估计 raw
LSP 的独立增量。Graphify 多轮还包含 Python、Go、Rails/动态 DSL 等异质协议、失败
机制和不完整 pair，不能假定它们都属于同一 regime。因此在这批审计样本中尚未看到
可稳定归因的净收益；“边际收益小且适用范围窄”只能作为当前部署的工作假设，不能说
“对所有 Agent 没用”。

## 1. 研究对象和 estimand

把问题拆成五层，避免把中介当终点：

1. **Capability/health**：root、初始化、server、索引/缓存（若具体 server 需要）和
   请求是否可用；
2. **Adoption**：Agent 是否发起调用，调用是否真正到达目标后端，结果是否被答案引用；
3. **Retrieval**：definition/reference 的 precision、recall、F1、freshness、响应字节、
   重读和阶段耗时；
4. **Reasoning/edit**：工具证据是否改变问题分解、编辑范围、停止决策和验证选择；
5. **Outcome**：隐藏行为测试、patch correctness、critical error、tokens-to-success、
   turns、wall、CPU/RSS 和费用。

主结果必须是按随机分配条件计算的 assignment-level ITT。实际调用者通常是
post-treatment 子集，只能做 adoption/中介描述，不能直接当作工具的因果效果。

推荐的 capability × guidance 设计是：

| 条件 | LSP | 等强导航 guidance | 可识别差异 |
|---|---|---|---|
| A | off | off | lexical baseline |
| B | off | on | `B−A`：guidance 主效应 |
| C | on | off | `C−A`：无 guidance 下的 LSP availability |
| D | on | on | `D−B`：同 guidance 下的 LSP 增量 |

`D−C` 是有 LSP 时 guidance 的效应，交互是 `(D−C)−(B−A)`。强制 LSP、静态图、批量
摘要或 preview/guarded/staged edit 可以作为额外 treatment，但不能混进这四个差分。

## 2. 本地实验复盘

### 2.1 LSP pilot：证明了什么，没证明什么

> 数据边界：本节数字均来自私有内部审计的脱敏聚合/重算；原始会话、账单、逐 RPC
> 日志和真实仓库未公开，公开 fixture 无法独立复算这些数字。

健康 smoke 在最小项目级 `autoStart` 配置、语言 server 在 `PATH` 的条件下，曾返回
symbols、definition、references 和 hover。这是一次 capability gate；冷启动还出现过
tree-sitter fallback、`server starting` 和 no-server，说明配置/生命周期本身是测量对象。

自然任务中无 guidance 几乎不调用 LSP；加上强 LSP 指导后读题 10/10、写题 2/2 出现
LSP 相关尝试。这只说明 prompt/interface 会改变策略，不是“调用后更好”。

正式读 pilot 的可追溯重算：

| 指标 | A | BG（LSP schema + 强 guidance） | 解释 |
|---|---:|---:|---|
| wall 总和 | 4176s | 3823s | 固定 A→BG 顺序，cache/server 温度/guidance 混杂 |
| 配对差均值（BG−A） | — | −35.3s | 10 对；未做正式显著性检验的描述性范围跨 0，不能归因 |
| 配对差中位数 | — | −17s | 单个较大配对差实质影响总和（未做正式离群检验） |
| input | 452,338 | 455,375 | +0.67%；这组字段不显示输入节省，不能映射为总费用 |
| output | 89,847 | 101,914 | +13.43% |
| reasoning | 57,516 | 68,306 | +18.76% |
| cache read | 4,277,632 | 6,921,920 | +61.82%，与顺序/缓存差异相容，不能证明缓存污染 |

这里的 `BG` 不是 LSP-only：A 不是严格 no-LSP，denylist 有漏项；LSP 事件 59（读）+
20（写）中人工标记 44/79 为“语义样式候选”，没有逐 RPC/server log 证明为 backend-valid。
质量是非盲、近 ceiling 的人工事实计数，笔记间还有 47.5/50 与 48.5/50 冲突；写题每格
近似 n=1，部分测试在 patch 中被修改，`build/test=0` 不能替代冻结隐藏行为验收。

因此 LSP pilot 的正确标签是：**可用性与采用 pilot，带有描述性 outcome 信号；不是严格
因果试验，也不是等价性证明**。

### 2.2 Graphify 多轮：只做机制级综合

> 数据边界：本节数字均来自私有内部审计记录的脱敏聚合；原始会话、图索引和逐轮日志
> 未公开，公开 fixture 不能复算或替代这些结果。

脱敏汇总见 [`results.md`](results.md)。以下规模判断和 pilot 数字均来自私有内部审计
记录的脱敏聚合，不是公开 fixture 的实测结果；公开 fixture 仅用于第三方重跑协议，
不能用来支持对约十万 LOC 仓库的规模外推。早期 Python 轮看到源码读取/输入下降，但 output
和 wall 没有同步下降；v2 Python 完成率和 wall 方向不利；Go v2 pair 覆盖不足；Rails
轮出现 schema/timeout/无 final；Go v3 表面完成率 13/24→20/24、总 wall 下降，但双方
成功的 11 对质量为 0 胜/11 平/0 负（这是 post-treatment shared-success 子集，非 ITT），
且截断/失败机制和 token 覆盖不完整；表面完成率也与供应商输出截断分布差异同时出现，
可能受其影响但无法由公开材料独立核验，审计后从 `Observed improvement` 降为 `Mixed`；
Rails v3 则显示该轮的质量/墙钟退化。

这些轮次的 treatment、语言、scope、失败规则和接口并不完全相同，不能把它们拼成一个
“Graphify 平均提升/下降百分比”。最稳健的跨轮命题是：**检索动作或输入字段减少，
不自动等于端到端质量、成本、延迟和错误同时改善**。

## 3. 外部证据地图

### 直接 LSP/语义检索对照

- [Xu 的 LSP-vs-grep 预印本及公开 code/data](https://arxiv.org/abs/2608.13568)（[全文 HTML](https://arxiv.org/html/2608.13568v1)，[代码/数据](https://github.com/agentconnect-md/lsp-vs-grep-token-study)）：最接近
  本问题的多臂设计，将 `tokens-to-success`、precision/recall 和接口条件分开。其公开
  摘要及全文支持条件性结论：明确符号定位可能有 token tax，precision 提升不必带来 recall
  提升或总成本改善；摘要明确弱模型可能省 token，全文的高噪声切片也出现翻正迹象。必须把预印本和其 raw data 的实际可核验
  范围写清楚。
- [CircleCI 的 Claude Code/LSP 工程报告](https://circleci.com/blog/claude-code-lsp/)：
  大型 Vue 跨文件引用任务中的厂商正向边界；使用 `LSP-prefer` 指导，Opus 总时长略升而
  Sonnet 多指标下降。样本少、强 prompt、非独立审稿，不能外推默认常驻 LSP。
- [JetBrains correction](https://blog.jetbrains.com/ai/2026/05/what-happens-when-you-give-agents-ide-native-seach-tools/)：
  初始 shell 调用被标成 IDE-native search，后续 raw-trace 修正撤回原因果 headline；
  约 2,700 条轨迹显示采用率和成本方向不稳定。这是接口标签、adoption selection 和
  复核纪律的警示，不是 LSP 直接正/负对照。

### 工具接口和结构化上下文

- [SWE-agent](https://arxiv.org/abs/2405.15793) 与 [The Devil Is in the Interface](https://arxiv.org/abs/2608.11386)
  说明 agent-computer interface、反馈粒度和 schema 会改变行为；“提供同一能力”不等于
  “提供同一 treatment”。
- [Repo Mind](https://githubnext.com/projects/repo-mind/) 报告 resolution、pass²/pass³
  和调用 LSP-like 工具子集的正向数字，但整体系统还包含语义检索、GraphRAG 和摘要，
  工具采用率低且存在 selection bias；[RepoGraph](https://arxiv.org/abs/2410.14684)、
  [LocAgent](https://aclanthology.org/2025.acl-long.426/)、[CodeStruct](https://aclanthology.org/2026.acl-long.607/)
  和 [Deep Agentic Search](https://arxiv.org/abs/2608.01507) 的设计/动作空间也各不相同；后者
  还是 SWE-QA 只读问答而非 patch 任务。这些材料支持“结构化接口/检索在特定边界可能有效”，
  不能横向合并或改写成 raw LSP 已被证明有效。
- [Monitor-Guided Decoding](https://arxiv.org/abs/2306.10763)、[Typed Holes](https://arxiv.org/abs/2409.00921)
  和 compiler-feedback 研究把静态约束深度接入生成或验证，提供正向边界（其中部分并非
  coding-Agent 端到端任务），而非 optional JSON-RPC 的直接证据。
- [RLCSF/Lanser-CLI](https://arxiv.org/abs/2510.22907) 在设计层面提出 preview-first guarded
  mutation、rollback、可回放 bundle、selector 和过程信号；这是“语义信息深度接入值得
  测量”的机制路径，不是已证实的 Agent outcome，也不是裸 LSP availability 的因果证明。
- [Code Isn't Memory](https://arxiv.org/abs/2606.22417) 的摘要报告三臂/三 seed 固定 harness
  中结构索引的 localization/resolve 正向信号且无每 cell cost penalty；它仍是预印本、
  非 raw-LSP 对照，需核对其 exclusion ledger 和结果库。

### 后端、动态边和生命周期

- [LSP 规范](https://microsoft.github.io/language-server-protocol/) 定义协议生命周期和
  能力协商，但规范未规定语义 recall、freshness 或任务成功；[MODELS 2022 implementation
  practices](https://doi.org/10.1145/3550355.3552452) 展示 server/语言 feature 覆盖差异。
- [LSPFuzz](https://arxiv.org/abs/2510.00532) 支持协议健壮性/崩溃风险，不应被解释成
  semantic recall 错误率。
- [gopls scalability](https://go.dev/blog/gopls-scalability) 和 [TypeScript repository
  indexing](https://arxiv.org/abs/2604.18413) 说明 warm session、索引和 per-symbol
  RPC 可能决定成本；结合[编译器反馈研究](https://research.chalmers.se/en/publication/553123)，
  一个可检验的推论是已有验证闭环可能压低导航工具的边际空间；这不是该论文对 LSP 的直接估计。
- [PyCG](https://arxiv.org/abs/2103.00587) 和 [JavaScript call-graph comparative study](https://arxiv.org/abs/2405.07206)
  显示动态语言的静态边既有 headroom 也有不完整风险；这是边界机制证据，不是 Agent
  端到端 LSP 证据。

完整链接、证据等级和限制见 [`sources.md`](sources.md)。

## 4. 机制解释：为什么“可用”不等于“有用”

可以把净效用写成一个待估计的分解：

```text
ΔU = a · (V_new + V_error − C_query − C_reread)
     − C_setup − C_index − C_schema − C_recovery
```

`a` 是采用/有效采用概率；`V_new` 是相对 lexical baseline 的新增可用信息；`V_error`
是可归因的错误减少；`C_query`/`C_reread` 是查询和再次读源码成本。其余是启动、索引、
schema 和恢复成本。每项单位必须预注册，不能拿 tool bytes 直接当总 Token。

链条中任一点都可能断：

1. **Availability**：root/server/生命周期或具体后端不健康，可能得到 fallback、starting、
   空结果或过期结果；
2. **Adoption**：若模型已经能有效使用 `rg/read`，且题面有明确地标，调用 LSP 的预期
   收益可能小于 schema 和等待摩擦；这仍是待测假设；
3. **Evidence**：precision 高但 recall、动态边、字符串 registry、freshness 或完整
   fan-out 不足；
4. **Reasoning/edit**：工具回答的是 Agent 已提出的问题，不能自动发现遗漏值流、负事实
   或“是否应该修改”；
5. **Validation/outcome**：在覆盖到的范围内，编译器/测试可以捕获其覆盖范围内的失败，但行为、
   配置、运行时注册和测试覆盖外的回归仍需独立证据。

这也解释了“代码量不够大”不是充分解释（这是机制假设，尚未在公开包中做规模因果检验）。
私有内部审计记录中的约十万行 Go 仓库若有
明确符号、低有效词法噪声、
可靠 compiler/test 和短 session，词法搜索可能仍便宜；更有预测力的是有效噪声、fan-out、
入口未知度、动态边比例、验证缺口和 session 寿命的组合。

公开 fixture 只有小规模、刻意构造的多包结构，适合检验协议和验收边界，不足以验证上述
变量在大型真实仓库中的规模效应；不要把 fixture 的可复现实验结果外推成对私有审计
记录的独立复核。

## 5. 对 pi 的暂定部署建议

在当前证据和“减少配置/冷启动风险”的产品偏好下，建议暂时 **默认关闭、按需路由**；
这是一项可逆的部署建议，不是 LSP 无效的因果结论：

1. 只有任务被分类为高噪声/高 fan-out/未知入口，且目标语言 server 通过 root、initialize、
   known-position probe 后才打开；
2. 第一次返回 fallback、starting、no-server、空结果或错误时，明确标记 unavailable，
   立即退回 `rg` + 源码 + compiler/test；空结果不等于“没有引用”；
3. 长期 warm session、批量 references、源码内联结果、preview/guarded/staged edit 或 edit guard 可以
   单独评估；不要把这些接口收益统称为 raw LSP；
4. 所有写入最终经过冻结测试、行为测试或 mutation/metamorphic 检查；LSP 只做候选导航。

## 6. 最值得补的实验

如果要提升结论强度，优先做一个高信息增益正向控制，而不是重复同一种简单题：

- 小型公开 Go fixture 上做 A/B/C/D 2×2，条件顺序随机/反平衡，cold/warm 分层，独立 worktree/
  container；
- 该 fixture 只用于验证协议、健康门和机制方向，不作为大型仓库规模效应的证据；如要
  估计规模效应，另需公开且分层的大仓库样本。
- 任务 strata 包括同名/注释/字符串噪声、高 fan-out rename、未知入口、动态 registry、
  行为编辑；每 task-condition 至少 5 rollouts、每 cluster 至少 20–30 只是起始预算，
  最终数量应由预注册的 power/等价性分析决定；
- 健康门逐调用保存 backend、fallback、starting、empty、error、server id、index age；
- 读题用独立 precision/recall/F1，写题用不可见行为测试和 mutation/metamorphic；禁止
  Agent 修改测试来让验证通过；
- token 分拆 input/output/reasoning/cache/tool-result，主效率指标用 tokens-to-success，
  失败、timeout、schema invalid 和 provider error 留在固定分母；
- 预注册最小实际效应或等价区间，用配对置换/cluster bootstrap/混合效应模型；结果先判定
  `Inconclusive`、`Mixed` 或 `No material benefit`，再写文章。

会推翻当前范围结论的证据是：在多个语言/仓库、多个模型和完整覆盖下，LSP capability
在同等 guidance 的 `D−B` 或无 guidance 的 `C−A` 上稳定改善隐藏行为正确率、关键错误和
tokens-to-success，并且健康/采用/后端有效性链条均可核验。

## 可直接写进文章的短段落（约 300 字）

我们没有证明 LSP 对 coding Agent 普遍无用。现有试验更准确的结论是：在本 LSP pilot
与纳入的 Graphify strata 中，raw LSP/代码图谱没有形成稳定、可归因的质量、Token 或
防错收益估计；这不是零效应证明。LSP pilot 中，工具是否被调用主要由 guidance
决定，且 capability、server 健康、缓存和调用顺序没有完全隔离；Graphify 多轮也存在
失败机制、接口和任务分层差异。因此“输入字段减少”或“语义查询正确”不能直接等于
“Agent 更好”。更合理的产品策略是按噪声、扇出、入口未知度、动态边和 session 寿命
路由：短任务默认走搜索与验证闭环，高噪声/高 fan-out 或长期 warm session 再启用语义
工具，并用隐藏行为测试证明它真正改变了结果。
