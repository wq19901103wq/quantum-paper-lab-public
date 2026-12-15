# Colmenarez 图 5a 与补图 S4 的复位噪声

**两基不能共用同一个额外复位错误比例。** 在整次试验随机切换两种电路的模型中，Z 基需要至少 97.4035% 的试验再加一次复位翻转，X 基至多允许 0.6234%。这里的翻转随制备基改变。若两边都只加物理 X 错误，X 基的探测事件和逻辑翻转分布保持不变，两图无法排除这种解释。两种改动都属于本地诊断，作者实际使用的作图电路仍待确认。

[正式版图 5 和数据声明](https://doi.org/10.1038/s41534-026-01362-4) · [补充 PDF 第 4 页 S4](https://static-content.springer.com/esm/art%3A10.1038%2Fs41534-026-01362-4/MediaObjects/41534_2026_1362_MOESM1_ESM.pdf#page=4) · [作者 v1 电路](https://doi.org/10.5281/zenodo.18014961) · [计算约定](results/colmenarez-mirror-20261215/protocol.md) · [运行记录](results/colmenarez-mirror-20261215/run.json)

## 正式补图比对

按论文标题检索 GitHub 后，从期刊 Data availability 回到 Zenodo。数据声明列出 18014961，DataCite 的[版本关系](https://api.datacite.org/dois/10.5281/zenodo.18219737)还列出 18219737，后者文件请求返回 403。沿用已核对 SHA-256 的 v1。[文献 54 的 stabgraph](https://github.com/davamaro/stabgraph/tree/7caad4885ad5f2c5b1893b93865d25867d7ebba7)中未找到作图电路。

从期刊网页的 Supplementary Information 链接取得 PDF。第 4 页上半为 S3 电路，下半为 S4 四个面板。用每个面板的三条横轴刻度和六条纵轴刻度恢复对数坐标，按圆点与三角形读取全部 487 个标记。与[预印本源图](https://arxiv.org/src/2601.05113)比，标记中心最大相对差 **0.031662%**，低于既有跨版本 0.2% 标准。重复绘制的测量基线去重后有 362 个条件。用正式版中心重算双批残差，按原容差仍通过 360/362，超差条件不变。[逐标记对照](results/colmenarez-mirror-20261215/s4.csv)保留 b、d 中重复的非旋转 ME 超差点。

初次直接套用预印本的误差棒解析，面板 a、d=7、索引 4 的线性中点检查失败。期刊缩放后短误差棒端点的相对误差较大，因此只独立核对标记中心，保留原图半误差棒及容差。未将两版当成两批样本。

## 电路和结果

采用论文式 (1)–(3) 的复位翻转和 CX 后退极化，末端理想读出。ME 为论文基线，UE、UEA 为两种编码方案。补图覆盖三方案和两布局，新增采样仅考察旋转 UEA。每个码距 15 档 p，索引 0–7 各 500 万次，其余各 100 万次。原电路取[首批 X 基结果](COLMENAREZ_PLUS_COMPARISON.md)比较相同预算，双批结果仍见[跨基报告](COLMENAREZ_BASIS_COMPARISON.md)。无训练或种子择优。

按参与 CX 且编号不小于 d² 找到桥接位，逐位确认首层 CX 前仅受 RX 与一次独立 Z_ERROR(p)。在该位置追加 X_ERROR(p) 后，75 组未分解的探测器错误模型均与原电路一致，沿用原计数。追加 Z_ERROR(p) 则等效为一次概率 2p(1−p) 的 Z 翻转，75 组模型也逐项符合这一等式。对追加 Z 的电路独立采样 2.35 亿次并按原 PyMatching 方法解码。可读点由 64/64 通过降至 1/64，仅 d=7、索引 2 仍通过。另 11 点缺图值。

下表为 p=0.01，各列单位为每百万次试验的逻辑错误数。Δ 取加 Z 减原图。T 保持原定义 3√(h²+q(1−q)/N)+0.002q，q 是图值，h 是线性半误差棒。

| d | 图值 | 原电路 | 加 Z | Δ | T |
|---:|---:|---:|---:|---:|---:|
|3|7289.815|7261.8|10737.8|3447.985|154.331|
|5|3326.102|3327.2|5556.2|2230.098|101.261|
|7|1409.503|1351.2|2610.6|1201.097|64.455|
|9|549.102|551.6|1160.4|611.298|39.584|
|11|209.801|216.0|493.4|283.599|24.219|

[全部 75 组](results/colmenarez-mirror-20261215/comparison.csv)保留原计数及新计数，pL、delta、outside 指追加 Z 分支。沿用[Z 基诊断](COLMENAREZ_BRIDGE_COMPARISON.md)，对每点求 |(1−λ)原值+λ附加值−图值|≤T 的 λ∈[0,1]，再取交集。Z 基 67 点中 d=3、索引 13 要求 λ≥0.97403471，X 基 64 点中 d=3、索引 6 要求 λ≤0.00623391。[范围汇总](results/colmenarez-mirror-20261215/metrics.json)只适用于两种固定电路整次混合、固定有限采样与读图容差，不能解释成每一位独立触发概率的置信区间。

## 复算

在 qec 目录用 Python 3.11 运行。首行仅需标准库及随库归档。采样和测试使用 Stim 1.16.0，解码另用 NumPy 1.26.4 和 PyMatching 2.4.0。重读补图使用 pdftocairo 26.06.0。将上方原包及补图分别保存为 surface_code_encodings.zip 和 s4.pdf。

```sh
python3 -B scripts/colmenarez_mirror.py --output replay/mirror/metrics.json
python3 -B -m unittest discover -s tests -p test_colmenarez_mirror.py
python3 -B scripts/colmenarez_mirror.py --sample --workers 6 --archive surface_code_encodings.zip --output replay/sample/metrics.json
python3 -B scripts/colmenarez_s4.py s4.pdf --output replay/mirror/s4.csv
```

同环境重采样所得计数、指标与表格逐字节相同。换用其他处理器指令集或软件版本时，固定种子仍可能产生不同样本。
