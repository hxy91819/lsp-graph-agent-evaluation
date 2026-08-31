# 研究结论与证据边界

## 一页结论

| 问题 | 判断 | 置信度 | 适用范围 |
|---|---|---|---|
| LSP 对 coding Agent 是否有用？ | **条件性有用；在 LSP pilot 覆盖的 strata 尚未形成稳定可归因的净收益估计** | 中-低（定性、未校准） | LSP pilot 的内部标签：强模型、短会话、静态类型仓、`rg/read/build/test` 已成熟、任务地标较明确；Graphify 另含异质 Python/Go/Rails 轮次 |
| 当前测试是否严谨？ | **后期 Graphify v3 新增了更严格的流程控制，但仍有覆盖/失败机制缺口；LSP pilot 是描述性 pilot，不是严格因果/等价性试验** | 高（审计判断） | 结论必须按轮次和数据覆盖拆开；置信度是审计者定性标签，不是统计置信区间 |
| 能否证明 LSP/图谱几乎没用？ | **不能证明普遍“没用”；本审计样本尚未显示稳定可归因收益，“适用范围窄”仍是工作假设** | 中 | 不能外推所有语言、模型、任务或长期 IDE 会话 |

最稳妥的文章句子是：

> 在本 LSP pilot 与纳入的 Graphify strata 中，没有形成能同时归因到工具、并稳定改善
> 质量、Token 或防错的估计；这不是零效应证明。raw LSP/图谱仍应按噪声、扇出、动态性、
> 模型能力和会话寿命路由。

## 本地证据支持什么

> 数据边界：下列 pilot/Graphify 数字是私有内部审计的脱敏聚合；原始会话、逐 RPC
> 日志和源代码未公开，公开 fixture 不能独立复算。

### LSP pilot（描述性）

- 健康 smoke 在一个 Go 工作区中确实返回过 symbols、definition、references 和
  hover；这证明“某个配置下后端可以工作”，不证明 Agent 任务有效。
- 无额外引导时，模型几乎不主动调用 LSP；强引导后读任务 10/10、写任务 2/2
  出现 LSP 相关尝试。这是 adoption/提示策略观察，不是 LSP 效果估计。
- 正式读任务近似每格一次，且 LSP 工具 schema 与强用户 guidance 绑定。重算的
  A→BG 墙钟为 4176s→3823s；BG 6/10 更快，均值差约 −35.3s、配对中位数约
  −17s，粗略配对区间跨过 0。固定 A→BG 顺序、缓存、服务器温度和 guidance
  混杂，不能把差异归因于 LSP。
- usage 重算为 input 452,338→455,375（+0.67%）、output 89,847→101,914
  （+13.43%）、reasoning 57,516→68,306（+18.76%）；cacheRead 4,277,632→
  6,921,920（+61.82%）。在这组 n=10、字段覆盖不完整且没有费用映射的数据里，观测
  字段不显示节省；不能据此证明总成本或 tokens-to-success 的零效应。
- 读任务手工分数接近 ceiling，且不同笔记存在 47.5/50 与 48.5/50 的矛盾；
  不发布一个未经独立 scorecard 复算的质量 headline。
- 写任务两条件都通过当前 `go build`/`go test`，但 verifier 有 SDK 同名误报和
  参数值流漏检；这只能说明编译/有限测试通过，不能说明 patch 语义正确。

### Graphify 多轮证据（脱敏汇总）

公开汇总中的描述性观察是：图查询或源码读取数量偶尔下降，但端到端质量、完成率、
耗时和成本没有稳定同时改善。最“漂亮”的 Go v3 结果在双方都成功的 11 个配对
任务中质量为 0 胜/11 平/0 负（post-treatment shared-success 子集，非 ITT）；表面完成率
优势与供应商输出截断分布差异同时出现，可能受其影响但无法由公开材料独立核验，事后
敏感性分析将标签改为 `Mixed`。其他轮次还出现命令预算不对称、schema 失败、
不完整 pair 和 Graphify 集成超出预注册范围等问题，不能合并成一个总体 effect。

详细数字见 [`results.md`](results.md)，每一行都标记了它是正式、历史、描述性还是
不可判定证据。

## 理论解释（不是额外实验事实）

LSP 的收益需要下面若干环节成立；任一环节都可能削弱或阻断最终效果：

`availability → adoption → backend-valid evidence → reasoning/edit → validation → outcome`

本 pilot 已观察到 availability 和（在强提示下的）adoption，但没有证明中间证据
稳定、被模型正确理解、改变编辑决策或降低隐藏行为错误。现代 Agent 的 `rg/read`
定位、编译器/测试反馈可能已经覆盖不少低成本事实；LSP 的启动、索引、RPC、schema、
重读和 stale 风险也可能吃掉剩余收益。这是待测的机制假设，需要下一轮 factorial 实验验证，
不能把它当作已证明的中介分析。

## 反例和适用边界

可能翻正的条件包括：

1. 同名、注释和字符串噪声很高，且任务要求完整 callers/implementations/rename；
2. 入口未知、跨包扇出很大，或没有可靠 compiler/test 反馈；
3. 弱模型、低资源语言、动态语言/反射/运行时 registry；
4. 长期 warm server、多仓索引，能摊薄启动和索引成本；
5. 结果以批量摘要、源码内联、稳定快照或 preview/guarded/staged edit 直接进入 Agent 工作流；
6. 语义约束被集成到 decoding、编辑保护或隐藏行为验收，而不是作为一个孤立的
   JSON-RPC 工具。

这些场景说明“raw optional LSP 在本地 regime 净增量小”与“结构化语义信息在别的
接口中可能有价值”可以同时成立。
