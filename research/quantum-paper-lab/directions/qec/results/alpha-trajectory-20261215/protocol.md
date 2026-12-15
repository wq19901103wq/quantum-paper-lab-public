# 终轮标签

在 qec 目录使用 Python 3.11、Stim 1.16.0 与 NumPy 1.26.4。d=3 的 rotated_memory_z，25 轮。三档 p 各用种子 0、1、42，每组 4096 次。Clifford 后去极化 p，复位后翻转 2p，每轮数据位去极化 p/10，测量前翻转为零。原始记录经 m2d 转换，逻辑奇偶另用 OBSERVABLE_INCLUDE 的测量位与无噪声参考值计算。要求逐条零差异。负对照种子各加一，另逐位反转标签。不外推到其他版本或平台。

```sh
python scripts/alpha_trajectory.py --outdir replay/alpha
python -m unittest discover -s tests -p test_alpha_trajectory.py
```

[脚本](../../scripts/alpha_trajectory.py) · [测试](../../tests/test_alpha_trajectory.py) · [运行记录](run.json) · [对照](../../ALPHA_TRAJECTORY_COMPARISON.md)
