# Contributing

欢迎提交新的复现实验、统计修正和反例。请先开 issue 说明：

1. 研究问题和预先声明的 estimand；
2. 仓库、语言、模型、版本和许可证是否可以公开；
3. treatment、baseline、随机化、失败分母和验收方式；
4. 你会公开哪些聚合数据，以及哪些原始材料必须保留在私有位置。

提交前运行：

```bash
python3 scripts/validate_public_bundle.py
python3 -m unittest discover -s tests -v
git diff --check
# 修改任何受审阅文件后，最后重生成发布清单，再重复上面的校验
python3 scripts/write_public_manifest.py
python3 scripts/validate_public_bundle.py
```

不要把单次成功案例写成因果结论；请同时报告 adoption、后端健康、失败、
冷/热状态、token 分栏和任务级原始数据。新结果应放在新的 `study_id` 下，
不要覆盖已有聚合数据。
