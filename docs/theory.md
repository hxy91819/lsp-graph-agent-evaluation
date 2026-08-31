# 为什么“接上 LSP/图谱”常常没有变成“Agent 更好”

## 一个可检验的净效用模型

把语义工具的净变化写成一个待估计的启发式分解（不是把不同单位直接相加的统计量）：

```text
ΔU = a · (V_new + V_error − C_query − C_reread)
     − C_setup − C_index − C_schema − C_recovery
```

其中 `a` 是采用/有效采用概率，`V_new` 是相对 baseline 的新增可用信息，`V_error`
是可归因的错误减少价值，`C_query`/`C_reread` 是调用和再次读源码的成本；其余项是
启动、索引、schema、失败恢复的成本。单位和权重必须在预注册中定义。这不是把负结果
合理化，而是列出可以逐项测量的中介：若 `a≈0`，或新增信息与 `rg/read/compiler/test`
高度重叠，理论收益自然接近零；若 server 经常 fallback 或模型不采信结果，净值还会为负。

## 链条在哪里断

`availability → adoption → evidence → reasoning/edit → validation → outcome`

### Availability

LSP 集成和具体 language server 通常需要正确的 root、初始化、server 进程和生命周期，
有些 server 还需要索引或缓存；LSP 协议本身并不规定索引、完备性或特定启动方式。冷启动、
server starting、路径无 server、stale index 和多后端 fallback 会让“工具存在”不等于
“语义证据存在”。

### Adoption

Agent 通常已经学会 `rg` + `read`，工具选择受训练、提示、接口摩擦和预期净收益共同
影响。pilot 中无引导几乎不调用；强用户提示能把调用率推高。这说明默认低采用率可能
是策略/接口与收益判断的共同结果，但强制调用本身也不等于收益。

### Evidence

definition/reference 的 precision 可能很高，但 recall、动态边、注释/字符串目标和
freshness 另算。LSP 不承诺“完整回答任务”，只实现协议能力；不同 server 的支持度
和质量也不同。

### Reasoning/edit

工具回答的是 Agent 已经提出的问题。它不能自动产生“还要查哪条值流”“这个负事实
是否重要”“运行时 registry 是否在图外”等问题。若真正错误来自问题分解、停止过早或
把测试环境当生产事实，精准导航不会修复它。

### Validation/outcome

在测试覆盖范围内，Go 编译器和测试通常可以发现未定义符号、类型/接口不一致以及部分回归；
LSP 再给一次 definition/diagnostics 的边际信息可能很小。相反，行为、配置、动态注册、负事实和
是否应该编辑仍需测试或运行时证据。LSP 若不进入编辑保护/隐藏行为验收，难以改变终点。

## 为什么 LOC 不足以解释

私有内部审计记录中的一个约十万行 Go 仓库并不“小”；这个数字来自未公开的 pilot
审计，不是公开 fixture 的规模，也不能由公开包独立复算。即使如此，任务如果给了精确
地标、符号区分度高、编译器可靠、会话短，`rg` 的定位成本仍可能很低。更有预测力的是：

```text
有效词法噪声 × fan-out × 入口未知度 × 动态边比例 × 验证缺口 × session 寿命
```

因此，对私有 pilot 而言，“项目代码量不够大”不是首要解释；但公开 fixture 只有小型、
刻意构造的多包示例（当前快照仅十几个 Go 文件、约三百行），不支持任何 LOC 或规模
外推。仍需专门构造并公开噪声/扇出/动态性 strata，才能验证边界。

## Raw LSP 与 agent-native 语义工具的区别

逐位置 JSON-RPC 工具通常返回结构化位置，Agent 仍需再次读取源码。批量、内联源码、
稳定快照、preview/guarded/staged edit、编译器约束或 decoding-time 保护，可能把同一语义信息变成更
低摩擦的动作空间。因而“raw optional LSP 在此 regime 不划算”不等于“语义索引或
结构化上下文没有价值”。

## 可证伪预测

如果机制解释正确，下一轮应看到：

1. 在同名/注释/字符串噪声和高 fan-out strata，且后端支持目标语义、oracle 定义一致时，
   LSP 的 retrieval precision/F1 提升；
2. 在无地标、动态边和行为任务，若只提供 raw LSP，端到端收益仍不稳定；
3. warm 长会话或批量摘要接口会降低 setup/RPC 税；
4. 将 guidance、批量工具或编辑保护单独加入时，效果不应继续被归因于“LSP availability”。
