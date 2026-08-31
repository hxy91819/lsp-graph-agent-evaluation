# Common agent prompt

你在一个隔离的代码 fixture 中工作。先理解任务，再选择任何必要的源码、测试和构建
工具。不要读取 oracle、其他条件的结果或 hidden tests。所有路径必须使用相对路径；
最终按调用方提供的 JSON schema 报告证据、未知项和验证结果。不要因为某个搜索返回
空结果就断言事实不存在。
