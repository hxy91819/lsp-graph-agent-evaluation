# Graph result template

请把每个公开/私有 study 的结果另存为新文件，至少包含：

```text
study_id,scope,build_repeat,normalized_graph_sha256,node_count,edge_count,
coverage,extracted_supported,inferred_supported,positive_probe,negative_probe,
bridge_probe,build_wall_seconds,max_rss_kib,network_connects
```

图文件本身可能含源码和许可证限制，默认不提交；只提交审阅后的摘要和 hash。
