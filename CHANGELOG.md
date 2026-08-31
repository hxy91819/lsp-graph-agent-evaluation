# Changelog

## 0.1.0 — 2026-08-31

- 发布脱敏后的 LSP/代码图谱 Agent 评测过程、结果、限制和复现协议。
- 添加公开 Go fixture、任务/oracle、manifest schema 和确定性校验脚本。
- 添加不依赖 Pi/Node 的直接 LSP 健康探针、fake peer、JSON schema 和黑盒测试，区分
  `tree-sitter` fallback、server starting、no-server、空结果、RPC/协议错误与进程清理。
- 收录外部正反例、算术纠正、失败分母、隐私边界和可交给 GPT Pro 的独立研究提示词。
- 明确区分内部 pilot 的描述性证据与可公开 fixture 的可复现实验。
