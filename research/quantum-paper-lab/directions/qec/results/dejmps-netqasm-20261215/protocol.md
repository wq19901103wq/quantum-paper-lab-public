# 第三方逐次记录与原文公式对照

在 qec 目录用 Python 3 标准库。固定提交和文件摘要。两个相同 Werner 输入，理想局部门。对照单轮成功次数及成功条件均值。成功率看双侧 95% Wilson 区间，输入与条件保真度绝对误差各不超过 0.001，不调整原图容差。没有训练或事后选择。

```sh
mkdir -p inputs/dejmps
curl -fLsS https://raw.githubusercontent.com/zizzkata/bbpssw-vs-dejmps/72cab77f372ae628f0554dee33f6fdc7a0fd8747/dejmps/total_combined.json -o inputs/dejmps/total_combined.json
shasum -a 256 inputs/dejmps/total_combined.json
# cc5cad4a28b22098cf95d9d907396e2c6c719a06b750d16dfc298b245b1873f9
python scripts/dejmps_netqasm.py --outdir replay/dejmps
python -m unittest discover -s tests -p test_dejmps_netqasm.py
```

[脚本](../../scripts/dejmps_netqasm.py) · [测试](../../tests/test_dejmps_netqasm.py) · [运行记录](run.json) · [对照](../../DEJMPS_NETQASM_COMPARISON.md)
