# Birnbaum 补充图 1 zz 双峰宽度比较协议

原文为 K. M. Birnbaum 等，Nature 436, 87–90 (2005), DOI 10.1038/nature03804；正式补充材料第 2 页图 1 黑色虚线。原文只有曲线，没有峰高、峰位、半高交点或 FWHM 数表，这些均为本地读图的补充几何量。原主指标仍是 T 与 log10 g²(0)，半线宽分别为 4.17899/(2×5302.13)=0.0003940859616795514 T、4.17899/(2×35.001) log10 g² 单位；本项只诊断 T 峰几何。

模型沿用归档：Cs F=4→F′=5 全磁子能级、简并双偏振腔模、自发辐射与腔衰减，z→z，(g0,κ,γ)/2π=(50,1,1) MHz，空腔共振光子数 0.05。原文基线为黑虚线，本地固定参照为同失谐稳态。无训练、参数搜索或择优，训练预算为零；截断 4 为报告值，既有 3/4 最大相对变化 0.01471%，限值 1%。不重算稳态。

输入仅为 results/birnbaum-zz-20261215/comparison.csv 的 344 个 quantity=T 行。沿知识索引稳定 ID birnbaum-zz-comparison、birnbaum-ideal-comparison、birnbaum-grid-comparison、birnbaum-normal-comparison、birnbaum-calibration-comparison、birnbaum-quantization-comparison。作者代码检索沿 BIRNBAUM_IDEAL_COMPARISON.md：检索到 Gasparotto 课程项目与 Sivakumar 双能级示例，未确认作者作图代码。沿用 scripts/birnbaum_blockade.py 的物理求解器和 scripts/read_birnbaum_figures.py 的图形读取；本次只复用归档 CSV，不求解、不重读 PDF。

精确重复 x 合并为均值，次数及读数范围保留。两个最高内部局部峰定左右峰，中间最低点分区。峰高取每侧全区间最大节点；峰可能位置的保守候选覆盖该侧所有节点。半高交点仅在相邻唯一 x 输入节点线性插值；不识别虚线空隙，属于本地比较约定。横轴 x 为原图无量纲失谐，T/峰高无量纲，FWHM 用 x 单位。宽度不能与 T 方向半线宽直接比较。

宽度误差分析中，段并集界及峰位节点界仅为必要保守条件，不构造可行扰动时只能写“未被保守界排除”，不能称纵误差已解释。误差容差按每点独立 ±T 半线宽；区间重叠不等于存在一组同时满足约束的扰动。复核时另加宽度的构造检验，按 25%、75% 峰高分带施加相反的纵移，在半线宽内二分，只有重新插值后宽度绝对差不超过 10⁻¹⁴ 才报告该例。此项不改变原始顶点或逐点判定。原始图无数值峰指标，因此不虚构作者数值、差值或容差。
