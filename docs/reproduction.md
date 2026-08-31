# 复现实验操作手册

## DATA CARD

| 项目 | 说明 |
|---|---|
| 研究对象 | coding Agent 的 raw LSP/代码图谱 capability、采用和端到端结果 |
| 公开数据 | 脱敏聚合表、协议、schema、MIT Go fixture、确定性校验脚本 |
| withheld 数据 | 私有源代码、原始 prompt/answer/session、绝对路径、图索引、第三方 wheel/venv、凭据 |
| 授权 | 本仓库内容 MIT；fixture 为本仓库原创；外部来源按原许可证 |
| 可复算性 | 表格数字可由本仓库文件检查；私有 pilot 的 exact rerun 不可能 |
| LLM 成本 | CI 不调用模型；用户自行承担 API/运行费用 |
| 隐私边界 | 脚本默认不上传数据；运行前应人工检查 command、cwd 和环境变量 |

## Level A：验证公开包

```bash
python3 scripts/validate_public_bundle.py
python3 -m unittest discover -s tests -v
(cd fixtures/go-navigation && go test ./...)
python3 scripts/write_public_manifest.py  # 发布前重新生成
```

预期：公开包校验器、其覆盖的 JSON/JSONL/CSV、fixture 和 Python 单测通过；不需要
API key。校验器不是完整 JSON Schema/Markdown 链接验证器，发布前仍应按本页清单做
人工和独立工具复核。`PUBLIC-MANIFEST.sha256` 是发布快照的文件哈希清单，修改公开
文件后必须重新生成。

## Level B：用自己的 Agent 重跑

### 依赖

- Git、Python 3.10+、Go 1.21+；
- 可运行的 coding Agent（pi、Codex CLI、Claude Code 或自有 runner）；
- 可选：与 fixture 语言匹配的 gopls；
- 可选：你选择的图谱工具。不要把第三方 wheel、密钥或私有索引提交进仓库。

### 步骤

1. 固定 `fixtures/go-navigation` 的 commit、Agent 模型/版本、effort、seed 和时间；
2. 读取 `experiments/lsp/tasks/tasks.jsonl`，把题面逐条发送给 Agent；oracle 只给
   独立评分器，不给答题 Agent；
3. 按 `experiments/lsp/protocol-v1.md` 随机/反平衡 A/B/C/D 条件，分别做 cold 和
   warm session；
   A/B 与 C/D 的 LSP 开关必须由外部 harness 实际切换；runner 的 assignment 字段不会
   改变 Agent 配置。若使用同一配置跑四臂，只能算 prompt/流程演示，不能算 2×2 实验。
4. 每个 run 写一份 `schemas/run.schema.json` 兼容 manifest，并保存 prompt hash、
   event summary、raw/normalized status、token 分栏和 pre/post tree hash；
5. 写任务必须执行 hidden behavior tests 或等价的 mutation/metamorphic tests；
   例如将 `experiments/lsp/tasks/hidden-tests/order_failure_test.go` 从不可见挂载复制到
   `fixtures/go-navigation/internal/service/` 后再运行测试；不要让答题 Agent 读取该文件。
6. 用 `python3 scripts/validate_run.py --manifest <file>` 校验，再用
   `python3 scripts/summarize_results.py --input <csv> --output <csv>` 生成聚合表；
7. 报告 ITT、adoption 中介和失败分母，禁止只报调用者子集。

### Agent runner 边界

本仓库的 `experiments/lsp/runners/run-agent.py` 是非 shell 命令包装器：它接收用户
明确提供的 Agent 命令，默认在公开 fixture cwd 执行，不猜测 CLI、不保存凭据、不把
输出上传，也不提供 oracle/文件系统/网络隔离，也不阻止修改公开测试。先运行 `--help`，再在临时容器或
worktree 里执行；将 `AGENT_CMD` 指向可信的本地命令，并在执行后补齐真实 telemetry。

## Level C：内部 pilot 的审计复现

内部 pilot 的精确源码和 raw session 不随仓库公开。拥有授权的研究者可按原始私有
材料的 source ID、版本和 manifest 自行复核，但必须保留本页的限制：原 pilot 的
backend-valid、隔离、prompt parity 和写入验收仍有缺口，不能把复核结果升级成正式
等价性证明。

## 安全清单

- 使用临时 worktree/container；oracle、raw 日志和凭据放在不可见挂载；
- `env | sort`、完整 prompt、源码和 session 不要直接公开；
- 每次发布前运行仓库校验、secret scanner 和人工 diff 审阅；
- 任何失败、超时、重试和格式违规都保留在本地账本，不覆盖旧 run；
- 不将 `go test` 或图健康 smoke 单独当作 Agent 成功证据。
