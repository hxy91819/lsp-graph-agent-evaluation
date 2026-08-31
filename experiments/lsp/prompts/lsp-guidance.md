<!-- Optional exploratory arm only. The primary A/B/C/D runner deliberately does not include
     this file, because an LSP-specific instruction would confound capability with guidance. -->

# Optional LSP integration note (informational)

如果条件允许使用 LSP，可将它作为候选导航工具。先确认 server 已 ready，并记录
backend、fallback、空结果和错误；不要把 LSP 的空结果解释为代码不存在。对动态
registry、注释/字符串和配置事实必须回到源码/测试验证。
