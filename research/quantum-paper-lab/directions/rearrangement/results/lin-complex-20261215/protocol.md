# 配对训练

固定 [WGS 数据](../hologram-ai-corrected-20261102/metrics.dataset.npz) 和[坐标、相位](../hologram-ai-corrected-20261102/metrics.samples.json)，只含本地仿真输入。前 102 例训练、后 26 例留出。两臂同一初始网络和样本顺序，卷积宽度 16/32，Adam、学习率 0.001、批大小 16、30 轮，取末轮。首组 20261028，另四组 20261029、20261030、20261031、20261101。第三方的 U-Net、90/10 切分、批大小 32 和 50 轮均不采用。每组目录下有逐例结果、损失和仅针对该组留出样本的配对重抽区间。

在 rearrangement 目录下用 Python 3.11.15、NumPy 1.26.4 和 PyTorch 2.5.1。首次五组分别指定 --seed 与 --outdir 运行。下列命令一并生成五组结果。

```sh
python scripts/lin_complex.py --output replay/lin/metrics.json
python -m unittest discover -s tests -p test_lin_complex.py
```

[脚本](../../scripts/lin_complex.py) · [测试](../../tests/test_lin_complex.py) · [运行记录](run.json) · [对照](../../LIN_COMPLEX_COMPARISON.md)
