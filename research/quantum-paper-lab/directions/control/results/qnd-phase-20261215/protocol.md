# Kimble 图 4 固定角虚线的相位写法对照协议

按 [gr-qc/0008026v2](https://arxiv.org/pdf/gr-qc/0008026v2) 第 9 页图 4 的固定压缩角虚线（式 (52) 区域）比较。固定 `p=1`、`s=e^{-2R}=0.1`、振幅相对容差 3%，沿用 [qnd-optics 归档 reference.csv](../qnd-optics-20261215/reference.csv) 的全部 101 个 `fixed` 顶点（SHA256 `4e6f21a7773bbd626054ca89f7172cf90084cf1b5a3c1152362d999757b6cb2a`）。先查 [QND_OPTICS_COMPARISON.md](../../QND_OPTICS_COMPARISON.md) 与 [QND_FIXED_COMPARISON.md](../../QND_FIXED_COMPARISON.md)，本次只换式 (52) 的角度/相位读法，不重复 qnd-fixed / qnd-minimax 的固定协方差搜索，不做逐点拟合。

## 固定口径

- `x=Ω/γ`，`K=2p/[x²(1+x²)]`，图中振幅 `A=√W/x`，`W=Sh/h_SQL²`。
- 论文固定角印作 `λ=−π/4`；本地协方差约定 `a=cosh2R−sinh2R·cos2λ, b=cosh2R+sinh2R·cos2λ, g=sinh2R·sin2λ`，交叉项符号相反，故论文 `λ_paper` 对应本地 `λ_local=−λ_paper`。本脚本统一用本地约定，正文两处分别注明。
- 全部为确定性闭式计算：无训练、无随机、无逐点拟合、无参数搜索。每个候选的角度与压缩量都来自论文数值或明确的本地读取，不从曲线反推。

## 候选方案

`paper`=论文公式/约定可直接支持；`local`=仅本地假设，脚本与报告明确标注。

| # | 名称 | 依据 | 闭式（`A=√W/x`） |
|---|------|------|------|
| 1 | `eq52_direct` | paper | 固定输入角、相位读出，直接式 `W=[s(K+1)²+(K−1)²/s]/(4K)` |
| 2 | `eq52_rotated` | paper | 同一曲线，旋转相位式 `W=(1+K²)/(2K)·[cosh2R−sinh2R·cos2(λ−Φ)]`，`Φ=arccot K`，`λ=+π/4` |
| 3 | `eq52_multiplier` | paper | 同一曲线，乘子式 `W=[cosh2R−sinh2R·sin2Φ]·(1/K+K)/2` |
| 4 | `si_p1` | paper | 压缩输入最优频变角（论文 `λ=−Φ`，本地 `λ=+Φ`）、相位读出；Eq. 48，`s(1/K+K)/2` |
| 5 | `vo_p1` | paper | 真空输入、变分读出 `ζ=Φ`；Eq. 58，`1/(2K)` |
| 6 | `sv_p1` | paper | 固定输入 `λ=π/2`、变分读出 `ζ=Φ`；Eq. 73，`s/(2K)`，此处 `p=1` |
| 7 | `rot_lambda_minus` | local | 旋转相位式取 `λ=−π/4`（角度符号的另一读法） |
| 8 | `rot_angle_beta` | local | 旋转相位式把频率相关角 `Φ` 换成臂腔相位 `β=arctan x`（角度近似） |
| 9 | `rot_angle_beta_comp` | local | 把 `Φ` 换成 `π/2−β=arccot x`（角度近似） |
| 10 | `rot_angle_one_over_K` | local | 把 `Φ` 换成低频首项 `1/K`（低频角度近似） |
| 11 | `conf_readout_pi4_vac` | local | 真空输入、固定读出角 `θ=π/4`（“固定角”放到读出端） |
| 12 | `conf_sq_readout_pi4` | local | 压缩输入最优频变角、读出夹在 `θ=π/4` |
| 13 | `conf_input_pi4_varread` | local | 固定输入 `λ=+π/4`、变分读出 `ζ=Φ`（输入夹住的 VO） |
| 14 | `lf_input_lambda0` | local | 输入角固定为低频最优 `λ=0`、相位读出（低频相位） |
| 15 | `lf_eq52_angle0` | local | 旋转相位式把频变角固定为低频极限 `Φ=0` |

## 输出与复跑

脚本在指定目录写 `metrics.json`（逐方案 `pass_3pct`、最大/平均相对偏差、最差点、式 (52) 三种写法一致性、读取基线）与 `comparison.csv`（长表：101 点 × 15 方案逐点差值）。运行与测试在方向目录执行，只用 Python 标准库：

```sh
python3 -B scripts/qnd_phase.py --outdir results/qnd-phase-20261215
python3 -B -m unittest discover -s tests -p 'test_qnd_phase.py'
```

`--outdir` 可指向任意目录（例如临时目录），输出文件相对路径与命令保持一致。
