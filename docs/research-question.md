# 研究问题与术语

## 主问题

在真实 coding-agent 工作流中，给 Agent 一个 LSP 或代码图谱，是否改变最终可验证的
软件结果，而不只是改变它调用了哪一个检索工具？

## 术语

| 术语 | 定义 |
|---|---|
| capability | 工具/服务器理论上可被调用 |
| health | root、初始化、后端、索引和请求探针通过 |
| adoption | Agent 实际发起调用 |
| backend-valid | 调用确实得到目标语义后端的有效结果 |
| retrieval | 找到定义/引用/源码的过程 |
| validation | compiler、test、行为测试、AST 或人工盲评 |
| outcome | 完成率、patch/事实正确、关键错误、Token、wall、费用 |
| ITT | 按随机分配到条件的平均结果差 |
| treatment-on-treated | 实际调用者/有效采用者的条件效应；受选择偏差影响 |

## 两个部署问题

1. **Realistic deployment ITT**：启用 adapter、提示、启动、回退和失败成本后整体是否
   值得；当前 pilot 只能弱描述；
2. **Valid-semantic effect**：收到真实、正确、及时语义结果后是否改善；需要独立 retrieval
   oracle 和随机/分层设计，当前 pilot 无法估计。
