# 图 12 双分量复跑

固定四局域 0/1 激发、q=0.1 和 R=8pr/(3q²) 的大真空根。M 沿用式 (30) 的 0.55 功率反射率、第一输出臂 0.60 功率透射率与逐行归一。主指标为条件单激发的 Δ=1−ΣFᵢ²。无训练。

把 q 和 p 按两组份额分给两项乘积态。若某项分得质量 qₖ、pₖ，其赔率总和即 s=qₖ/pₖ。令 d 为单激发方向的占据概率，该项多激发质量为 qₖ[s e₂(d)+s²e₃(d)+s³e₄(d)]，eⱼ 为基本对称多项式。共同调节非主导局域赔率并逐个封顶于主导值，直至两项多激发质量之和达到目标 r。该过程把概率从较大坐标转向较小坐标，各 eⱼ 单调不减。定位分量直接使用一个计算基乘积态，贡献 qₖ，且 pₖ=rₖ=0。

预算每点九个起点，取旧双分量一组、纯态四组、定位四组。每组至多 36 轮坐标变动，每次可行求解最多二分 44 次。每点最多 4041 次候选计算。展开每组最终态的全部 16 振幅，复算概率、F、Δ 和 R，检查权重及归一，再用旧观察器交叉计算。按 Δ 选最小的可行态，加 1e−10 保护量后与旧上界取小。只搜索实局域振幅的两项混合，浮点未作定向舍入。

输入均从 control 自定位，分别为 `results/w-hull-20261216/metrics.json`（上下界）、`results/w-dual-20261215/metrics.json`（起点）和 `results/w-output-20261215/comparison.csv`（图 12 separable、arm=1）。在 control 下运行：

```sh
python3 -B scripts/w_cohorts.py --output replay/w-cohorts/metrics.json
python3 -B -m unittest discover -s tests -p test_w_cohorts.py
```

Python 3.11.15 在临时目录实跑，CLI 约 1.6 秒，测试约 3.7 秒。测试从临时目录两次调用 CLI，比较 JSON 和 CSV 字节，并从 JSON 重新构建四点的可行态。
