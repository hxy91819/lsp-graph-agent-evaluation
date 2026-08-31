# Schema 说明

这些 schema 约束公开 runner 和独立 LSP 健康探针的最小可审计字段，不是完整的因果审计器：它们不会自动
证明 server 后端有效、oracle 不可见、条件真的切换，或 hidden test 没被修改。供应商
没有返回的 usage 写 `null`，不要用 0 占位。`status` 允许失败和 superseded，以保证
失败不会从分母消失。正式报告仍须保存逐调用 health/event 记录并进行人工/独立校验。
