# 外层综合征漏一位能解释注36的阈值差异吗？

## 条件与结论

固定原文 DiVincenzo、Shor、Smolin，quant-ph/9706061v3，第19页两层猫码、第24页注36及第 V A 节。原值取已有归档表 `results/cat-capacity-20261214/reference.csv`，其 SHA-256 为 `fdb3a789f22cb5c16f0df75bc87d3683b157bd49e263f4ebd7873c17c16ab53c`。沿用 `CAT_AXES_COMPARISON.md` 中的原文与作者代码搜索记录；未找到相应作者实现。

诊断计算沿用完整模型：独立退极化信道 P(I)=F、其余 Pauli 各为 (1−F)/3，内层综合征完整保留，外层某一综合征位被擦除。每个被删位的两个可能补全先对四个联合逻辑概率求和，再算条件熵；没有对熵取平均。主指标是带符号条件相干信息率的零点阈值。原表精度为五位小数，绝对容差 5×10⁻⁶，二分 44 次。条件和预算详见[协议](results/cat-outer-flag-20261218/protocol.md)。

## 三行对照

差值为本次减原文。注36提供 3×5、5×3 原值；5×5 来自第 V A 节。

| 内×外 | 原文阈值 | 按重量排序后漏末位 | 差值 | 原块顺序漏末位 | 差值 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3×5 | 0.81112 | 0.811125707864 | +0.000005707864 | 0.820707358847 | +0.009587358847 |
| 5×3 | 0.80952 | 0.812143952945 | +0.002623952945 | 0.823205102263 | +0.013685102263 |
| 5×5 | 0.80944 | 0.809769793066 | +0.000329793066 | 0.817025351621 | +0.007585351621 |

按预先固定的 5×10⁻⁶ 容差，六个诊断结果均超差。重量排序后的 3×5 最接近注36原值，但仍略超容差；它不能作为原完整记录条件下的复现，也没有将阈值偏差全部解释。5×3 与 5×5 的漏位结果同样不匹配。完整记录下 3×5 阈值为 0.809747905021，差 −0.001372094979，见[原始对照](results/cat-capacity-20261214/comparison.csv)。漏位对照见[机器可读指标](results/cat-outer-flag-20261218/metrics.json)和[CSV](results/cat-outer-flag-20261218/comparison.csv)。

原块顺序下各个非参考块可交换，固定删末位可以代表任一固定坐标。排序后末位总对应最大内综合征重量，这一选择依赖观测，不能推广到其余排序位置。诊断只覆盖这两种规则，不能确认作者实际漏报，也不能判定原文错误。

测试在三块小例中独立合并完整记录的成对概率，并与脚本枚举核对。忽略标签会使条件熵保持不变或增加，相干信息保持不变或降低。若先算熵后平均，就把本应丢失的信息又算了进去。

## 运行与依赖

只用 Python 标准库。脚本 `scripts/cat_outer_flag.py` 依赖 `scripts/cat_capacity.py` 的 `cat_flags`、`conditional_information`、`threshold`，并读取 `results/cat-capacity-20261214/reference.csv`；不需要论文 PDF、网络或绘图库。独立测试在 `tests/test_cat_outer_flag.py`，4 项通过。

从 `research/quantum-paper-lab/directions/qec/` 运行：

```sh
python3 -B scripts/cat_outer_flag.py --output results/cat-outer-flag-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_cat_outer_flag.py
```
