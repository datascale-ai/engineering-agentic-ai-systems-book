# Ch32 离线教学实验

本目录是独立的领域约束演练，全部输入与来源注册表均为原创合成夹具。没有模型调用、真实敏感数据、诊疗、交易或外部发布。它不是通用模型与领域模型的能力对比。

从仓库根目录运行（复用仓库Python/uv环境，不改共享依赖或锁文件）：

```bash
uv run python examples/ch32/domain_demo.py --output examples/ch32/results
uv run python -c "from pathlib import Path; Path('examples/ch32/.cache').mkdir(parents=True, exist_ok=True)"
uv run pytest tests/ch32 -o cache_dir=examples/ch32/.cache/pytest --basetemp=examples/ch32/.cache/pytest_tmp
```

`domain_scenario_cards.md`含15张完整卡，`domain_review_register.md`含领域专家与接口未决项；`results/`保存输入、暂定标签、来源夹具、30输出、汇总、环境及代码SHA。运行输出确定；环境文件时间不同是预期现象。代码及原创合成输入沿用仓库MIT许可。

指标按正文/实验卡定义。A是刻意有缺陷的fixture，B是编程规则；高分不能说明模型、教学、临床或投资效果。转交只检查角色，没有真人接收。所有领域标签仍是作者暂定，D独立审稿和复现未执行。



正文配图采用 SVG，位于 docs/images/ch32/illustrator_20261116/。
