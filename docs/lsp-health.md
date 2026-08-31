# 独立 LSP 健康探针

`scripts/lsp_health_probe.py` 是一个不依赖 Pi、Node/npm、网络或特定
`gopls` 版本的最小语言服务器健康检查器。它直接通过标准输入/输出使用
LSP 的 JSON-RPC framing，验证服务器能否启动、完成 `initialize`、接收文件，
并返回少量只读语义请求。

它回答的是“后端和传输是否健康”，不是“LSP 是否让 Agent 做得更好”。Agent
实验仍应单独记录模型采用、fallback、质量、耗时和 token。

## 前提与快速运行

只需要 Python 3.10+、一个 UTF-8 源文件和调用者提供的语言服务器。探针不会安装
服务器，也不会联网；`--` 之后的每一项都是原样 argv，永远不经过 shell。

在公开 Go fixture 上运行真实 `gopls`（仅在本机已安装时）：

```bash
python3 scripts/lsp_health_probe.py \
  --root fixtures/go-navigation \
  --file internal/domain/order.go \
  --position 13:3 \
  --check documentSymbol \
  --check definition \
  --check references \
  --check hover \
  --check diagnostics \
  --output artifacts/lsp-health.json \
  -- gopls serve
```

如果服务器命令不是 `gopls serve`，替换 `--` 后的 argv 即可。例如（`--root` 会成为
服务器的 cwd；下面先构造绝对路径，也可以使用从 fixture 根回到仓库根的 `../../` 相对路径）：

```bash
FAKE_SERVER="$(pwd)/tests/fixtures/fake_lsp_server.py"
python3 scripts/lsp_health_probe.py \
  --root fixtures/go-navigation \
  --file internal/domain/order.go \
  --position 13:3 \
  --check documentSymbol \
  -- python3 "$FAKE_SERVER" --mode healthy
```

`--position` 是面向使用者的 **1-based `LINE:COLUMN`**；探针会转换为 LSP 所需的
0-based UTF-16 character。`documentSymbol` 和 `diagnostics` 不需要位置。若不写
`--check`，默认执行 `documentSymbol`、`definition`、`references`、`hover`。

## 输出和退出码

结果符合 [`schemas/lsp-health.schema.json`](../schemas/lsp-health.schema.json)。输出
默认打印到 stdout；指定 `--output` 时使用同目录临时文件加原子替换，避免留下半个
JSON。结果只保留相对文件名、耗时、计数、能力布尔值和 stderr 摘要，不写入源代码、
完整 URI、绝对路径或 stderr 原文；命令行成功提示也只打印输出文件名。

| 退出码 | 含义 |
|---:|---|
| `0` | 生命周期通过，且所有请求型语义检查均返回非空结果 |
| `3` | 健康门失败或结果不完整：服务器缺失、启动超时、请求超时/RPC 错误、能力未声明或空结果 |
| `1` | 参数、路径、UTF-8、文件或本地协议设置错误 |

`diagnostics` 是异步的 **push** 通知：探针只等待
`textDocument/publishDiagnostics`，不发 LSP 3.17 的 pull `textDocument/diagnostic`
请求。在等待窗口内没有收到通知会记录 `not_observed`，并使总体状态至少为 `partial`；
这不是“文件有错误”的判定，也不否定其它语义检查已经通过。若只运行
`--check diagnostics`，没有请求型检查，因此结果会是 `partial`；这是有意的，诊断
通知不能证明其它语义请求可用。

## 状态语义

探针不解析语言服务器的日志文案，而按可观测的进程和 JSON-RPC 阶段分类：

| 字段/状态 | 定义 |
|---|---|
| `no_server` | 命令找不到、无权限启动，或进程在 `initialize` 回包前退出 |
| `server_starting` | 进程仍存活，但在 `--startup-timeout` 内没有完成 `initialize`；这表示“启动中或卡住”，不是服务器自报状态 |
| `request_error` | 已完成初始化后，请求超时、进程关闭、协议错误、收到 JSON-RPC error，或服务器在响应后以非零码退出；这类错误会把 `request_failed` 置为 `true` |
| `partial` | 传输可用，但某些能力未声明、返回空值或诊断通知未在窗口内出现 |
| `healthy` | 初始化成功，所有请求型 checks 都有合法非空响应 |
| `fallback: not_applicable` | 这是直接探针，没有 tree-sitter 或其它回退实现；fallback 必须由 Pi adapter telemetry 单独记录 |

