# 图3D：K=6 交换对称五原子相位凸包协议

固定于正式运行前。来源：[quant-ph/0505054v1 图3](https://arxiv.org/pdf/quant-ph/0505054v1)、[PRA 72, 032333 式(1)(2)与图3](https://authors.library.caltech.edu/api/records/xcpmd-42277/files/DUApra05.pdf/content)。原图四点沿用既有 curves.csv 矢量读数；回查 results/neutral-gates-20261214/protocol.md，未确认可复用作者程序，本轮未重新联网。

固定输入为 results/neutral-quadrature-20261216/metrics.json（SHA256 8bca6b34e8cc27e649f0f1fa21eaccc21737272383cfcca33bd216f2fc6dad04），物理模型与 NEUTRAL_QUADRATURE_COMPARISON.md 相同：κ=γs=1，T=210，g_i(t)=3+sin(t/6+φ_i)，高斯输入在 [0,210] 平方归一，a=1 为正文、a=.5 为诊断。只取 K=6 的逐活跃多重集损失（m=1..5，461项）及归档 dt=.1、.05 两组，不新增积分。

固定比较集合：K=6 相位节点上的任意交换对称五原子相位联合分布，各 N=2..5 取同一五元分布的边际。枚举全部 C(10,5)=252 个五元多重集 R。对每个 R，m 活跃子集按无放回超几何权 ∏C(R_i,S_i)/C(5,m) 求条件均值 E_m(R)，再以 C(N,m)/2^N 混合得顶点 v_N(R)（m=0 损失为零）。任意交换对称五元分布都对应这些顶点凸包中的混合。

主指标为凸包能否同时落入原图四点容差盒；原容差固定 0.00022184300341296929，不放宽。先查坐标轴；否则用相位一单纯形求可行稀疏权重或对偶分离向量，候选可有理化，最终核对全部252个顶点 d·v>max_box d·x（或直接核对可行权重）。独立均匀五元分布权重为 5!/(∏r_i! 6^5)，与输入 metrics.json 的 K=6 独立均匀值交叉核对。dt 减半检验用归档 dt=.1 与 .05 两套损失重复全部顶点、分离与均匀核对。

预算与选取：仅 Python 3.11 标准库，确定性 UTF8/LF 输出 metrics.json 与 comparison.csv；无训练、拟合、择优或连续相位外推。选取 K=6、dt=.05 为主报告。不将网格凸包结论外推为连续相位结论，也不据此声称找到作者分布；候选未通过顶点核对时记 unknown。
