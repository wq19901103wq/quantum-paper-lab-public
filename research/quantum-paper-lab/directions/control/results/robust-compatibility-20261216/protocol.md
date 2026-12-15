# 图5与图6的物理兼容性预定条件

来源：[正式版](https://doi.org/10.1103/4zzl-qbsf)第8页附录A图5、6；原文与公开实现检索沿用[既有记录](../../ROBUST_WAVEFORMS_COMPARISON.md)和[训练记录](../../ROBUST_GATE_COMPARISON.md)。2026-11-02及后续以论文编号检索未确认作者代码、权重；预印本2505.02054v1不含这对图，作者数据为合理请求取得。此处复用已入库正式版读数，不声称新增联网检索。

固定模型：U=c0 I−i(cx X+cy Y+cz Z)，实系数单位范数，θ=2 asin(sqrt(k/10))，F=c0 cos(θ/2)+cx sin(θ/2)，保留符号，不取绝对值或平方。按四个平方系数笔画与[reference.csv](../robust-waveforms-20261215/reference.csv)全部区间求可达log10(1−F)，再与图6所有笔画段分别求交。平方区间仅裁到物理范围[0,1]，不扩大笔画，不把双区间的空隙填平。

主指标是有同一四维向量作见证的兼容点数；训练区|δ|≤0.4共187点，图6缺读8点单列；训练区外682点另列。图5与图6不能共同读取时不算兼容或不兼容。每个连通符号矩形与圆环分别枚举顶点、边圆交点、圆上切点求F范围，再在目标F直线上求见证。数值运算保护量为3e−14，仅用于浮点边界，不是读图容差。原容差仍是入库笔画：中心线图5半宽0.365 pt、图6半宽0.3795 pt，其余使用填充轮廓。

基线单列已归档4096段真实传播的paper_pulse、archived_model和rectangular，读取既有comparison.csv，不重新传播、不以几何可行向量替换控制脉冲。原传播模型两能级封闭系统，T=2π，α=0，Ω=A exp[i(φ+δt)]。归档2048/4096段系数差1.89e−6，8192段未改变训练区判断。

预算：本次零训练、零优化、零搜索初值；遍历全部11角度×79失谐点，无筛选。每个分支按固定枚举顺序取首个可验证见证，见证只是存在性说明，不是逐点选参产生的控制方案。论文训练约10⁴步、每批约1000，作者权重与完整设置仍缺。图形自洽不作为作者训练或门族动力学复现。

执行（control目录，Python3.11兼容标准库）：

```sh
python3 -B scripts/robust_compatibility.py --output "$TMPDIR/robust-compatibility/metrics.json"
python3 -B -m unittest discover -s tests -p test_robust_compatibility.py
```

确定性输出metrics.json和同目录comparison.csv，UTF-8、LF，不含耗时或本机路径。正式结果入口：[metrics.json](metrics.json)、[comparison.csv](comparison.csv)、[run.json](run.json)。
