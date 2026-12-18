# Birnbaum 补图 1 双峰反射与共同失谐节点协议

## 来源、模型与判据

对象为 Birnbaum et al., *Nature* 436, 87–90 (2005), DOI [10.1038/nature03804](https://doi.org/10.1038/nature03804)，Caltech 正式补充材料第 2 页图 1 黑色虚线 zz。沿用正式版及旧任务 `BIRNBAUM_QUANTIZATION` 的版本、模型和判据：Cs F=4→F′=5 全磁子能级、简并双偏振腔、自发辐射与腔衰减，z 输入/输出；`(g₀,κ,γ)/2π=(50,1,1) MHz`，空腔共振光子数 0.05。原图黑虚线为比较基线；泊松 `g²=1` 只是物理参照。主指标是透射 `T` 和 `log₁₀g²(0)`，半线宽分别为 `4.17899/(2×5302.13)=0.0003940859616795514` 与 `4.17899/(2×35.001)=0.05969815148138625`。沿用截断 4 稳态及既有 3/4 截断收敛记录；无训练、参数搜索或择优。

本次固定原图两峰区 72 个 T 顶点（左 35、右 37），检验原图坐标的反射位置与纵读数，并以每点的全部横移可行区间检查 `|x|` 轴上的有序公共节点。先把各点的横移区间截到原侧半轴，取绝对值后只接受严格递增的正节点。配对次序也须保留。左右点数不等时，先求保持顺序的最大非交叉配对数，再在该配对数下求最小最大位移；最大位移用二分求宽度不超过 10⁻⁹ 的数值区间。完整配对、未配对点及共同区间写入 JSON。关联曲线 386 点也按完全相同的镜像节点规则独立检查，允许两侧数量不同。原始逐点半线宽计数不被诊断结果改写。

## 输入、来源检索与限制

知识索引稳定 ID 为 `birnbaum-zz-comparison`、`birnbaum-grid-comparison`、`birnbaum-quantization-comparison`。沿用既有原文、作者代码与可复用项目检索：未找到作者作图代码或原始逐点扫描数据；采用既有双偏振求解器结果和补图矢量顶点。PDF 的坐标刻度只确定发表图路径坐标，不确定隐藏的作者取点、舍入精度或量化步长。因此对称网格的可行性是档案插值条件下的诊断，不能断言作者确实采用了严格对称网格。

输入文件（均相对本目录）：

- `results/birnbaum-zz-20261215/reference.csv`：原图顶点和已校准坐标。
- `results/birnbaum-grid-20261217/peaks.csv`：峰区截断 3/4 稳态；只用截断 4 曲线。
- `results/birnbaum-zz-20261215/states.csv`：全扫描截断 3/4 稳态；只用截断 4 关联曲线及原坐标 T 值。
- `scripts/birnbaum_quantization.py`：复用标准库 CSV 读取、纵容差区间反求和判据常量；其自身只依赖上述归档表。

逐段线性插值仅用于由固定纵容差反求允许横坐标；不外推，不把插值位置称为作者实际取点。曲线左右分段计算。图上对应采样位置用绝对坐标最近邻作描述，不作为作者采样对的证据。

## 复跑

在 `research/quantum-paper-lab/directions/control/` 使用 Python 3 标准库：

```sh
python3 -B scripts/birnbaum_symmetry.py --output results/birnbaum-symmetry-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_birnbaum_symmetry.py
```

脚本从 `__file__` 定位归档输入，因此 `--output` 可指定任意位置；CSV 始终写到 JSON 同目录并使用 LF。无网络访问、稳态重算或第三方依赖。
