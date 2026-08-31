# LSP 与代码图谱对 Coding Agent 的端到端评测

这是一个面向 coding-agent 研究者的脱敏、可复核评测包。它整理了一组真实
Agent 试验中最有用的过程证据、结果统计、失败复盘和后续协议，回答一个很窄
但容易被混淆的问题：

> 在已经会用 `rg`/`read`、编译器和测试的现代 coding Agent 中，额外提供 raw
> LSP 或代码图谱，是否带来可重复的质量、耗时、Token 或防错收益？

## 先看结论

在本项目覆盖的工作区（强模型、静态类型代码、短会话、已有 shell 搜索和
编译/测试闭环、任务通常有明确地标）内，**没有观察到 raw LSP/Graphify bundle
带来的稳定、可归因的端到端收益**。调用次数下降、语义查询返回正确、或输入
Token 偶尔减少，都没有自动转化为更高的 patch 正确率、更低的总成本或更少的
关键错误。

这不是“LSP 对所有 Agent 都没用”的证明。它是一个范围受限、尚未看到稳定可归因收益的
负结果；“适用范围窄”是当前部署工作假设：高词法
噪声、高 fan-out 重构、未知入口、动态语言/运行时注册、弱模型、长期 warm
session，以及把语义关系直接嵌入编辑/解码的 agent-native 设计，仍可能有明显
价值。请先读 [`docs/findings.md`](docs/findings.md) 和
[`docs/limitations-and-errata.md`](docs/limitations-and-errata.md)。

## 公开内容与不可公开内容

公开仓库只保留：

- 脱敏后的过程时间线、结果聚合和证据等级；
- 可公开的实验协议、任务模板、JSON schema 和统计口径；
- 一个自带基础测试和参考行为契约的 MIT Go 多包 fixture，覆盖同名符号、注释/字符串噪声、
  高 fan-out、动态 registry 和行为级验收；
- 不依赖任何密钥的校验、汇总和运行包装脚本；
- 给 GPT Pro 的独立研究提示词和外部文献清单。

原始私有仓库、会话 JSONL、提示词/答案全文、绝对路径、内部服务标识、图文件、
第三方 wheel/venv 和供应商凭据**不在仓库中**。因此公开包可以复现协议、fixture
和分析，而不能凭空复现私有仓 pilot 的每一字节；这一区别在
[`docs/reproduction.md`](docs/reproduction.md) 中明确记录。
本仓库也不分发或断言某个 pi 版本当前是否内置 LSP；历史 pi adapter 只作为私有 pilot
的背景，公开 runner 是供应商无关的实验骨架。

公开题目和 oracle 是透明的研究材料，不是盲测隔离。要测端到端 Agent 效果，评测者
必须把 oracle、参考 hidden test 和其他条件结果放在 Agent 不可见的挂载中，并禁止
Agent 修改测试来“通过”验收；仓库 runner 不会自动完成这些隔离。

## 五分钟自检

```bash
git clone https://github.com/hxy91819/lsp-graph-agent-evaluation.git
cd lsp-graph-agent-evaluation
python3 scripts/validate_public_bundle.py
(cd fixtures/go-navigation && go test ./...)
python3 -m unittest discover -s tests -v
# 若修改了公开文件，发布前重新生成哈希清单
python3 scripts/write_public_manifest.py
```

只想验证本机语言服务器是否真正可用，可先运行离线 fake peer，或在本机安装后显式
运行 [`docs/lsp-health.md`](docs/lsp-health.md) 中的 `gopls` probe；健康结果不能替代
Agent 端到端 outcome 实验。

真实 LLM 运行是显式、手动和有成本的，不会在 CI 中执行。最小流程、环境变量
边界和失败分母见 [`experiments/lsp/README.md`](experiments/lsp/README.md)。

## 文档地图

| 文档 | 用途 |
|---|---|
| [`docs/findings.md`](docs/findings.md) | 一页结论、证据强度和适用域 |
| [`docs/results.md`](docs/results.md) | LSP 与多轮 Graphify 的脱敏结果表 |
| [`docs/process.md`](docs/process.md) | 从试点到统一协议的过程记录 |
| [`docs/methodology.md`](docs/methodology.md) | estimand、随机化、评分、失败分类 |
| [`docs/limitations-and-errata.md`](docs/limitations-and-errata.md) | 红队审计、算术纠正和撤回项 |
| [`docs/theory.md`](docs/theory.md) | 为什么“可用”没有变成“有用”的机制模型 |
| [`docs/future-tests.md`](docs/future-tests.md) | 下一轮最值得做的因果/等价性实验 |
| [`docs/reproduction.md`](docs/reproduction.md) | 从零复现实验的操作手册和 DATA CARD |
| [`docs/gpt-pro-research-prompt.md`](docs/gpt-pro-research-prompt.md) | 可直接交给 GPT Pro 的独立调研提示词 |
| [`docs/deepresearch.md`](docs/deepresearch.md) | 面向公开证据的 Deep Research 研究底稿 |
| [`docs/sources.md`](docs/sources.md) | 外部论文、报告和原始链接 |

## 许可与引用

代码、fixture、schema 和本仓库编写的文档按 MIT 许可证发布。外部论文、产品
名称和第三方报告仍受各自许可证/版权约束；请引用原始链接。引用本仓库可使用
[`CITATION.cff`](CITATION.cff)。

最后更新：2026-08-31。结果是证据快照，不是对未来模型或工具版本的保证。
