# Birnbaum 补图 1 黑色 zz 曲线的峰区失谐网格

原图横坐标下，透射率 T 通过 317/344 点，关联通过 386/386 点。27 个透射偏差都在峰区。对峰区另外两套网格直接求稳态，仍分别有 51、26 个透射点超差。作者的实际网格和归一化约定未知。

目标是 Nature 436 (2005) 补充材料第 2 页图 1 的黑色虚线 T 与 \(\log_{10}g^{(2)}(0)\)，来源：[Birnbaum et al., DOI 10.1038/nature03804](https://doi.org/10.1038/nature03804)；[补充材料 PDF 第 2 页图 1](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content#page=2)。本方向既有 [ZZ 比较记录](BIRNBAUM_ZZ_COMPARISON.md)说明原图黑色折线路径抽取与作者作图代码检索：未找到作者作图代码。模型沿用原记录中的双偏振腔模型：铯 F=4→F'=5 全磁子能级、两个简并腔模、自发辐射和腔衰减；z 偏振输入输出；(g₀,κ,γ)/2π=(50,1,1) MHz，空腔共振光子数 0.05。主指标为 T 和 log10 g²(0)，基线为原图黑虚线；泊松 g²=1 仅作物理参照。无训练。对两套网格合计 75 个不同失谐各求截断 3、4 的稳态，固定使用 4。两次截断间的光子数、二阶阶乘矩和关联相对变化均小于 1.2×10⁻⁸。沿用原图半线宽 T 为 0.000394086，log₁₀ g² 为 0.0596982。

## 原图两侧 0.97 ≤ |x| ≤ 1.03 的全部顶点

| 横坐标 | T 通过 | 最大绝对差 | log₁₀ g² 通过 | 最大绝对差 |
|---|---:|---:|---:|---:|
| 原图 | 45/72 | 0.00107974 | 20/20 | 0.0125362 |
| 零原点步长 0.005 | 21/72 | 0.00421691 | 20/20 | 0.0579918 |
| 零原点步长 0.001 | 46/72 | 0.00107302 | 20/20 | 0.0159608 |

原图最差点 x=1.0069952705 处，图读数 0.0543843105，计算值 0.0554640490，差 +0.0010797386。[逐点差值](results/birnbaum-grid-20261217/comparison.csv)保留图上 x 和求解点 node，step=0 为原图全范围。不同网格只比较各自结果，没有逐点挑选。更细的网格能减小横坐标取整误差，单凭横坐标不足以确定作者步长。

## 归一化和横移

在原图横坐标上，设计算值为 t，图读数为 y，半线宽为 e。若要对每点满足 |a t + b − y| ≤ e，任何有序点对都须满足 a(tⱼ−tᵢ) ≤ yⱼ−yᵢ+2e。消去 b 后，左峰给出 a ≥ 2.3701 和 a ≤ 0.6486，右峰给出 a ≥ 1.3600 和 a ≤ 0.8279。各峰单独也不能靠一次纵向缩放和平移解决。

另对既有 560 个失谐作有限横移扫描，在 ±0.03 内每隔 0.00025 取一值，只接纳全部点都有相距不超过 0.0025 的最近稳态的横移，检验单一比例、无纵向平移。241 个候选中左峰、右峰、全图分别有 230、229、21 个覆盖齐全，均无可行比例。此项没有为每个横移重新求解，也不排除连续偏移或其他网格。

[协议](results/birnbaum-grid-20261217/protocol.md) · [峰区稳态](results/birnbaum-grid-20261217/peaks.csv) · [分组结果](results/birnbaum-grid-20261217/metrics.json) · [运行记录](results/birnbaum-grid-20261217/run.json)

在 control 目录复跑。沿用[原求解器环境](results/birnbaum-zz-20261215/run.json)。前两条使用归档稳态，后两条从头求解峰区并生成同格式对照。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
.deps/bk98/bin/python -B -m unittest discover -s tests -p test_birnbaum_grid.py
.deps/bk98/bin/python -B scripts/birnbaum_grid.py --output replay/birnbaum-grid/metrics.json
.deps/bk98/bin/python -B scripts/birnbaum_peak_nodes.py --output replay/fresh/peaks.csv
.deps/bk98/bin/python -B scripts/birnbaum_grid.py --peaks replay/fresh/peaks.csv --output replay/fresh/metrics.json
```
