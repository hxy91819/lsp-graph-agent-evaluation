# 限制、红队审计与算术纠正

这页比漂亮的 headline 更重要。以下问题来自对原始 pilot 账本、脚本和运行现场的
逐项复核；公开仓库只保留脱敏后的问题类别，不公开私有路径或会话内容。

## LSP pilot 的关键限制

### 1. treatment 没有拆开

正式 BG 同时加入了 LSP 工具 schema 和强用户 guidance，A 也没有等强 navigation
guidance。因此可识别的最多是一个 bundle 的描述性差异，不是 LSP 主效应。自然
adoption 的 0→12/12 只说明提示能改变单一模型/任务的策略。

### 2. A 不是严格 no-LSP

原扩展实际注册 11 个唯一工具；排除清单把 `ast_search` 写成了不存在的
`code_search`，漏掉了 `lsp_code_actions`，且 code-actions 有重复注册。虽然观察到
A 没有显式 LSP 调用，但不能把它称为能力级严格 no-LSP。

### 3. backend-valid 没有逐请求证明

正式记录的 read 59 次、write 20 次 `lsp_*` 事件中，人工标记的语义样式候选为
44/79；其余包括 tree-sitter fallback、server starting、no-server、空结果和失败。
没有逐 RPC/server log 对照，因此 44/79 不是 gopls 成功率，也不能用来排除“工具未
就绪”解释。

### 4. 健康 smoke 与任务效用混淆

已知位置的 symbols/definition/references/hover 返回正确，只能证明 capability gate。
一次 adapter smoke 还改变了 thinking、工具列表和 warm-up 行为，不能作为正式 A/B
结果或纯可用性 ITT。

### 5. 顺序、缓存和隔离

读任务固定 A 先、BG 后；共享 checkout/home/server/cache，没有严格 syscall 或路径
审计。不同 run 的输入范围也不完全一致，不能用单个时间值做同范围比较。cacheRead
在 BG 更高约 61.8%，说明缓存不是可忽略噪声。

### 6. 质量与写入验收

读任务是非盲、近 ceiling 的手工事实计数；oracle 与生产 fallback 语义存在冲突。
写任务只做了两个 Go refactor，每条件 n=1；`build/test=0` 不是行为正确性。残留
检查会把合法第三方 SDK 同名方法报成错误，签名参数检查也没有验证值流。
此外，部分写入尝试修改了测试文件以适配改名/签名；在修改后的测试上运行
`go test` 不能证明基线行为仍然成立。正式复测必须冻结测试并使用不可见的行为测试、
mutation/metamorphic 检查，或明确禁止 Agent 修改测试。

### 7. 账本和提示字节

运行 INDEX 遗漏正式任务；环境文件的 timeout 字段陈旧；实际 guidance 拼接换行与
协议不一致；每次发送的 prompt 没有独立 hash。旧 harness 还使用 `set -e`，Agent
非零退出或 timeout 可能在写入 exit/status/verification 之前中断，破坏“失败进固定
分母”的契约；新 runner 必须先捕获退出码，再统一写 manifest。`extract` 做的是 JSON
parse/shape 检查，不是完整 schema 合规证明。

## 算术纠正

旧日志写过“BG 4 胜 6 负、median 变慢、总计 −9.6%”。按可追溯 metadata 重算的读题
配对差（BG−A，秒）是：

```text
[-707, -30, +100, -44, +206, +33, -192, -10, -24, +315]
```

均值 −35.3s、median −17s、标准差约 275s，粗略 t(9) 95% CI [−232,+161]s，
双侧 sign-test p≈0.754；6/10 配对更快，总和 −353s（−8.45%）主要由一个 −707s
离群差驱动。这个数字仍不能归因给 LSP，因为 guidance、顺序和缓存未隔离。

质量 headline 也有账本冲突：一份逐题列表合计 48.5/50，另一份日志写 47.5/50
与 48.0/50。公开报告因此只写“非盲、近 ceiling、不可用于效应估计”。

## Graphify 历史轮次的降级

- 早期轮次有单侧命令预算、graph-first 提示、单图偏离官方大仓建议；源码读取下降
  不能归因于 Graphify。
- 某些 v2 轮次出现 schema 全军失败、timeout、无 final 或 pair 覆盖不足；不能把
  失败样本删除后宣称质量提升。
- Go v3 的机器标签是 `Observed improvement`，但截断失败率、质量分母和 token
  覆盖不完整；shared-success 质量 0/11 胜、0/11 负，post-hoc 敏感性分析应读作
  `Mixed/low-confidence signal`。
- 同一轮另有较宽 completed/adjudicated 账本记为 9 胜、13 平、2 负；它不是 11 个
  shared-success pair 的同一分母。两者不得拼接或挑选 headline，公开表只保留已注明
  分母的数字。
- Graphify 图的 INFERRED 边存在源码反例；静态图不能替代动态注册、配置和运行时事实。

## 明确撤回的句子

以下说法不应出现在最终文章中：

1. “LSP 对 Agent 没有端到端收益”——应改为“在该 bundle/题型/运行条件下未观察到
   可归因增益”；
2. “A 是严格无 LSP”——排除清单有遗漏；
3. “44/79 是 gopls 有效返回”——缺少逐请求 backend 证据；
4. “写任务四次都正确”——只有有限 build/test，且 verifier 有已知缺陷；
5. “定位一定不是瓶颈”——这是待检验机制假设，不是中介测量结果；
6. “动态语言写入是唯一剩余边界”——样本覆盖不足，不能排他推断。

## 公开数据的复现等级

| 等级 | 能复现什么 | 状态 |
|---|---|---|
| A | clone 后校验本仓库文档、schema、fixture 和已提交聚合表 | 完整 |
| B | 用公开 fixture、自己的 Agent/API 和协议重跑新实验 | 支持，结果会因模型/版本变化 |
| C | 精确重跑内部 pilot 的源码、会话和每个 token | 不提供；私有源与原始会话未公开 |
