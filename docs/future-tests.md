# 后续最值得做的测试

## 结论：先不扩大同质 pilot，优先做可识别的边界实验

继续重复同一种“强提示 + 单仓 + 每格一次”的测试，信息增益很低。若资源有限，建议
优先做公开 fixture 上的 2×2 factorial，并把后端能力、采用、检索和端到端结果分层。

## 最小可执行方案

1. **四臂**：A/B/C/D（见 [`methodology.md`](methodology.md)），同一 lexical baseline；
2. **任务**：每个 strata 至少 20–30 个 task cluster，每格至少 5 次 rollout；
3. **顺序**：随机/反平衡，cold 与 warm 分层，独立容器和 worktree；
4. **健康**：正式前通过 root/initialize/symbols/definition/references/hover/
   diagnostics，逐调用保存 backend-valid 记录；
5. **质量**：读题 precision/recall/F1 + 盲评；写题 hidden behavior/mutation/metamorphic；
6. **成本**：tokens-to-success，拆 input/output/reasoning/cache/tool-result/turns/wall；
7. **统计**：配对置换或 cluster bootstrap，预注册最小效应/等价区间；
8. **停止**：健康或覆盖不足则 `Inconclusive`，不选择性补跑；达到预注册样本后才解盲。

## 优先级最高的场景

| 优先级 | 场景 | 关键对照 | 预期能回答什么 |
|---:|---|---|---|
| 1 | 同名/注释/字符串噪声 | lexical vs semantic retrieval oracle | precision 提升是否转成 patch 正确率 |
| 2 | 高 fan-out 跨包 rename | location-only vs inline/batched references | LSP 是否漏改、工具输出如何影响成本 |
| 3 | 无地标 issue-to-symbol | guidance 与 capability 正交 | LSP 是否改变发现而非只加调用 |
| 4 | 动态 registry/反射/配置 | 有/无 compiler-test、静态图/源码 | 语义工具的盲区是否导致过度自信 |
| 5 | cold vs warm、短 vs 长 session | 一次启动 vs 复用 server | 索引成本能否摊销 |
| 6 | agent-native 批量/preview-guarded 接口 | raw JSON-RPC vs bundle/inline/edit guard | 价值来自信息还是接口形状 |

## 对 pi 的实际建议

在当前 pi 工作流中默认保持关闭或按需启用：

- 仅在目标语言 server 通过健康门、任务属于高噪声/高 fan-out/未知入口时临时启用；
- 首次查询失败、返回 fallback/starting/no-server 时立即退回 `rg` + 源码，不把空结果
  当“不存在”；
- 长会话或批量任务可预热 server，短派发任务不为一次 definition 支付复杂配置税；
- LSP 结果用于候选导航，最终 patch 必须经过编译器、测试和行为检查；
- 记录真实 adoption 和 backend-valid，而不是仅记录“工具已注册”。

只有在公开 fixture 的预注册 strata 中连续显示正向 ITT/等价性结果，才考虑默认启用。
