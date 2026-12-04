# RL 控制量子纠错：正式对照实验（漂移频率临界值）

[方向入口](README.md) · [逐篇状态](PAPERS.md) · [代码目录](CODE_INDEX.md) · [运行记录](RESULTS.md) · [实现审查](RL_QEC_LAB_REVIEW.md)

把独立实现 qec-rl-lab 以子模块形式正式归入本方向（`third_party/qec-rl-lab`，钉版本 `1be3efa`），并用其组件在与论文相同的全文预算下完成漂移频率对照实验，检验论文 Fig 5a 的实机引导临界频率结论（~1/150 epoch）。

## 实验设计

![漂移变快会怎样影响策略跟踪？ 正弦漂移，固定周期组及每组采样预算 → 分为「强化学习控制，根据探测事件调整策略」和「固定策略与理想参照，给同类漂移下的比较尺度」两路 → 归一化改进，按漂移周期比较独立模拟的跟踪能力。](figures/qec-rl-steering-comparison.svg)

- **预算**：每运行 1000 epoch × 50 候选 × 36,000 QEC 周期 = 1.8×10⁹ 周期（论文 Fig S8 披露的实机预算）。
- **网格**：正弦漂移周期 {1000, 150, 75} epoch（覆盖论文 ~1/150 临界频率两侧）、熵正则 0.01、seed {17, 29}；周期-1000/seed-17 复用随仓冻结运行（`examples/recordings`）。
- **指标**：归一化改进 =（采样观测事件 − 固定基线）/（oracle − 固定基线）；> 0 表示 RL 引导优于固定策略（论文 Fig 5a 的 0 级线），1 表示达到 oracle。
- **汇总口径**：`cumulative.summarize_run`（精确反事实计数，非重采样）。

## 结果

| 漂移周期 | seed 17 | seed 29 | EDR |
| ---: | ---: | ---: | ---: |
| 1000（慢） | **+0.132** | **+0.131** | 0.0398 |
| 150（论文临界） | −0.281 | −0.304 | 0.0517 |
| 75（快） | −0.893 | −0.894 | 0.0705 |

## 与论文对照

1. **定性一致**：存在临界漂移频率——慢漂移（周期 1000）下 RL 引导稳定优于固定策略（改进 +0.13，即向 oracle 收敛约 13%）；快漂移（周期 75）下引导失效（−0.89），与论文"漂移过快时硬件层面缓解"的论断方向相同。
2. **定量差异**：本地临界频率位于 1/1000 与 1/150 之间，**低于**论文报告的 ~1/150。即在本实现的学习速度常数下，周期 150 时引导已劣于固定策略。论文的 1/150 来自 Willow 实机系统的响应时间（~130 epoch），本模型为 Qiskit d=3 重建 + 二次型控制景观（审查文档 RL_QEC_LAB_REVIEW.md），学习常数不可对齐，临界频率位置不可逐点比较。
3. 两个 seed 的重复性极好（同周期差异 < 0.023），趋势稳健。

**结论**：作为正式对照实验，论文"实机引导存在临界漂移频率"的方向性结论在全文预算下得到复现；临界频率的绝对位置因模型差异不可对照，如实记录。

## 完成范围（统一表述）

- **已完成**：独立仿真对照。论文 Methods 组件（代理目标 C、因子图梯度掩码、高斯 PGPE+PPO+熵正则、Algorithm 1 字面实现）逐一核对一致（RL_QEC_LAB_REVIEW.md）；全文预算（1.8×10⁹ 周期/运行）漂移频率对照跑出与论文相似的趋势——慢漂移（周期 1000）引导优于固定策略（+0.13），快漂移（周期 75）失效（−0.89），临界频率存在性定性复现（QEC_RL_STEERING_COMPARISON.md）。
- **复现差距（保留待补）**：论文实验未复现。独立模型为 Qiskit d=3 重建与二次型控制景观，非 Willow 器件；临界频率绝对位置（论文 ~1/150）不可逐点对照；Google 代码专有不公开、Zenodo 实机数据（7.8 GB）未接入；d=5/7 表面码、色码、解码器引导（AlphaQubit2/Tesseract）与自然漂移分析未覆盖。

## 归档与复跑

- [汇总指标](results/qec-rl-steering-20261028/metrics.json)：6 cell 的归一化改进/EDR/周期数与限制说明；每运行的 metadata/complete/endpoint 凭证在 `results/qec-rl-steering-20261028/runs/`（逐 epoch 原生记录体积大未归档，可用钉版代码与冻结配置再生，每 cell 约 7 分钟）。
- 复跑（需先建子模块 venv；**必须 `OMP_NUM_THREADS=1`**，否则 torch 与 qiskit-aer 原生线程在导入期段错误）：

```sh
cd third_party/qec-rl-lab && uv venv .venv && uv pip install --python .venv/bin/python \
  "numpy>=2.2,<3" "scipy>=1.15,<2" "qiskit>=2.2,<3" "qiskit-aer>=0.17,<1" \
  "pymatching>=2.3,<3" "torch>=2.8,<3" && uv pip install --python .venv/bin/python -e . --no-deps
cd ../..
OMP_NUM_THREADS=1 third_party/qec-rl-lab/.venv/bin/python scripts/run_qec_rl_steering.py \
  --cell 150 17 --output results/qec-rl-steering-20261028/metrics.json   # 单 cell
OMP_NUM_THREADS=1 third_party/qec-rl-lab/.venv/bin/python scripts/run_qec_rl_steering.py \
  --collect --output results/qec-rl-steering-20261028/metrics.json       # 汇总
```

进程池并发的 spawn 子进程在本机会触发段错误（Aer/OMP），故驱动提供 `--cell` 单进程模式；多 cell 用外层 shell 并发。

## 限制（如实记录）

独立模型（Qiskit d=3 重建、二次型景观、MWPM 解码），非 Willow 器件；EDR/LER 绝对值不与实验对照；解码器引导、自然漂移、40k 参数可扩展性未在本对照范围；作者优化器内部超参未公开。
