# 外部来源与证据等级

访问日期：2026-08-31。等级含义：`A`=同行评审/原始论文或官方规范，`B`=公开预印本/工程
报告，`C`=厂商或个人自测，`D`=观点/背景。外部数字保留作者口径，不当作本仓库复现实验。

## 直接 LSP/语义检索对比

| 来源 | 类型/等级 | 主要信息 | 限制 |
|---|---|---|---|
| [Xu, Does a Language Server Save Tokens for Coding Agents?](https://arxiv.org/abs/2608.13568)；[code/data](https://github.com/Poytr1/lsp-vs-grep-token-study) | 预印本，B | 五臂 LSP/grep 设计；强模型定位任务有 token tax，引用任务 precision 提升但 recall/成本不必改善；结论条件性 | 初步样本、模型/仓库有限；代码/数据需逐项核验 |
| [CircleCI, Why you should use LSP with Claude Code](https://circleci.com/blog/claude-code-lsp/) | 厂商工程报告，C | 大型 Vue 高噪声引用遍历中，强制 LSP 的时间/工具输出较低 | 少量任务/模型，强提示，非独立审稿 |
| [Koppert, Does a Language Server Actually Help?](https://zackkoppert.com/posts/does-lsp-help-ai-coding-assistants/) | 个人工程自测，C | 动态大仓和小仓的方向不同 | 单次/未充分随机化，原始数据有限 |
| [Crux/SCIP vs grep](https://halv.ai/blog/crux-benchmark-deep-dive/) | 厂商自测，C | 结构索引在部分任务减少检索 | 单模型/任务和接口选择可能混杂 |

## 采用、接口和因果审计

| 来源 | 类型/等级 | 主要信息 | 限制 |
|---|---|---|---|
| [JetBrains IDE-native search correction](https://blog.jetbrains.com/ai/2026/05/what-happens-when-you-give-agents-ide-native-seach-tools/) | 厂商博客（含 correction，C，非同行评审） | 初始“工具收益”被 shell 标签混淆；后续约 2,700 trajectories 中采用率和成本方向不稳定（部分模型不采用、采用时成本可能上升） | 特定 IDE/模型；不是 LSP 直接对照，不能作为 exact repeat |
| [The Devil Is in the Interface](https://arxiv.org/abs/2608.11386) | 预印本，B | 相同能力的工具接口形状会改变 Agent 行为 | 不专门测 LSP |
| [SWE-agent](https://arxiv.org/abs/2405.15793) | NeurIPS 2024，A | agent-computer interface 和简洁反馈影响 SWE 结果 | 不提供 LSP-vs-grep 因果估计 |
| [GitHub Next Repo Mind](https://githubnext.com/projects/repo-mind/) | 官方工程报告，C | 结构化全局上下文总体增益小、调用子集可能增益较大 | adoption selection bias，非 LSP 专项 |

## 结构化上下文的正向边界

| 来源 | 类型/等级 | 如何使用 |
|---|---|---|
| [Monitor-Guided Decoding](https://arxiv.org/abs/2306.10763) | NeurIPS 2023，A | 说明把静态约束直接接入生成可有效；不是 optional raw LSP |
| [Typed Holes](https://arxiv.org/abs/2409.00921) | 预印本，B | 说明生成时 typed context 可能帮助低资源语言 |
| [RepoGraph](https://arxiv.org/abs/2410.14684)、[LocAgent](https://aclanthology.org/2025.acl-long.426/)、[CodeStruct](https://aclanthology.org/2026.acl-long.607/) | 论文，A/B | 结构化检索/动作空间可能改善定位；不能改写成 raw LSP 已有效 |
| [Deep Agentic Search](https://arxiv.org/abs/2608.01507) | 预印本，B | 语义检索和 agentic grep 的任务依赖性 | 非 LSP 专项，需看原始设置 |
| [Code Isn't Memory](https://arxiv.org/abs/2606.22417) | 预印本，B | 持久结构索引的正向假设 | 初步、非统一 LSP 对照 |

## 后端、生命周期与验证

| 来源 | 类型/等级 | 主要信息 |
|---|---|---|
| [LSP specification](https://microsoft.github.io/language-server-protocol/) | 官方规范，A | 定义 JSON-RPC 能力、生命周期和同步；不保证语义完整性、recall、freshness 或任务成功 |
| [Editing Support for Software Languages: Implementation Practices in Language Server Protocols](https://doi.org/10.1145/3550355.3552452)；[作者 PDF](https://peldszus.com/wp-content/uploads/2022/08/2022-models-lspstudy.pdf) | MODELS 2022，A | 调查 30 个 server、14 种实现语言和 31 种目标语言/DSL；不同 server/语言的 feature 覆盖不一致 | DOI 页面可能受访问限制；以作者 PDF/论文正文核验 |
| [LSPFuzz](https://arxiv.org/abs/2510.00532) | 预印本，B | server 实现存在可测试的协议/健壮性缺陷 | 主要支持协议/崩溃风险，不直接测 semantic recall |
| [gopls scalability](https://go.dev/blog/gopls-scalability) | 官方工程文章，C | warm cache/长期 session 对扩展性很重要 |
| [TypeScript Repository Indexing](https://arxiv.org/abs/2604.18413) | 预印本，B | per-symbol RPC/索引方式可能成为瓶颈 |
| [Impact of Providing an LLM with a Compiler](https://research.chalmers.se/en/publication/553123) | SANER 2026 论文，A | 编译器反馈能改善代码生成，说明验证闭环会改变 LSP 的边际空间 |
| [TraceLab](https://syfi.cs.washington.edu/blog/2026-06-25-tracelab/) | 公开轨迹分析，C | Agent 工具调用中 shell/build/test 占比高；支持“验证闭环已存在”的背景判断 |
| [Anthropic advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use) | 官方工程文章，C | 工具 schema/按需加载本身会消耗上下文，接口设计是成本变量 |

## 动态语言与静态图的边界

| 来源 | 类型/等级 | 主要信息 | 限制 |
|---|---|---|---|
| [PyCG: Practical Call Graph Generation in Python](https://arxiv.org/abs/2103.00587) | 论文/预印本，B | Python 高阶函数、闭包和模块边可被近似恢复，但 precision/recall 并不完美 | 不是 coding-Agent 端到端实验；数字沿用作者设置 |
| [Static JavaScript Call Graphs: A Comparative Study](https://arxiv.org/abs/2405.07206) | 论文/预印本，B | 多文件 Node 项目的工具覆盖和边集合不一致，说明动态边既有 semantic headroom 也有图不完整风险 | 不直接测 LSP 或 Agent outcome |

外部来源可能更新或撤稿；任何新研究都应核对发布日期、raw data、模型/任务样本、
强制提示和成功定义，再决定是否进入主结论。
