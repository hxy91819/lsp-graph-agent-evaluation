# 外部来源与证据等级

访问日期：2026-08-31。等级含义：`A`=同行评审/原始论文或官方规范，`B`=公开预印本/工程
报告，`C`=厂商或个人自测，`D`=观点/背景。外部数字保留作者口径，不当作本仓库复现实验。

## 直接 LSP/语义检索对比

| 来源 | 类型/等级 | 主要信息 | 限制 |
|---|---|---|---|
| [Xu, Does a Language Server Save Tokens for Coding Agents?](https://arxiv.org/abs/2608.13568)；[HTML](https://arxiv.org/html/2608.13568v1)；[code/data](https://github.com/agentconnect-md/lsp-vs-grep-token-study) | 预印本，B | 设计列出五臂（grep、LSP、both、forced-semantic、static repo-map），但该研究明确 arm E 未测试；强模型定位任务有 token tax，引用任务 precision 提升但不必带来 recall 提升或总成本改善，弱模型/高噪声切片可能翻正 | 初步样本、模型/仓库有限；代码/数据和每个 arm 需逐项核验 |
| [CircleCI, Why you should use LSP with Claude Code](https://circleci.com/blog/claude-code-lsp/) | 厂商工程报告，C | 大型 Vue 跨文件引用任务中，3 个任务×2 个模型、`LSP-prefer` 指导下，Opus 的 tool-output −31%/cost −3% 但总时长 +2%，Sonnet 的时长 −34%、cost −14%、tool-output −33% | 少量任务/模型，强提示，非独立审稿；是厂商正向边界，不能外推默认常驻 LSP |
| [Koppert, Does a Language Server Actually Help?](https://zackkoppert.com/posts/does-lsp-help-ai-coding-assistants/) | 个人工程自测，C | 动态大仓和小仓的方向不同 | 单次/未充分随机化，原始数据有限 |
| [Crux/SCIP vs grep](https://halv.ai/blog/crux-benchmark-deep-dive/) | 厂商自测，C | 在 django（约 34.4 万行）/sympy（约 77 万行）的 50 个只读 definition/caller/reference 问题、Codex CLI `gpt-5.6-sol` 单问题 session 中，Crux 48/50 vs vanilla 33/50；总 tokens +10.3%，tokens/correct −24.2%；无提示的三种 organic-adoption 试法分别为 0/40、0/10、0/10 | 仅一个 enhanced cell/model、Python-only、预构建 index 约 60s 未计入单题；有 routing sentence/MCP interface，非 raw LSP 或 patch outcome，厂商自测 |

## 采用、接口和因果审计

| 来源 | 类型/等级 | 主要信息 | 限制 |
|---|---|---|---|
| [JetBrains IDE-native search correction](https://blog.jetbrains.com/ai/2026/05/what-happens-when-you-give-agents-ide-native-seach-tools/) | 厂商博客（含 correction，C，非同行评审） | 初始“工具收益”被 shell 标签混淆；后续约 2,700 trajectories 中采用率和成本方向不稳定（部分模型不采用、采用时成本可能上升） | 特定 IDE/模型；不是 LSP 直接对照，不能作为 exact repeat |
| [The Devil Is in the Interface](https://arxiv.org/abs/2608.11386) | 预印本，B | 相同能力的工具接口形状会改变 Agent 行为 | 不专门测 LSP |
| [SWE-agent](https://arxiv.org/abs/2405.15793) | NeurIPS 2024，A | agent-computer interface 和简洁反馈影响 SWE 结果 | 不提供 LSP-vs-grep 因果估计 |
| [GitHub Next Repo Mind](https://githubnext.com/projects/repo-mind/) | 官方工程报告，C | 整体 SWE-bench-Pro resolution 44.97%→46.09%、pass² +4.7pp、pass³ +6.7pp；在“选择调用 LSP-like 工具”的 post-treatment 子集为 53.1%→59.2%（+6.1pp），采用率约 8%（Pro）/18%（Verified） | 这是包含语义检索、GraphRAG 和摘要的系统，不是 raw LSP 对照；子集数字有 selection bias，不能当 ITT；subagent wrapper 还引入额外开销 |

## 结构化上下文的正向边界

| 来源 | 类型/等级 | 如何使用 |
|---|---|---|
| [Monitor-Guided Decoding](https://arxiv.org/abs/2306.10763) | NeurIPS 2023，A | 说明把静态约束直接接入生成可有效；不是 optional raw LSP |
| [Typed Holes](https://arxiv.org/abs/2409.00921)；[PACMPL/OOPSLA 2024 DOI](https://doi.org/10.1145/3689728) | PACMPL/OOPSLA 2024，A | 说明把 typed context 深度接入生成可能帮助低资源语言 | 不是同类 coding-Agent 端到端 LSP 对照 |
| [Reinforcement Learning from Compiler and Language Server Feedback (RLCSF/Lanser-CLI)](https://arxiv.org/abs/2510.22907) | 预印本/系统设计，B | 提出 preview-first guarded mutation、rollback、可回放 bundle、selector 和过程信号；提供“价值可能来自 agent-native orchestration，而非裸 JSON-RPC”的可检验路径 | 未提供与本仓库同构的独立端到端 outcome 对照，不能写成已证实收益 |
| [RepoGraph](https://arxiv.org/abs/2410.14684) | ICLR 2025，A | repository-level code graph 作为插件在其基准设置中报告正向结果 | 具体方法、模型和接口与 raw LSP 不同，不能改写成 raw LSP 已有效 |
| [LocAgent](https://aclanthology.org/2025.acl-long.426/) | ACL 2025，A | graph-guided localization 说明结构化定位可能改善复杂仓库任务 | 定位 benchmark，不是 raw LSP 或统一 token/防错对照 |
| [CodeStruct](https://aclanthology.org/2026.acl-long.607/) | ACL 2026，A | AST entity 的 `readCode`/`editCode` action space 报告 Pass@1 +1.2–5.0%、多数模型 token −12–38%，CodeAssistBench accuracy +0.8–4.4%、cost 最多 −33% | 改变的是结构化读写动作空间，不是 optional raw LSP；数字沿用论文口径 |
| [Deep Agentic Search](https://arxiv.org/abs/2608.01507) | 预印本（under review），B | 在 SWE-QA 只读仓库问答中，论文报告 semantic search 65.2% vs deep agentic search 46.2%，且正确答案成本低于一半；handoff 失败占其失败的 41.8% | 非 LSP、非编辑/patch 任务；需按原始设置核验，不能外推到 coding outcome |
| [Code Isn't Memory](https://arxiv.org/abs/2606.22417) | 预印本，B | 三臂、三 seed 的固定 Agent harness 研究报告结构索引带来 localization/resolve 增益、无每 cell cost penalty，且相对 agentic-grep 的成本不劣 | 非统一 LSP 对照；摘要级数字，需核验公开 exclusion ledger 和结果库 |

## 后端、生命周期与验证

| 来源 | 类型/等级 | 主要信息 |
|---|---|---|
| [LSP specification](https://microsoft.github.io/language-server-protocol/) | 官方规范，A | 定义 JSON-RPC 能力、生命周期和同步；规范未规定语义完整性、recall、freshness 或任务成功 |
| [Editing Support for Software Languages: Implementation Practices in Language Server Protocols](https://doi.org/10.1145/3550355.3552452)；[作者 PDF](https://peldszus.com/wp-content/uploads/2022/08/2022-models-lspstudy.pdf) | MODELS 2022，A | 调查 30 个 server、14 种实现语言和 31 种目标语言/DSL；不同 server/语言的 feature 覆盖不一致 | 这是静态源代码实现分析，不是 Agent 行为/任务 outcome；Java server 全纳入、其余随机，样本并非代表性抽样；DOI 页面可能受访问限制，以作者 PDF/论文正文核验 |
| [LSPFuzz](https://arxiv.org/abs/2510.00532)；[ASE 2025 DOI](https://doi.org/10.1109/ASE63991.2025.00183) | ASE 2025，A | server 实现存在可测试的协议/健壮性缺陷 | 主要支持协议/崩溃风险，不直接测 semantic recall 或 Agent outcome |
| [gopls scalability](https://go.dev/blog/gopls-scalability) | 官方工程文章，C | 工程扩展性报告把 warm cache/长期 session 作为重要变量 | 不是短生命周期 coding-Agent 的直接成本或收益估计 |
| [TypeScript Repository Indexing](https://arxiv.org/abs/2604.18413) | 预印本，B | 在最多约 1.2M LOC 的 TypeScript 项目中比较 Compiler-API parser 与 Tree-sitter+LSP 索引，指出 per-symbol RPC/索引方式可能成为瓶颈 | 主要评估 parser/index 构建效率和解析测试，不是 LSP-vs-grep 或 Agent 的质量、Token、错误率/采用率结果；预构建索引成本与任务端到端收益未测 |
| [Impact of Providing an LLM with a Compiler](https://research.chalmers.se/en/publication/553123) | SANER 2026 论文，A | 该论文比较有/无 `gcc` 的 C 代码生成并报告 compiler feedback 的作用 | 不含 LSP 对照；“已有验证闭环可能压低 LSP 边际空间”只是本项目待测推论 |
| [TraceLab](https://syfi.cs.washington.edu/blog/2026-06-25-tracelab/) | 公开轨迹分析，C | 该样本约 4,300 sessions/55B tokens、433K tool calls 中 shell 类调用占主导 | 单实验室样本有项目/习惯偏差；支持的是 shell/tool loop 的观察，不直接证明 compiler/test 覆盖或 LSP 边际效用 |
| [Anthropic advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use) | 官方工程文章，C | 工具 schema/按需加载本身会消耗上下文，接口设计是成本变量 |

## 动态语言与静态图的边界

| 来源 | 类型/等级 | 主要信息 | 限制 |
|---|---|---|---|
| [PyCG: Practical Call Graph Generation in Python](https://arxiv.org/abs/2103.00587)；[ICSE 2021 DOI](https://doi.org/10.1109/ICSE43902.2021.00146) | ICSE 2021，A | Python 高阶函数、闭包和模块边可被近似恢复；作者报告 precision/recall 存在差距 | 这是静态 call-graph 生成/评测，不是 LSP 服务或 coding-Agent 端到端实验；不提供 Agent adoption、patch correctness、Token 或错误率证据，数字沿用作者设置 |
| [Static JavaScript Call Graphs: A Comparative Study](https://arxiv.org/abs/2405.07206)；[SCAM 2018 DOI](https://doi.org/10.1109/SCAM.2018.00028) | IEEE SCAM 2018，A | 多文件 Node 项目的工具覆盖和边集合不一致，说明动态边既有 semantic headroom 也有图不完整风险 | 这是静态 call-graph 工具比较，不直接测 LSP 或 Agent；不提供 Agent adoption、任务质量、Token/成本或防错 outcome |

外部来源可能更新或撤稿；任何新研究都应核对发布日期、raw data、模型/任务样本、
强制提示和成功定义，再决定是否进入主结论。
