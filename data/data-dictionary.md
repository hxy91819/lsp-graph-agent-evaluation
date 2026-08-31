# Public data dictionary

## Aggregate tables

`data/lsp-pilot-summary.csv` 和 `data/graph-studies-summary.csv` 是脱敏后的研究摘要，
不是逐事件 raw log。数值列沿用原始实验的单位，但 `n`、完成-only、pair 和覆盖率
必须结合 `interpretation`/`public_interpretation` 阅读。

| 字段 | 含义 | 注意 |
|---|---|---|
| `study_id` | 稳定研究轮次 ID | 不含私有仓库名或 SHA |
| `baseline_completed_or_eligible` / `treatment_completed_or_eligible` | 该轮报告中的完成或可评分计数 | 不同 study 的分母/含义可能不同，必须读 `design` 和解释列 |
| `condition` | A/B/C/D 或 baseline/treatment | 需看该轮 protocol 定义 |
| `status` | completed/failure/timeout 等 | 失败不应删除 |
| `quality` | 预先定义的事实/patch 分 | 不同 study 的满分不可横比 |
| `critical_error` | 独立验收观察到的关键错误 | unknown 不等于 false |
| `wall_seconds` | 任务墙钟 | 是否含 setup 要看协议 |
| `input_tokens`/`output_tokens` | 供应商返回的 usage | 不代表费用；cache 未返回写 null |
| `reasoning_tokens` | 独立 reasoning 字段 | 供应商未返回写 null |
| `cache_read_tokens` | cache read 字段 | 顺序/缓存污染需单列 |
| `adoption_attempted` | 是否尝试调用工具 | 不是成功或有效证据 |
| `backend_valid` | 后端健康且返回语义结果 | 不能由工具名推断 |
| `fallback`/`server_starting`/`error_class` | 失败/回退分类 | 用于解释而非事后删样本 |

## Claims

`data/claims.json` 每条声明包含 `scope`、`status`、证据、反证和可证伪条件。写文章
时优先引用 claims，而不是只引用结论段落。
