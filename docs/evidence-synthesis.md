# 外部研究综合：为什么结论通常是条件性的

这不是系统综述；它是截至 2026-08-31 的定向证据地图。证据等级和链接见
[`sources.md`](sources.md)，这里强调与本地 pilot 的可比性。

## 直接对照证据

### Xu：最接近问题的公开测量

Xu 的预印本把 `tokens-to-success` 和 LSP-vs-lexical 分离，使用多臂设计区分 grep、
LSP、两者和强制 semantic。其摘要报告：符号明确的 localization 上强模型可能多耗
Token；reference 任务 precision 提升不必带来 recall 提升或成本改善；在弱模型或高噪声
切片观察到翻正迹象（不是普遍定律）；rename 还涉及 comments/strings 这类 LSP 语义
边界外目标。

可借鉴的是 estimand 和失败模式，不是把一组预印本数字当普遍常数。需要阅读公开 code/data
验证样本、处理和脚本后再引用细节。

### JetBrains：标签/接口混淆的警示

JetBrains 初始文章把 shell 调用显示成 IDE-native search，后续 correction 回看 raw trace
后撤回因果解释。扩展测试中，模型有时不调用工具；调用工具的配置也可能增加成本。
这与本地 pilot 的“工具在场但不采用”相呼应：adoption 是中介，不能代替 treatment effect。

### CircleCI 与其他工程自测：正向边界

CircleCI 在大型 Vue 跨文件引用任务中使用 `LSP-prefer` 指导；它报告 Opus 的工具输出/成本
下降但总时长略升，Sonnet 的时长、成本和工具输出均下降。这是一个厂商、小样本、强提示的
正向边界。JetBrains 的 Java/Kotlin/IDE-search 叙述则
必须以 correction 后的 raw trace 为准，初始 shell/IDE 标签混淆使原先的因果 headline
失效。总体上，这些材料说明“在特定边界有用”值得测量，不能证明 raw LSP 默认常驻有用。

## 邻近研究如何帮助解释

- SWE-agent 等工作说明 agent-computer interface 和反馈粒度会改变结果；这支持把 schema、
  输出格式和 orchestration 当作变量，而不是只比较 server 是否存在。
- RepoGraph、LocAgent、CodeStruct、Repo Mind 和 Deep Agentic Search 说明结构化检索
  或全局上下文可能有价值，但多数不是 LSP，也不隔离 guidance、索引和动作空间。
- Monitor-Guided Decoding、Typed Holes 和 compiler-feedback 工作把约束直接接入生成或
  验证（其中部分并非 coding-Agent 端到端任务）；它们是“深度集成可能有效”的反例，
  不是 optional JSON-RPC 的证据。
- Lanser-CLI 的预印本进一步把 LSP/编译器结果包装成可回放的 selector、bundle、preview/
  guarded/staged edit 和过程信号；这是“接口/编排形状可能是 treatment”的正向假设，不能与裸 LSP
  availability 混为一谈。
- LSP implementation/LSPFuzz/gopls 文献说明 server feature 覆盖、生命周期、缓存和
  协议健壮性是独立风险；LSPFuzz 主要支持协议/崩溃风险，不等于证明 semantic recall
  错误；协议本身也不承诺任务级 recall、freshness 或 patch correctness。

## 统一机制解释

外部证据和本地观察可以用同一 DAG 表示：

```text
task complexity ─┐
model capability ─┼─> adoption ─> backend-valid evidence ─> reasoning/edit ─> validation ─> outcome
session/cache ────┘       ^                  ^                       ^
               capability/guidance      server health            compiler/test overlap
```

`task complexity`、模型、cache 和 session 同时影响路径和结果；若不随机化/分层，不能把
“调用了”解释为“调用导致”。

## 与本地 regime 的对应关系

| 外部发现 | 本地对应 | 结论 |
|---|---|---|
| lexical search 在明确符号上便宜 | 任务地标较多，`rg/read` 已熟练 | 可能压低 LSP 的定位增量 |
| semantic precision 可提高 | smoke/部分人工标记显示语义样式结果 | 不等于 recall、行为正确或总成本下降 |
| 工具 adoption 依赖模型和提示 | 无 guidance 几乎不调用，强 guidance 后上升 | 需 2×2 拆 capability/guidance |
| server warm-up/index 成本重要 | 冷启动曾出现 starting/fallback | 短 session 不应套用长 IDE 会话结论 |
| 深度集成有正向反例 | compiler/test、批量/内联、edit guard | 应评估 agent-native 形状，而非否定语义信息 |
