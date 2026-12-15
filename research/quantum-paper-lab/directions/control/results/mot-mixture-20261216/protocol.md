# MOT 图4b：200 配对种子共同加权的固定协议

原文：[Reinforcement learning in cold atom experiments](https://doi.org/10.1038/s41467-024-52775-8)，Nature Communications 15, 8532 (2024)；[图4](https://www.nature.com/articles/s41467-024-52775-8/figures/4)。作者发布 1.0 与本地兼容移植的回查见 [COLD_ATOM_COMPARISON.md](../../COLD_ATOM_COMPARISON.md)，轨迹原文对照见 [MOT_TRAJECTORIES_COMPARISON.md](../../MOT_TRAJECTORIES_COMPARISON.md)（作者项目 https://github.com/MPI-IS/RL-coach-for-MOT/releases/tag/1.0）。本次只做既有归档的离线诊断，不新增训练或采样。

## 指标、模型与判据

固定本地最终策略（训练种子 42）的归档 `results/mot-fig4b-20261211/trajectories.npz`：200 个配对种子 0..199、条件 no_shift/with_shift、25 步。比较量为命令红失谐 C=-set_MHz/Γ，Γ=6.063 MHz，复用 `mot_trajectories.py` 的 NPZ/CSV 读取与配对核对。

共同非负权重模型：取同一组 w_s≥0、Σ_s w_s=1 用于两条件全部步；加权均值 μ_{c,k}(w)=Σ_s w_s C_{c,s,k}。原容差固定 τ=0.01Γ：要求 |μ_{c,k}(w)−P_{c,k}|≤0.01 对两条件全部 50 个点同时成立。P 为 `paper-curves.csv` 的期刊矢量线读数（三位小数）。

预跳步 1..15 两条件逐种子命令完全相同，故 μ_{0,k}=μ_{1,k}，该共同均值须同时落入两条件 P±0.01 的交集；检查交集与可达范围 [min_s C,max_s C] 是否矛盾。可行性优先用单坐标范围下界；另对每对坐标的 200 点凸包检查轴与凸包边法向支撑线，给出可验证的两坐标凸包分离下界。仅当严格下界大于 τ+10⁻¹² 才判已排除；若有显式权重满足全部约束则给可行见证；两者皆无记为未决，不宣称无解。若全程 1..25 已由早期矛盾排除，仍单独分析后段 16..25。

## 基线、预算与选取

基线为同一批 200 种子的等权均值（w_s=1/200），逐点重算 50 个均值、差值、样本 SD 及种子范围；论文目标为上述既有矢量读数。新增训练 0、环境步 0、调参 0；不重训、不重采样、不筛选种子或步，不放宽容差，不以子集改善代替全部约束。仅分析固定策略和这 200 个配对轨迹内的共同种子重加权，不推断作者采样或全部可能种子。

输出 `metrics.json` 与同目录 `comparison.csv`。仅用 Python 3.11 标准库。
