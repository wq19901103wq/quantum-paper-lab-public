# 逻辑加态 S4 旋转 ME d=11 持续偏差核查约定（2026-12-17）

## 对象与固定口径

- 论文：Colmenarez 等，arXiv:2601.05113 / npj Quantum Information 12, 159 (2026)，逻辑加态补图 S4。
- 核查点：X 基、旋转布局、测量编码 ME、d=11、index=5、p=0.00517947。既有 500 万次错 17 次；追加 5,000 万次错 150 次；合并 5,500 万次错 167 次，pL=3.0363636363636364×10⁻⁶。原图中心 q=1.3999772222885391×10⁻⁶，线性半误差棒 h=3.741164513540635×10⁻⁷。
- 既有判据不变：`|pL-q| <= T`，`T = 3√(h²+q(1-q)/N)+0.002q`。合并样本 N=5,500 万；不换种子、不改容差、不新增采样。
- 作者电路包路径：`.upstream/zenodo-18014961/surface_code_encodings.zip`，预期 SHA-256 `c9f3d465ee495d51e403725b28a0dcfb68d2a085a57734a0dfd2b657c5a7bd25`。既有归档记录表明包内有 `plot_main.py` 和 `noisy_circuits` 纯文本 Stim 电路。
- 快照输入检查：当前私有 Git 快照中 `.upstream/` 不存在（该目录在原仓库被 `.gitignore` 排除，未随快照提供）。若运行时仍不可用，必须诚实标记 `direct_zip_audit=false`，不得伪称已直接解压读取；此时改用既有归档运行元数据、归档读图与归档模型诊断，并把压缩包缺失列为限制。脚本保留完整的标准库 `zipfile` 直接审计路径，补齐压缩包即可复核。

## 核查步骤（仅 Python 标准库，新增采样 0）

1. **作者脚本与电路审计（压缩包可用时直接执行；否则记录缺口）**
   - 用 `zipfile` 直接读取 `plot_main.py`（及同包采样/解码脚本），核对：对 X 态 ME 电路使用哪种读出、可观测量的定义、是否对试次作后选择、误差棒公式及其行号。
   - 提取 `/noisy_circuits/.../rotated_surface_code/measurement_encoding/X/d11/...index 5...stim` 电路文本，按 `TICK` 分层统计：CX 对数、纠缠层数、R/RX/CX 之后的噪声指令数、DEPOLARIZE2/X_ERROR/Z_ERROR 目标数、噪声概率、MX 目标数与 Z 基测量目标数、`OBSERVABLE_INCLUDE` 数。
   - 对照表 1 的 CX 数、层数与编码测量有无，并核对 `scripts/colmenarez_plus.py` 的约定：加态所有方案末端都有 MX（数据读出），ME 的编码检查是 Z 基读数（M/MR/MZ/MRZ），不能把末端 MX 当作 ME 检查；验证采样是否原样使用作者电路和未分解 DEM 的 MWPM。

2. **既有 5,500 万计数复核**
   - 读取 `results/colmenarez-highcount-20261216/metrics.json` 的本点记录，重算 pL、delta、T、Wilson 区间及超出比；不新增采样。
   - 分别报告旧批 17/500 万、新批 150/5,000 万与合并 167/5,500 万的稳定性。

3. **误差棒与后选择假设**
   - 比较三种候选：作者示例脚本归档记录所称 `h=q(1-q)/√N`、泊松近似 `h=√(q/N)`、二项（Wald）标准误 `h=√(q(1-q)/N)`。由图上 h 反推隐含 N；检查 q×10⁷ 离最近整数的距离。
   - 引用既有 `results/colmenarez-counts-20261215/metrics.json` 对全部 362 个可读加态点的模型相容性（N=10⁷、z=1；ε=10⁻⁵、5×10⁻⁵、10⁻⁴），说明该低 q 点本身无法区分泊松与二项，但全图可区分；并判断是否有后选择迹象。
   - 若压缩包可用，直接读取 `plot_main.py` 的相关代码行作为一手证据；若不可用，明确标注证据来自既有归档审计记录。

4. **结论边界**
   - 区分“本地 5,500 万计数相对原图中心的持续偏差”和“原图点的成因”。报告 delta/T、相对二项标准误的 z、泊松上尾概率，以及若按原图 N=10⁷、中心约 14 次时反过来的低尾概率。
   - 不把另一种误差棒解释当作已确认的作者配置；不因核查结果修改旧容差或旧计数；不把缺失压缩包下的结构推断写成直接从 d=11 噪声电路读出的事实。

## 输出

- `results/colmenarez-me-d11-20261217/protocol.md`（本文件，先写）
- `results/colmenarez-me-d11-20261217/metrics.json`：计数、统计量、误差棒审计、电路审计、证据缺口与结论
- `results/colmenarez-me-d11-20261217/comparison.csv`：单行逐项对照
- `results/colmenarez-me-d11-20261217/run.json`：含 status、exit_code、command、sha256
- 更新 `COLMENAREZ_PLUS_COMPARISON.md`
- 新增 `tests/test_colmenarez_me_d11_check.py` 并通过
