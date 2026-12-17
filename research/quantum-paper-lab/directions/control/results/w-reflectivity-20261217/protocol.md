# Lougovski 图 11、12 的 2+2 分割反射率诊断

对象是 Lougovski 等，arXiv:0903.0851v1，图 11、12 的 2+2 曲线。原文主指标为式 (30) 逐投影归一后的方差和 Δ=ΣᵢFᵢ(1−Fᵢ)=1−ΣᵢFᵢ²。原文图形读数来自本地既有记录 `results/w-state-20261214/loss.csv`，先前输出损耗比较及固定条件值来自 `results/w-output-20261215/comparison.csv` 和 `W_OUTPUT_COMPARISON.md`。不重复原输入、级间和路径搜索。

模型沿用式 (18)、(25)–(30) 的四模实分束器网络与 2+2 双块乘积态。q=0.1，R=8pr/(3q²)，p+q+r=1 取大 p 根。唯一延拓变量为同图共同的分束器功率反射率 η。图 11 的原值 0.50，图 12 的原值 0.55。损耗固定在输出端一臂，功率透射率 0.60，依式 (30) 逐行归一。该位置的统一振幅衰减在行归一中消去。比较基线是各图原功率反射率下的旧结果。原图仅提供数字化 Δ，逐点允许绝对偏差 ±0.02，不增添随机训练或挑点规则。每点反解可行 η 集，最终只接受整图区间交集非空，即同图一个 η。η 限于物理区间 [0,1]。

先前的输出端下界与候选态见[固定反射率对照](../../W_OUTPUT_COMPARISON.md)，作者实现检索见[既有记录](../kimble-crosscheck-20261214/README.md)。初稿用 20,000 段扫描单一见证态。复核时发现该方法遗漏反射率对称分支，改用[下界和达到下界的构造](../../W_REFLECTIVITY_COMPARISON.md)解析反解整条最小值曲线，保留原图、容差和选点。独立展开态并比较 201 个网格点和所有端点。每图的六点各用同一个反射率。只将变动反射率作为诊断，单列原文固定反射率下的差值。

在 control 目录复跑

```sh
python3 -B scripts/w_reflectivity.py --output results/w-reflectivity-20261217/metrics.json
python3 -B -m unittest discover -s tests -p test_w_reflectivity.py
```
