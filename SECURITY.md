# Security policy

This repository is an evaluation protocol and contains no provider keys,
private source trees, raw agent transcripts, or production credentials.

请不要提交以下内容：

- API key、OAuth token、SSH 私钥、cookie 或完整环境变量文件；
- 私有仓库源码、内部域名、公司邮箱、会话转储或工作区绝对路径；
- 未经许可再分发的模型输出、第三方二进制包或图索引；
- 能够让读者访问内部系统的命令、凭据或网络配置。

如果发现安全问题，请通过 GitHub Security Advisories（本仓库的
`Security` 页面）私下报告；不要在公开 issue 中粘贴秘密。若该功能不可用，
请先给维护者发送最小化、已脱敏的复现描述。

## Scope

脚本默认只读取当前 checkout 和用户显式指定的 fixture。真实 Agent 运行由
用户自行提供命令和凭据；仓库脚本不会上传提示词、答案或源码。
