# 图 11 输出端 1+3 分割

沿用[原始取点与检索](../../W_STATE_COMPARISON.md)及[旧表](../w-separable-20261215/comparison.csv)。q=0.1，R=8pr/(3q²)，反射率 0.5。计算全部四点，差值为最小值减原图，允许绝对差 0.02，额外浮点保护 10⁻¹⁰。无训练、不选优。每点以真空稀释构造 128 组复混态，另检验 128 组不限 R 的一般复混态，包括零单激发分量，种子 20261215。数值抽样检查实现，最小值来自[推导及可达态](../../W_SINGLETON_COMPARISON.md)。没有使用定向舍入。

在 control 目录用 Python 3.11 标准库运行。

```sh
python3 -B scripts/w_singleton.py --output replay/singleton/metrics.json
python3 -B -m unittest discover -s tests -p test_w_singleton.py
```
