# Lougovski 图 11、12 的共同分束器角度零点诊断

对象为 Lougovski 等，arXiv:0903.0851v1，式（18）、（25）–（30）及图 11、12 的 2+2 输出端网络。原文主指标为逐投影归一后的方差和 Δ=ΣᵢFᵢ(1−Fᵢ)=1−ΣᵢFᵢ²。原图十二个数值及读图误差沿用 `results/w-state-20261214/loss.csv`（固定条件比较另见 `results/w-output-20261215/comparison.csv`）。图 11、12 印刷功率反射率分别为 0.50、0.55，θ=arcsin√η。唯一诊断参数为两图共用 δ，令两角均为 θ+δ，且 0≤θ+δ≤π/2。

沿用 `W_REFLECTIVITY_COMPARISON.md` 的输出端单臂功率透射率 0.60、式（30）逐投影归一及 2+2 双块乘积可达态。统一输出衰减在逐行归一后消去。每点 q=0.1，R=8pr/(3q²)，p+q+r=1 取大 p 根。固定基线为 δ=0。逐点目标为 |Δ−Δ原图|≤0.02。选取规则是十二点共同满足，求出全部闭区间而不逐图择优。将区间端点和中点以及基线代入 4×4 实分束器网络及显式可达输入态计算 Δ，并与原解析下界/可达值及容差带对照。

确定性标准库计算，无训练、随机种子或调参预算。解析反解区间，网络求值仅用于核对，不按网络数值重新选择区间。作者实现检索及原文范围沿用 `results/kimble-crosscheck-20261214/README.md` 与 `results/w-reflectivity-20261217/protocol.md`。已查题名、DOI、arXiv 编号和主题词，未发现作者实现。原条件的旧数值仅作基线参照，角度偏移是物理标定诊断，不构成原文仿真通过。

复跑命令为 `python3 -B scripts/w_common_angle.py --output results/w-common-angle-20261217/metrics.json`（并写出同目录 `comparison.csv`）。`python3 -B -m unittest discover -s tests -p test_w_common_angle.py`。
