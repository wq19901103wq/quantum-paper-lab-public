# 图 4c 的浮点计算顺序与穿越数据

沿用 [上一轮约定](../peters-update-20261215/protocol.md) 和作者 af85637 版。保留 domokos-corrected-v5 环境、SAC 最终选中权重、反向力定义、随机种子、45 步上限与原核平均。无训练。两档失谐、五个训练种子和四档初温的 64×64 网络共 16,000 回合。其余五类控制器复用上轮运行。

对照组为原 FrozenActor。先用标准工况、训练种子 11、500 μK 的前 10 个回合，固定输入权重和重缩放，仅改变三层 float32 线性计算的分块或矩阵乘法次序。报告所有尝试，若有逐元素吻合方案，按登记顺序选首个，先检查三个已知对数异常及其他种子，再独立运行全部 40 组。若未命中，仍按回合量化原基线偏差，不能取各点最优。完整通过要求三个原始数组（回合编号、速度、力）和两条曲线全部吻合。曲线容差 1e-10 m/s²。不同计算顺序的结果单列，不替代作者未公开的生成环境。

## 实际复跑

在 control 目录中使用 Python 3.10.20 和作者 requirements.txt，arm64、Torch 2.12.1（Accelerate）、NumPy 1.24.3。作者完整归档和旧版仿真输出不随本报告重新分发。若已有[前次运行](../peters-update-20261215/protocol.md)的作者目录，跳过下载和 evaluate_friction.py。保留 outputs/Fig4.json 原件。

```sh
git clone https://github.com/math2peters/deep_RL_cavity_feedback_cooling.git inputs/peters-af85637
repo="$PWD/inputs/peters-af85637"
git -C "$repo" checkout --detach af8563734883c9922476a176fb42d72713aafc60
python -m pip install -r "$repo/requirements.txt"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
(cd "$repo" && python scripts/evaluate_friction.py --workers 5)
python -B scripts/peters_probe.py --source "$repo" --output replay/peters-kernels/probe.csv
python -B scripts/peters_kernels.py --source "$repo" --workers 7 --output replay/peters-kernels/metrics.json
python -B -m unittest discover -s tests -p test_peters_kernels.py
```

诊断先给每层各 12 个固定正态向量（torch 种子 42），将这一小批上输出相同的实现归为一组，取首个代表。只换一层或三层统一替换。顺序见 [probe 脚本](../../scripts/peters_probe.py)。torch 为原实现，tile 为每块 16 行，mv 为矩阵向量乘，np 为 NumPy 点乘，batch 复制为 16 行输入，wide 改权重内存布局，sum、einsum、dot 分别用显式求和、张量缩并和逐行点积。db 是额外的双精度对照，仅用于诊断，不参与主计算。小样本相等不保证两个实现一般等价。

正式运行固定第二层四块，每块使用原函数、连续的 16 个输出通道和相应偏置。汇总顺序、转 float32 的时点和核函数与前次一致。任务无关的环境差异可能影响单精度运算，其他平台须检查输出，不保证跨平台逐位一致。
