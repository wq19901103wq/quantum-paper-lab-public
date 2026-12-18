# Yan 等表 2 实际逐层周期：计算约定

## 来源、图表与目标

目标为出版版 Yan 等论文第 8 页表 2 的 TCN 四行（d=3、5、7、9）：MAC 与 VP1802、VP1902 周期。正文第 3.3 节第 6 页给周期公式及平台并行度；表 6 第 19 页给层规格与位置数；附录 D.2 第 25 页说明剪枝范围和输出层保护。出版版、作者仓库检索和可复用项目记录沿用前作 [YAN_RESOURCES_COMPARISON.md](../../YAN_RESOURCES_COMPARISON.md)。

MAC 容差按印刷末位半格：983K 为 ±500，其他三项按其印刷精度为 ±50,000。周期目标为表中整数 ±0.5。每层先分别向上取整，再求和并乘 1.1，保留该乘法的未舍入结果。

## 模型、基线和预算

模型为七个参与全局剪枝的卷积/逐位置线性层，以及受保护的分类输出层。逐层 MAC 为 retained×uses；受保护输出层只使用一次。分别计算作者程序输入 T×H×W，以及表 6 输入 r×H×W（r=d），保留完整空间网格。输入逐层 retained 数和保护标志取自 results/yan-resources-20261215/layers.json，作者版本 aeca633b4c30022193dfe1b18a41e860d3496b87，记录 seed 17。复用的是层计数，不声称训练后权重或种子 17 掩码一致。

论文表 2 为原文基线；作者归档结构和留存数是本地固定参照；以表 6 的 r 替换 T 是本地尺寸诊断。无训练、重剪枝、精度选择或硬件测量；预算为 Python 3 标准库离线整数计算。印刷 MAC 窗口内枚举整数共用位置数 S，筛选同一固定逐层掩码同时命中 MAC、两平台周期容差的值；反推仅供诊断。

## 复跑

在 qec 目录：

```sh
outdir="$(mktemp -d)"
python3 -B scripts/yan_layer_clocks.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_yan_layer_clocks.py
```

默认输入归档 JSON；仅 Python 3 标准库。脚本将 metrics.json 和同目录 comparison.csv（LF 行尾）写入临时输出目录。
