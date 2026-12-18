# 图 5 与图 8 五自旋共用条件对照协议

## 目标与来源

比较 Fujii 与 Nakajima, “Harnessing Disordered-Ensemble Quantum Dynamics for Machine Learning,” arXiv:1602.08159v2 的图 5（PDF 第 8 页）和图 8（第 11 页）。稳定 ID 为 `arxiv:1602.08159`，本地同版 PDF SHA-256 为 `55965c4e2fcfaad29aa2183e31e0e9f0c975105be699d4c39b00c30ac9e40671`。既有 `FUJII_RESERVOIR_COMPARISON.md` 记录已查 arXiv 原文、APS 接收稿和作者 TeX 源包（其中 `figure4.pdf` 对应图 5）；未找到作者绘图程序、逐实例原始读数或随机种子。此项沿用仓内独立实现和归档，不下载、不训练。

图 8 的五自旋子集明确沿用图 5 中栏的同一 20 个系统。本次直接核对图 5 中栏和图 8 的 N=5 数据，并将图 5 右栏 J/Δ=1 的 V=10 曲线作为额外交叉检查；只有相同耦合、相同实例编号且本地容量逐值相同时才纳入。未把两幅原图的实例视为相同随机种子。

## 物理模型、主指标与预算

五自旋全连接横场 Ising 储备池，J/Δ=1、h/Δ=0.5，各对自旋 XX 耦合独立均匀取自 [−J/2,J/2]。输入为等概率随机二元序列，逐步重置首自旋；每步间隔 τ 分为 V 段，在每段末读取所有自旋的 (1+Zᵢ)/2。V 为 1、2、5、10、25、50；两图共同 τΔ=1、2、4、8、16、32、64、128。图 5 中栏也有 τΔ=0.125、0.25、0.5，但不纳入重叠比较。

主指标是短时记忆 STM 与奇偶校验 PC 容量。保持论文定义：STM 预测 d 步前输入；PC 预测含当前位的连续异或；各 d 的测试集相关系数平方减去 d=500 背景后求和，d=0…500，保留负项。带截距最小二乘，rcond=10⁻¹⁵。洗出/训练/测试步数为 1000/3000/1000，每点 20 个系统，不择优。本次只重算归档数值，不重训、不改变预算或结果选取规则。无另需训练的基线；图 8 的 2(N−2) 是 PC 参照线。

## 原图读数与预定判据

图 5 中栏原值由既有矢量热图读色记录 `results/fujii-middle-20261214/paper.json` 提供，图中没有可用 SD 数值。沿用其既定点容差：STM 为 3×本地样本 SD/√20 + 0.10，PC 为 3×本地样本 SD/√20 + 0.04。

图 8 原值与向上误差棒长度来自 `reference.csv`；沿用既定 SD 解释及均值点容差 3√[(原图 SD²+本地样本 SD²)/20] + 0.02（STM）或 +0.005（PC）。只在两图各自读数周围按各自原容差构造区间。报告两区间是否相交，并检查同一归档本地均值是否分别通过两项点判据。缺图 8 方形标记的均值和 SD 均保持空值，不补点、不计入交集或同时通过。

图 5 中栏既有整线规则是每条固定 V 曲线所有 τ 点过单点判据，且均值 RMSE 不超过 STM 1.10、PC 0.35。图 8 的原整线跨 N=2…7；仅有 N=5 共用子集不能判定图 8 整线通过。本报告的同时通过数因此是重叠点判定，不升级为两幅图的整图达标。

图 5 右栏 J/Δ=1 使用其既有误差棒均值规则：3√[(原图 SD²+本地样本 SD²)/20] 加图 5 读色余量 0.10（STM）或 0.04（PC）。只比较共用 V=10 与图 8 N=5 的八个 τ 点。

## 对照边界与输入

实现沿用 `scripts/fujii_size.py` 中的容量字段定义，不读取外部服务。输入共六份：

- `results/fujii-size-20261215/trials.json`：图 8 六尺寸归档及 N=5 归档索引。
- `results/fujii-size-20261215/reference.csv`：图 8 原图均值、SD 与空缺标记。
- `results/fujii-middle-20261214/trials.json`：图 5 中栏 20 个实例及逐条件容量。
- `results/fujii-middle-20261214/paper.json`：图 5 中栏热图读数。
- `results/fujii-fig5-20261211/all-couplings/trials.json` 与 `metrics.json`：图 5 右栏 J/Δ=1 的实例和原图读数。

本次分别比较耦合数组、实例编号和保存的容量值；逐实例相等只说明本地两份归档复用相同数值，不能推出论文两图共用样本。图 5 与图 8 的均值差还包含读色差异。图 5 中栏缺原图 SD，因此其区间宽度按既有本地标准误规则；不能把该规则和图 8 原图 SD 解释成作者共同的不确定度模型。

在 `research/quantum-paper-lab/directions/control/` 离线复跑：

```sh
python3 -B scripts/fujii_shared_settings.py --output results/fujii-shared-settings-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fujii_shared_settings.py
```

第一条同时生成同目录 `comparison.csv`（UTF-8、LF）。实现和测试只用 Python 3 标准库。
