# 给 GPT Pro 的独立 Deep Research 提示词

将下面整段和本仓库 URL 一起交给 GPT Pro。公开仓库不包含私有原始会话；如果模型
声称读到了不存在的 raw，请把它视为审计失败。

```text
你是一名严谨的软件工程实验研究者和 coding-agent infra 评审者。请基于本 GitHub
仓库以及联网检索，对“LSP/代码图谱是否真正帮助 coding Agent”做一次独立、可复核、
反方友好的 Deep Research。最终用简体中文写报告；研究截止日以执行日为准，但要把
2026-08-31 之后的新证据与仓库中的历史证据分开。

第一步先回传：你实际读取的仓库文件清单、外部 URL 清单、无法访问的材料。不得假装
访问私有 raw、原始会话或未公开源码。

## 必须回答

1. 对已经会用 grep/rg、read、编译器和测试的现代 Agent，LSP/raw code graph 在什么
   条件下改善 patch 正确率、关键错误、漏改、tokens-to-success、turns、wall 和费用？
2. 为什么工具“可用”但不被调用，或调用后没有端到端收益？区分 capability、adoption、
   backend-valid evidence、reasoning/edit、validation 和 outcome。
3. 当前仓库的本地 pilot 到底能支持哪些范围命题？逐项审计 treatment、denylist、后端
   健康、guidance、顺序/cache、样本、评分、写入 verifier、token 口径和隔离。
4. “私有 Go 仓不够大/任务太简单”是否合理？不要只看 LOC，要分析词法噪声、fan-out、
   入口未知度、动态边、题面地标、compiler/test 和 session 寿命。
5. 对 pi 一类短生命周期 Agent，应默认关闭、按需开启还是默认开启 LSP？给明确路由、
   健康门和 fallback 规则。
6. 代码图谱多轮结果与 LSP pilot 是否只能做机制级 synthesis？禁止把异质轮次合并成
   一个未经定义的总体分数。

## 先定义 estimand

分别评估：

- 后端 precision/recall/freshness/错误/延迟；
- 工具采用（attempted、backend-valid、answer-cited）；
- 检索过程（字节、tool-result tokens、turns、阶段时间、重读）；
- 端到端结果（hidden behavior、patch correctness、critical error、tokens-to-success）。

调用是 post-treatment 变量。主结果必须是 assignment-level ITT；调用者子集只能作为
中介或描述，不得当随机因果效应。

可使用并逐项测量：

NetΔ = adoption × (新增信息 + 错误减少 − baseline 检索成本)
       − setup/index − RPC/schema − context/re-read
       − stale/backend failure/recovery

## 仓库材料

至少读取：

- README.md
- docs/findings.md
- docs/results.md
- docs/process.md
- docs/methodology.md
- docs/limitations-and-errata.md
- docs/theory.md
- docs/future-tests.md
- docs/reproduction.md
- docs/sources.md
- experiments/lsp/protocol-v1.md
- data/claims.json
- data/lsp-pilot-summary.csv
- data/graph-studies-summary.csv

将每个本地数字列成核对表：文件/行、字段含义、可保留/降级/撤回、对因果识别的影响。
特别检查旧墙钟算术、质量账本冲突、44/79 backend-valid 过度解释、A denylist 漏项、
health smoke 与正式 outcome 混淆、写入 build/test 过度解释，以及 Graphify v3 的机器
标签与 post-hoc Mixed 结论。

## 外部检索优先级

优先读论文原文、官方技术报告、公开代码和 raw data，不只读搜索摘要。至少核查：

1. Xu, “Does a Language Server Save Tokens for Coding Agents?”, arXiv:2608.13568，
   及其公开 code/data；
2. JetBrains IDE-native search 的原文章、2026-07-29 correction 和后续 raw-trace；
3. CircleCI LSP/Claude Code 报告（明确厂商、小样本、强提示）；
4. SWE-agent 与 tool-interface/ACI 研究；
5. Repo Mind、RepoGraph、LocAgent、CodeStruct、Deep Agentic Search；
6. Monitor-Guided Decoding、Typed Holes 等深度集成反例；
7. MODELS 2022 LSP implementation practices、LSPFuzz、gopls scalability、LSP 规范；
8. compiler/test feedback 和真实 Agent tool-trajectory 研究。

对每项记录日期、类型（同行评审/预印本/官方报告/厂商自测）、语言/仓库、模型、任务数、
是否强制提示、冷/温状态、成功定义、token 口径、原始数据、限制和与本地 regime 的可比性。

## 反方和支持方都要认真对待

主动尝试推翻“平均净增量很小”的假设，至少测试：同名/注释/字符串噪声、高 fan-out
references/rename、未知入口、无可靠 compiler/test、弱模型、大 monorepo、长期 warm
server、批量内联结果、preview/guarded/staged edit 和 decoding-time 约束。

同时查错：semantic precision≠recall/patch correctness；tool bytes≠Agent 总 token；
调用子集≠ITT；guidance bundle≠LSP 本身；health smoke≠任务效用；p>0.05≠零效应。

## 若建议补测

先判断信息增益，不要机械“多跑几次”。若值得，使用 2×2：
A=off/off，B=off/guidance，C=on/off，D=on/guidance（前者为 LSP、后者为等强导航
guidance）。报告 `C−A`（无 guidance 下 LSP）、`D−B`（同 guidance 下 LSP）、
`B−A`（guidance 主效应）、`D−C`（开启 LSP 时 guidance）以及
`interaction=(D−C)−(B−A)`。随机/反平衡；cold/warm 分层；每 strata 20–30
task clusters、每 cell 至少 5 rollouts；完整 health/event manifest；读题 precision/recall/F1；
写题 hidden behavior/mutation/metamorphic；token 分栏；失败进分母；盲评；cluster bootstrap/
混合效应；预注册最小效应和等价区间。

## 输出结构

1. 一页结论：支持/不支持/尚不能判断 + 置信度和适用域；
2. 术语与 estimand；
3. 本地证据审计表；
4. 外部证据矩阵；
5. 因果链和净效用模型；
6. 正向反例/边界；
7. 当前严谨性判定（pilot/描述性/因果/等价性）；
8. 是否补测及冻结协议；
9. 对 pi 的默认决策和路由规则；
10. 300 字以内可直接写进文章的段落；
11. 参考文献、证据等级和“什么证据会推翻结论”的清单。

所有数量给直接 URL/文件证据；若只能访问摘要，标注“仅摘要核验”；预印本/厂商报告不得
标为同行评审 A；把理想样本量和当前预算分开；明确小样本、选择偏差和 raw 缺失。不能
访问的材料必须写“无法核验”，禁止补造 DOI、任务数、模型或本地数字。
```
