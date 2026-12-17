# Fig. 8 随机系统间离散度补充分析协议

## 来源与范围

对象为 Keisuke Fujii、Kohei Nakajima, “Harnessing Disordered-Ensemble Quantum Dynamics for Machine Learning,” arXiv:1602.08159v2，图 8（PDF 第 11 页）；知识索引稳定 ID `arxiv:1602.08159`，缓存原文 SHA-256 `55965c4e2fcfaad29aa2183e31e0e9f0c975105be699d4c39b00c30ac9e40671`。图上每点来自 20 个随机系统，误差棒表示系统间标准差。原图明确给出均值和 SD；旧 [FUJII_SIZE_COMPARISON.md](../../FUJII_SIZE_COMPARISON.md) 只将原图 SD 用在均值差的合并标准误容差中，没有逐格比较 SD。

本次只对既有 [trials.json](../fujii-size-20261215/trials.json) 的每实例 STM、PC 容量和 [reference.csv](../fujii-size-20261215/reference.csv) 重算，不做新采样、训练、筛选或改图。逐点比较 2–7 自旋、8 个 τΔ、6 个 V、STM/PC 的全部 576 格。原图均值与 SD 同时缺失的 28 格继续缺失，不插补。

## 原条件、模型与指标

沿用图 8 的模型与预算：全连接横场 Ising 自旋模型；各自旋对的 XX 耦合独立均匀取自 [−0.5, 0.5]（以 Δ 为单位），横场 h/Δ=0.5。每步重置首自旋并写入等概率随机位；τ 间隔分成 V 段，在段末读出 (1+Z)/2。尺寸 N=2,…,7；τΔ=1,2,4,8,16,32,64,128；V=1,2,5,10,25,50。每点 20 个随机系统，不择优；洗出/训练/测试为 1000/3000/1000 步。线性读出带截距，最小二乘截断 10⁻¹⁵。STM 预测过去 d 步输入，PC 预测含当步的连续异或；容量为 d=0…500 的测试相关系数平方减去 d=500 背景后的和，保留负项。无另一个需训练基线，PC 的 2(N−2) 虚线只是图中参照。

沿用 2026-12-15 原运行、`scripts/fujii_size.py` 和 Fig. 5 中栏五自旋归档；其余 100 个系统来自当时独立仿真。原图读数来自矢量图标记中心，原 SD 由误差棒上端减均值读取。均值单点容差仍是 3√[(SD_paper²+SD_local²)/20] 加 STM 0.02 或 PC 0.005；整曲线仍要求六个尺寸均逐点通过且均值 RMSE ≤ STM 1.25、PC 0.50。两项均值通过数沿已发布对照固定为 STM 265/288、PC 24/260，不重判、不调容差。

## 新增离散度计算与缺失值规则

主定义为 20 个实例的样本标准差，分母 n−1=19，与常用样本 SD 定义一致；逐格差值定义为本地 SD 减原图 SD。汇总报告可读格上的 SD RMSE、平均绝对差和带符号平均差。原文没有 SD 允差，因此只量化差异，不把任何 SD 点或曲线宣称为达标。敏感性另用分母 n=20 的总体 SD 重算并汇总，主结果不替换。

按原六点均值 RMSE 标准检查所有 96 条曲线的“必然失败”下界：可读点的平方均值差照常计入，28 个缺失点按零平方误差这一最有利假设处理，再除以完整六点数 6 开方。该下界若已超过原 RMSE 上限，则无论缺点实际误差为何，该线都必然违反 RMSE 条件。逐点误差、每线下界、超限数和示例均保存；这只是均值 RMSE 的逻辑下界，不声称线整体不达标（逐点容差仍需单独判断）。

## 复跑

工作目录为 `research/quantum-paper-lab/directions/control/`，Python 3 标准库即可：

```sh
python3 -B scripts/fujii_spread.py --output results/fujii-spread-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fujii_spread.py
```

脚本同时写出同目录 `comparison.csv`，UTF-8、LF。未访问外部服务。该分析是既有模拟结果的图形误差棒补充比较，不构成整篇论文达标声明。
