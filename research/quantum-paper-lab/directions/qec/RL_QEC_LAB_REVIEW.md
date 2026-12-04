# RL 控制量子纠错（arXiv:2511.08493）独立实现 qec-rl-lab 的审查

[方向入口](README.md) · [逐篇状态](PAPERS.md) · [代码目录](CODE_INDEX.md)

审查对象：`tmp/qec-rl-lab/`（仓库 README 自述为独立实现，非 Google 官方代码），对应论文 *Reinforcement learning control of quantum error correction*（Nature 655, 879–884 (2026)，arXiv:2511.08493）。论文方法部分已对照 `tmp/deep-reading/rl-qec-published.txt`（正式版全文归档）逐节核对。本次审查重新搭建了运行环境并执行了测试与端到端冒烟。

## 论文 ↔ 代码映射

![独立实现和原实验怎样逐项对照？ 原论文，从探测事件构造代理目标与更新规则 → 逐项记录假设，标明原实验的环境和漂移定义。另一路从独立代码，找到采样器、因子图及学习环节 → 软件可执行范围，记录已测接口及相对原文的差异。](figures/rl-qec-lab-review.svg)

| 论文组件 | 代码位置 | 核对结论 |
| --- | --- | --- |
| 代理目标 C = 平均探测事件率 | `paper_aligned/sampler.py`（reward=−counts/denominator，EDR 直出） | ✓ 一致 |
| 因子图稀疏结构与梯度掩码（ref 46 附录 G） | `paper_benchmark/model.py detector_mask()` 由真实故障签名生成；`paper_aligned/frequency_policy.py losses()` 中 `weight = exp(log(clipped_ratio) @ mask.T)` | ✓ 结构同构，掩码来自电路而非手工 |
| 因子化多元高斯策略（μ, diag σ²），PGPE + PPO 裁剪 + 基线 + 熵正则 | `paper_aligned/policy.py`（Adam 同时更新 μ/log σ/基线，σ 限幅，同批次后验损失与 KL 记录） | ✓ 一致；论文用 TRPO 式稳定化，此处为 PPO 裁剪（论文 Methods 允许 PPO） |
| Algorithm 1（每 batch 一步优化器更新） | `paper_aligned/repair.py`：`paper1` 变体字面实现一步更新，`stable3` 隔离历史三步行语义 | ✓ 字面实现；作者优化器内部超参未公开，代码注释明示 |
| 实机预算（Fig 5a：1.8×10⁹ 周期窗口、临界漂移频率 ~1/150 epoch） | `paper_aligned/run.py Config`：1000 epoch × 50 候选 × 36000 周期；`paper_aligned/frequency.py`：正弦漂移周期 {1000, 300, 150, 75}、熵 {.001, .01, .1}、3 seed、LER 在预注册时间点采样 | ✓ 预算与网格同构；预注册协议冻结 + 源码哈希钉住 |
| 学习信号 = QEC 探测事件 | `paper_benchmark/model.py` + `src/qec_rl/circuit.py`（d=3 旋转表面码存储实验，9 数据 + 复用 ancilla，8 稳定子/轮） | ✓ 结构为 Qiskit 电路重建，**非 Willow 实机**（如实声明） |
| 双独立采样器交叉验证 | `paper_aligned/sampler.py PackedMemory`（位打包故障签名）与 `paper_benchmark.model.FastMemory`（Aer stabilizer）一致性测试 | ✓ 20k shots 下 reward/LER 差异在统计容差内 |

## 运行验证（本次审查重新执行）

- 环境：`uv` 按 `uv.lock` 解析（numpy 2.x、torch 2.14、qiskit 2.x、qiskit-aer、pymatching）；`.venv` 独立隔离。
- 测试：与论文对齐相关的 6 个测试文件（paper_aligned / paper_benchmark / paper_frequency / paper_repair / paper_cumulative / policy_optimizer / exact_memory / reference_sampler）共 **36 项全部通过**（约 40 秒）。streamlit 看板类测试未跑（未安装看板依赖，与论文方法无关）。
- 端到端冒烟：`run_one` 以缩小预算（6 epoch × 50 候选 × 2400 shots）完整跑通，1.8 秒；逐 epoch 记录 EDR/动作/策略快照/独立 LER 评估，`complete.json` 汇总齐全。
- 可复现性机制：历史策略版本以 SHA256 钉住（`frequency_policy.validate_archive`），协议 JSON 冻结（内容变更即报错），`reports/` 缺失时回退到随仓的 `examples/recordings/`（period-1000 的 9 个历史 run 可复用核对）。

## 评审意见

**优点**：数学组件与论文 Methods/补充材料的对应关系清晰且可核查；因子图掩码由真实故障签名生成；双采样器交叉验证、同批次后验损失、KL 记录等工程实践显著高于一般复现代码；限制条件写入每次运行的 metadata（`limitations` 字段明示 Qiskit 重建、非作者电路、噪声底未公开）。

**风险与注意**：
1. `uv.lock` 要求 numpy 2.x 与 torch 2.8+，与本项目其他方向的 venv（numpy 1.26/torch 2.5）不兼容，必须独立环境。
2. `paper_benchmark/model.py` 的控制响应是二次型合成景观（base/sensitivity/cap 由 model_seed 固定），便于已知最优策略的仿真（对应论文 Fig 5 方法论），但与 Willow 器件无关，EDR/LER 绝对值不能对照实验。
3. 作者优化器内部超参、噪声底与灵敏度未公开：`paper1` 是 Algorithm 1 的字面实现而非"恢复的作者配置"，审查认可其注释与变体设计对这一点的处理。
4. 完整规模运行（1000 epoch 全文预算）单次成本可观；随仓录制数据支持周期-1000 情形的复核，其余周期需重跑。

## 与论文的差距（独立实现自述 + 审查确认）

Google 代码专有不公开；Willow 实验数据（Zenodo 7.8 GB）未接入；d=5/7 表面码与色码、解码器引导（AlphaQubit2/Tesseract）、自然漂移傅里叶分析（~4 dB 抑制）未覆盖。论文主文宣称（20% LER 抑制、2.4×/3.5× 稳定性、40k 参数可扩展性）在该独立实现中均**不可定量对照**，仅方法论组件可核对。

## 对本清单的建议

qec-rl-lab 是 arXiv:2511.08493 目前最完整的公开独立实现，测试与冒烟本次全部复核通过；quantum-paper-lab 无需重复实现该论文的软件部分。建议：清单条目继续标注 `baseline_run`（独立示例非官方复现），把本审查作为证据引用；若未来要扩展，可复用其 `PackedMemory`（精确采样）与因子图掩码构造到本方向 qec 脚本，避免重造。

复现命令（在 `tmp/qec-rl-lab/`）：

```sh
uv sync --frozen --group dev
uv run pytest tests/test_paper_aligned.py tests/test_paper_frequency.py \
  tests/test_paper_repair.py tests/test_paper_cumulative.py -q
```
