# 图 12 的 1+3 分割

沿用图 12 三个读数、q=0.1、反射率 0.55、输出端一臂透射率 0.60、式 (30) 逐行归一以及 ±0.02 容差。对每个 R 枚举四臂、四种 1+3 分割和四个目标行。用 16 个振幅直接计算方差，保留可行解中的最小值，另算允许混合不同分割的下界。额外保护量 10⁻¹⁰。无训练或额外搜索。只对该损耗位置判断容差带是否可达。

在 control 目录用 Python 3.11 标准库运行，复用仓内网络和读数。

```sh
python3 -B scripts/w_asymmetric.py --outdir replay/w-asymmetric
python3 -B -m unittest discover -s tests -p test_w_asymmetric.py
```

[原文、比较与推导](../../W_ASYMMETRIC_COMPARISON.md)
