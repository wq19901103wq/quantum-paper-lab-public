# SNAP 100 配置架构搜索（2026-12-16）

- **论文**：Fast machine learning for quantum control of microwave qudits on edge hardware，arXiv:2506.03323v1 / DOI `10.1007/s42484-026-00455-9`。
- **任务**：按原文 §2.2.3 从 100 个随机 MLP 配置中训练监督模型，并按参数量与开发集 MSE 的 Pareto 前沿选择 11 个配置进入 10 轮物理微调，对照原文 Table 1（MLP514、MLP4308）。
- **监督数据**：复用已归档的 10,000 条平滑系数标签 `results/qudit-snap-learning-10000-20261102/`（8000/1000/1000 划分），不重跑 5.4 小时标签优化。
- **搜索空间**：深度 1–3、宽度取自 `{8, 12, 16, 24, 32, 48, 64, 96}`（原文未公布随机生成器，属本地补定）。
- **训练预算**：每配置 50 epochs MSE，batch=32，seed=20261102+index，单线程 JAX 0.4.28；总耗时 820.0 秒。
- **选取规则**：只用参数量与开发集 MSE 构造 Pareto 前沿（100 个配置共 20 个前沿点），按前沿等距取 11 点 `[8, 97, 49, 53, 0, 11, 48, 18, 80, 44, 58]`；测试物理误差不参与选模。

复算命令（在 `directions/control` 下）：

```sh
python3 -B scripts/qudit_snap_search.py \
  --data results/qudit-snap-learning-10000-20261102 \
  --output <new-search-dir> --configs 100 --epochs 50 --batch 32 --seed 20261102
python3 -B scripts/qudit_snap_pareto.py \
  --metrics results/qudit-snap-search100-20261216/metrics.json \
  --output results/qudit-snap-search100-20261216/summary.json
```
