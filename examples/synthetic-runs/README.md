# Synthetic run example

这是一个不含模型输出的最小 manifest 示例，用于演示失败仍进入分母以及
`validate_run.py` 的调用方式。它不是研究结果。

```bash
python3 scripts/validate_run.py \
  --manifest examples/synthetic-runs/manifest.json \
  --root examples/synthetic-runs
```
