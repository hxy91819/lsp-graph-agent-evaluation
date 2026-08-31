# 脱敏结果汇总

## 读表说明

- `B` 是不提供 Graphify 的 baseline，`G` 是 Graphify treatment；LSP pilot 使用
  `A`/`BG`，其中 `BG` 同时包含 LSP schema 和强 guidance。
- 总量、完成-only、中位数和配对差不是同一个 estimand；不要横向拼接。
- `input`/`output` 是供应商返回字段，`cache` 未返回时写 `unknown`，不从占位 0
  推导费用。
- 真实项目名、路径、SHA、原始答案和会话没有公开；`Repo-A` 等是稳定匿名标签。

## Graphify 轮次

| study_id | Repo-A/语言 | 设计与样本 | B 结果 | G 结果 | 主要差异 | 证据等级/结论 |
|---|---|---:|---|---|---|---|
| `gfx-early-python` | Python，大仓，早期约束轮 | 8 对；每格约 1 次 | fact 36/40；total 59/64；wall 1324s；input 3,574,960；output 109,842；critical 1 | fact 36/40；total 59/64；wall 1437s；input 3,076,645；output 132,962；critical 2 | 读命令 137→77，但 wall +8.5%、output +21% | 历史描述性；有单图/命令策略混杂，不支持纯 Graphify 因果 |
| `gfx-v2-python` | Python，v2 | 24/条件，48 run | completion 17/24；fact 82；wall median 201.8s | completion 11/24；fact 53；wall median 367.7s | wall median +82.2%；input −36.3%；output −9.1% | 流程较完整但失败/集成问题显著；按该轮规则 No-Go，不外推 |
| `gfx-v2-go` | Go，强类型仓 | 24/条件；仅 7/24 双完成 pair | eligible 14/24；完成-only wall median 172.2s；input 648,400 | eligible 15/24；wall median 198.3s；input 792,832 | G wall +15.2%、input +22.3%；质量中位数均 8/8（仅 29 个合规 final） | 低置信度 `No material benefit`；pair 覆盖不足 |
| `gfx-v2-rails` | Rails/动态 DSL | 24/条件；48 run | 48 个 run 均无可评分 final（40 schema、7 timeout、1 exit failure） | 同上，另有 treatment failure | 无法比较质量/critical error | `Inconclusive`；不能叫 Graphify 导致退化 |
| `gfx-legacy-ts` | 大型 TypeScript 项目，分层 scope | 首轮部分可比，重复裁决未完成 | 多个任务无有效答案 | 可比首轮任务 wall 均较慢；部分事实分 +1 | routing 4/4，但存在 CLI fallback/无效重复 | 历史 No-Go/不可判定混合；不进入统一 effect |
| `gfx-v3-go` | Go，v3 串行 48 run | 24/条件；11 个双方均成功的 pair | completion 13/24；总 wall 12,920.14s；shared-pair quality 7.77/8 | completion 20/24；总 wall 9,486.51s；quality 7.75/8 | 表面 completion +；shared quality 0 胜/11 平/0 负；截断 13/24→9/24；post-hoc wall 4 胜/7 负 | 初报 `Observed improvement`，经失败机制敏感性分析改为 `Mixed` |
| `gfx-v3-rails` | Rails/动态 DSL，v3 | 24/条件；完整 pair | fact median 5；total median 8；wall median 172.10s | fact median 4.25；total median 7.25；wall median 274.66s | wall +59.6%；质量下降方向 | `Observed regression`（该轮机器结论） |

### 如何读这张表

表中有正有负，且失败类型不同；它不支持把“图谱”当作单一、稳定的 treatment。
最合理的跨轮摘要是：**在已有强搜索/验证闭环的 Agent 中，没有观察到可稳定复制的
平均净收益；某些高噪声场景的局部收益值得单独路由测试。**

审计注：同一 v3 Go 材料还保留过一个更宽的 completed/adjudicated 评分账本（9 胜、
13 平、2 负）；它与上表“双方成功 pair”的 0/11/0 使用了不同筛选和评分分母，不能
互换。为避免制造精确 headline，公开结论只保留分母明确的 11-pair 结果，其余数字
视为未统一的敏感性账本。

## LSP pilot 结果

| 维度 | 观测 | 可解释范围 |
|---|---|---|
| 健康 smoke | 最小 `autoStart` 配置下、等待/探针后曾得到 symbols=8、definition、references=3、hover，退出 0 | 一次性 capability 证据；`autoStart` 本身不是 readiness gate，不是任务效用 |
| 自然 adoption | 无 guidance 几乎 0 次 | 工具在场不等于采用 |
| 强 guidance adoption | 读 10/10、写 2/2 有 LSP 相关尝试 | guidance 改变策略；BG 不是 LSP-only |
| 读任务 wall | A=4176s，BG=3823s；BG 6/10 快；均值差 −35.3s，median 差约 −17s | 顺序、缓存、server 温度和 guidance 未隔离，不能归因 |
| 读 usage | input +0.67%；output +13.43%；reasoning +18.76%；cacheRead +61.82% | 这组字段不显示输入/推理字段节省；字段 provenance 不完整，不能映射为总成本 |
| LSP 工具事件 | read 59、write 20；人工标记的语义样式候选 44/79 | 未逐 RPC 核验；不能写成 backend-valid 成功率 |
| 写任务 | 两条件 build/test 返回 0 | verifier 不能证明行为正确或残留消除 |

## 结果文件的公共数据契约

公开仓库不发布原始轨迹，但第三方可以用下面的 CSV 结构提交自己的结果：

```text
study_id,task_id,condition,repeat,status,quality,critical_error,
wall_seconds,input_tokens,output_tokens,reasoning_tokens,cache_read_tokens,
tool_result_tokens,adoption_attempted,backend_valid,fallback,server_starting,error_class
```

字段定义和合法值见 [`schemas/run.schema.json`](../schemas/run.schema.json)。