合法的 `null`/空数组会标成 `empty`，不会被伪装成成功；但空 references 可能是
真实的“没有引用”，所以应结合 fixture oracle 判断，不能只看退出码。

## 为什么不绑定 gopls 版本

探针只依赖 LSP 标准生命周期和四个常见请求：

1. 启动调用者给出的 argv；
2. 发送 `initialize`，包含 `rootUri`、`workspaceFolders` 和最小 capabilities；
3. 处理服务器可能发来的 `workspace/configuration`、
   `workspace/workspaceFolders`、动态注册和进度请求；
4. 发送 `initialized` 与 `textDocument/didOpen`；
5. 根据服务器在 initialize 中声明的 capability，发送
   `textDocument/documentSymbol`、`definition`、`references`、`hover`；
6. 有界等待 `publishDiagnostics`，随后发送 `shutdown`/`exit`。

服务器返回的 `serverInfo.name/version` 只作为 informational 字段保存，不能作为
通过条件。探针也不要求固定符号数量、固定路径或固定错误文本；它只检查各响应的最小
LSP shape，不把任意字符串/对象冒充语义结果。不同 gopls 版本、
模块缓存和平台可以产生不同的响应数量和延迟。

## 与 Pi 结果如何对照

独立探针和 Pi adapter 必须分别运行、分别记录，再按下表解释：

| 直接 LSP | Pi 工具返回 | 优先怀疑 |
|---|---|---|
| 初始化和请求通过 | 语义 backend 通过 | 后端和 wrapper 基本健康；再研究 Agent 是否采用 |
| 初始化和请求通过 | `tree-sitter`/`server starting` | Pi 的路径检测、位置转换、生命周期或 wrapper 配置 |
| `no_server`/启动超时 | `no-server`/`starting` | 环境、命令、模块加载或冷启动成本 |
| 初始化通过但请求 `empty`/`unsupported` | 同样空/失败 | fixture、位置、能力声明或 server 本身，不可直接归因 Agent |
| 直接 probe 通过 | Pi 只报告 fallback | 不是“LSP 无效”证据，而是 adapter 没有把可用后端暴露出来 |

探针的 `fallback` 固定为 `not_applicable`，不会读取或猜测 Pi 的日志。这样可以避免
把 tree-sitter 的语法结果误计成 gopls 的语义结果，也避免将一个 wrapper 的故障写成
语言服务器的故障。

## 测试

默认测试完全离线，不需要 Go、gopls、Pi 或任何 API：

```bash
python3 -m unittest tests.test_lsp_health_probe -v
```

`tests/fixtures/fake_lsp_server.py` 提供健康、options-capability（空 options 对象仍应视为已声明）、
空结果/空 hover 内容、启动延迟、请求超时、RPC 错误、畸形 framing 和初始化前退出等模式。真实 gopls 集成是显式 opt-in：只有调用者在
`PATH` 中提供 `gopls` 并手动运行上面的命令时才会执行。

## 限制与安全边界

- 这是必要健康门，不是 precision/recall、质量、token 或防错实验；不要以 `healthy`
  推断 LSP 对 Agent 有端到端收益。
- 服务器可以在初始化后异步建立索引；`server_starting` 只反映探针的 deadline，
  不等于 gopls 的正式状态枚举。需要比较冷/温缓存时，应在实验数据中分别记录。
- 探针发送 `didOpen` 的完整文件内容给本地子进程，这是 LSP 正常工作所需；结果文件
  不保存该内容。不要对不可信服务器使用含秘密的工作区。
- 进程以独立 session/process group 启动；超时或异常时先发 TERM，再在有界宽限期后
  发 KILL，避免遗留服务器进程。`lifecycle.process_group_cleanup` 单独记录这一步；
  即使直接子进程先退出，也会尝试清理同组 helper。不会杀掉探针自身的进程组。
- 不支持 tree-sitter、自动安装、网络探测、Pi 配置解析、workspace symbol 分页、诊断
  pull 请求或复杂编辑请求；这些属于 adapter 或正式实验层。
