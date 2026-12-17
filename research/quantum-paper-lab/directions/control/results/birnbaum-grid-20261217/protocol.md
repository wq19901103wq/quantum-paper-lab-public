# Birnbaum 补图 1 黑色 (zz)：横轴网格诊断协议

## 目标与预先约定

仅分析 Nature 436 (2005) 补充材料图 1 黑色虚线的透射 (T) 与零延迟关联 (log_{10}g^{(2)}(0))。核心判别是：27/344 个透射顶点在峰附近超过原图半线宽，是否可由原本等间距的失谐求解网格被误当成实际绘图横坐标解释。先仅用原图横刻度、虚线路径断口和顶点 x 分布比较步长 0.005 与更细候选；定下网格后才读取纵坐标残差。对每个可精确对应的测量 x 与状态网格点分别比较，不跨空隙插值。

事前允差为原图每条曲线线宽除以对应物理横纵刻度比例所得半线宽：`log10_g2 = 4.17899/(2×35.001)`，`T = 4.17899/(2×5302.13)`。通过表示逐顶点绝对纵差不大于该值。该判据不因诊断结果调整。

## 模型、基线、预算和选择规则

模型沿用既有 Birnbaum 双偏振腔稳态求解：铯原子 (F=4\to F'=5) 全磁子能级、两个简并腔模、自发辐射与腔衰减，输入输出取 z 偏振；((g_0,\kappa,\gamma)/2\pi=(50,1,1)) MHz，空腔共振光子数 0.05。计算 (T=\langle n_z\rangle/0.05) 与 (g^{(2)}(0)=\langle n_z(n_z-1)\rangle/\langle n_z\rangle^2)。基线是原图黑色虚线顶点；泊松 (g^{(2)}=1) 是物理参照，不是透射拟合基线。无训练。已有 states.csv 覆盖 560 个失谐、截断 3 与 4；本诊断复用截断 4 状态，第一步只复核旧稳态。结果无择优。

全局归一化与横偏移只作 T 曲线诊断：在原半线宽约束内，求同一归一化因子和同一失谐偏移能否同时覆盖左右两峰及整条曲线；列出可行参数范围与相互冲突的点对。原始 317/344 计数原样保留，诊断调整不计入复现通过。

## 资料与来源检索

先读项目 Agent 指南与 knowledge.json 的稳定 ID，再沿 Birnbaum 论文条目查原文、作者代码及复用检索记录。现有方向记录指向 Birnbaum et al., Nature 436, 87–90 (2005), DOI:10.1038/nature03804；补充材料 PDF 第 2 页图 1。沿用已记录的作者代码检索结论：未找到作者作图代码。复用本地双偏振腔求解器和归档稳态数据，后续新增求解见下节。归档输入为 `results/birnbaum-zz-20261215/reference.csv`、`states.csv` 及其 metrics.json。

## 可复跑约定与范围

在 control 目录复跑。沿用[原求解器环境](results/birnbaum-zz-20261215/run.json)。前两条使用归档稳态，后两条从头求解峰区并生成同格式对照。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
.deps/bk98/bin/python -B -m unittest discover -s tests -p test_birnbaum_grid.py
.deps/bk98/bin/python -B scripts/birnbaum_grid.py --output replay/birnbaum-grid/metrics.json
.deps/bk98/bin/python -B scripts/birnbaum_peak_nodes.py --output replay/fresh/peaks.csv
.deps/bk98/bin/python -B scripts/birnbaum_grid.py --peaks replay/fresh/peaks.csv --output replay/fresh/metrics.json
```

## 新的稳态对照

在主环境补充运行。前一项检查只能确认曾用图上 x 解方程，不能判断作者原本的取点。本项固定两侧 0.97≤|x|≤1.03 的全部顶点。峰区相邻横坐标存在约 0.000996 的间隔，除原计划的 0.005 外，同时计算 0.001 网格。两套网格均以零为原点，按最近点取整，不用纵差选择。对两条曲线所需的每个唯一失谐分别以截断 3、4 求稳态，沿用原有效性和半线宽规则，不对空段插值。对照限于峰区，不扩展到全图。旧图全部顶点另检验单一非负纵向缩放与加性偏移的可行性。
