# 双偏振腔的固定符号比较

[原比较](../../BIRNBAUM_FORT_COMPARISON.md)及[预定点和红线条件](../birnbaum-blockade-2005-20261213/diagnostic-plan.md)。F=4→F′=5，(g₀,κ,γ)/2π=(33.9,4.1,2.6) MHz，空腔共振光子数 0.05。沿用式（3）的各磁子能级 β 值。固定 Δ/2π=+4.4 MHz、U/2π=−43 MHz，另算其余三种符号组合。各组对两个偏振共同施加相同条件，无训练、不逐线选优，保留全部原图顶点。

主结果取总激发上限 4。比较上限 3 与 4 的光子数、二阶阶乘矩、关联和透射，相对变化小于 1%，沿用原物理性检查。按纵向绝对差比较，log₁₀ g⁽²⁾(0) 允许 0.0355，T 允许 0.00164。新状态只计算原档缺失的组合；同偏振同失谐的两个观测量共用一次求解。

从 control 目录用 Python 3.11 标准库复算。真正求解另需 QuTiP 5.3.1、SciPy 1.12.0 与 NumPy 1.26.4。

```sh
r=results/birnbaum-signs-20261215
python3 -B scripts/birnbaum_signs.py --states "$r/states.csv" --output replay/signs/metrics.json
python3 -B -m unittest discover -s tests -p test_birnbaum_signs.py
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/birnbaum_signs.py --simulate --workers 4 --output replay/signs/new/metrics.json
```

若计算中断，可在最后一条命令中加入 `--states replay/signs/new/states.csv` 从该次最近保存的状态继续。
