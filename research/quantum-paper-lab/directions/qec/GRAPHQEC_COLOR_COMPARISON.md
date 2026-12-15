# GraphQEC 三角颜色码的两条曲线和表 1

**复现了[图 S1 下排](https://arxiv.org/pdf/2502.19971v2#page=32)中码距 3 的两条曲线。** 在作者的 [[7,1,3]] 电路噪声下，GraphQEC 与 Concat-Matching 各 14 个点都在预定三倍合并标准误内。原图不对该码距做阈值拟合。表 1 同一码的三方法比较仍有一项超差。本文只计这两条曲线的部分复现。

![左图为图 S1 两系列原标记与本地预测，右图为三组 BP-OSD 计数相对同一穷举模型的偏差。](results/graphqec-color-20261216/comparison.png)

左图将原文双对数坐标换成线性百分比，以便看清绝对差异。右图阴影为正负三倍各组标准误，断线处没有同一物理错误率的数据。[原图坐标](results/graphqec-color-20261216/s1.csv) · [42 个点的数值及差值](results/graphqec-color-20261216/comparison.csv) · [计数与输入摘要](results/graphqec-color-20261216/counts.json)

## 物理错误率为 0.005 时

[Hu 等预印本 v2 第 15 页表 1](https://arxiv.org/pdf/2502.19971v2#page=15)报告每轮逻辑错误率。下表差值均为本次减对应参照。每组 80,000 次。判定使用首发原始计数计算出的未舍入值。

| 方法 | 原文印数 | 首发重算 | 本次 | 相对印数 | 相对首发 | 三倍合并标准误 |
|---|---:|---:|---:|---:|---:|---:|
| GraphQEC | 0.0252 | 0.02515240 | 0.02596688 | +0.00076688 | +0.00081448 | 0.00144304 |
| Concat-Matching | 0.0364 | 0.03638811 | 0.03626699 | −0.00013301 | −0.00012113 | 0.00175396 |
| BP-OSD | 0.0384 | 0.03844728 | 0.03663541 | −0.00176459 | −0.00181186 | 0.00178714 |

三者的排序与论文一致。BP-OSD 在这里相差 −3.042 个合并标准误，超过门槛。按相同方法比较全网格，BP-OSD 通过 7/14，超差点为 0.0015、0.005 至 0.0075。神经网络用发布权重推理，未做[补充表 S1](https://arxiv.org/pdf/2502.19971v2)的 80 万步训练。也未覆盖其他码距、全部码族、作者 GPU 内核与速度指标。

## 怎样找到对应版本

[上次](GRAPHQEC_STATISTICS_COMPARISON.md)只能用 345 行首发表。[新版说明第 10 节](https://github.com/Fadelis98/graphqec-paper/blob/121405599013db25a669f3c9b7f48da10484ddff/REPRODUCTION.md)和 [DataCite](https://api.datacite.org/dois/10.5281/zenodo.24387907)都提到 414 行原表。Zenodo 返回 403，沿[作者所有发布标签](https://github.com/Fadelis98/graphqec-paper/releases)回查，发现 [GitHub v2 单独发布的 CSV](https://github.com/Fadelis98/graphqec-paper/releases/download/v2/full_acc_results.csv)恰有 414 行，SHA-256 与发布元数据一致。没有取得完整 Zenodo 包，不能确认两个文件逐字节相同。GitHub 的 v2 与论文的 v2 各自编号。

本次从原图深蓝菱形和叉号的平移量读出中心，通过网格线校准对数刻度。将[首次发布的计数](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip)换算回原图，28 个标记两轴最大偏移仅 0.001923 PDF 点。该步在仿真后用于核对图与计数的对应关系。仿真沿用事先固定的 14 个噪声点和逐点标准，详见[协议](results/graphqec-color-20261216/protocol.md)。

## 为什么旧基线与仿真有差距

对固定 Z 检查有 12 个检测位和一个逻辑位。[逐项传播](scripts/graphqec_color_exact.py)每个错误机制的概率，把出现该错误的概率质量移到按位异或后的状态，最后累加 4,096 个综合征下与 BP-OSD 预测相反的逻辑位概率。14 个噪声点的查表预测和原采样逐位一致。首发和后来代码对重复错误合并的公式不同，但这批 Z 模型每点的 59 个掩码互不相同，该分支没有触发。

以 0.005 为例，给定模型的每轮错误率为 **0.03648584**，本地抽样为 0.03663541，GitHub v2 计数换成相同口径为 0.03655994，首发为 0.03844728。按各组自身标准误的三倍比较[穷举结果](results/graphqec-color-20261216/exact.json)，本地 14/14 点在范围内，GitHub v2 为 12/12（缺 0.0015、0.003），首发为 4/14。这个比较只含一边的抽样误差，因此与两次采样直接比较的 7/14 不同。首发偏差最大达 9.46 倍标准误，仅用抽样波动难以解释。

[初版类定义](https://github.com/Fadelis98/graphqec-paper/blob/93466f4a79ae7596a570ddb54bd7947a0ed9f09b/graphqec/qecc/color_code/sydney_color_code.py)默认 ZX，未附该码的 BP 配置。表 1 处另用同点 Concat-Matching 的 8 万个 ZX 输入检验，BP 得到 [0.03278621](results/graphqec-color-20261216/basis.json)，与首发相差 −0.00566106。改用默认检查基使差距扩大。作者首发时的具体版本和运行设置仍待确认。

## 模型与复跑

[采样脚本](scripts/sample_graphqec_color.py)调用[作者工程](https://github.com/Fadelis98/graphqec-paper/tree/51c40743d9cb83a468c4512e34752ea807f1ce21)的电路、探测器模型与三种解码器。按 TCd3_acc_release 配置严格载入 3,820,069 个参数，复用[CPU 递推](scripts/graphqec_cpu.py)。BP 直接调用原工作进程的解码器构造和逻辑奇偶读出。按首发总量采样 516 万次，其中神经网络 292 万，两基线各 112 万。各个噪声点复用起始种子，不能当作相互独立的曲线试验。没有还原作者进程间同步停止时刻。

神经网络的输入只有综合征，固定权重后跨噪声点共解码 41,903 种输入。基线依赖噪声率，每点单独建表。逐次保留逻辑真值，按原顺序计错，每组前 1,000 次也直接解码核对。另做的 8 万次 [ZX 比较](scripts/graphqec_color_basis.py)只改 BP 的输入，未加入主样本。

在 qec 目录用 Python 3.11 标准库即可从归档[重算](scripts/graphqec_color.py)。图使用 Matplotlib 3.11.2。[测试](tests/test_graphqec_color.py)中异或卷积一项还需要仿真依赖。[指标](results/graphqec-color-20261216/metrics.json) · [运行版本](results/graphqec-color-20261216/run.json)

```sh
python3 -B scripts/graphqec_color.py --output replay/color/metrics.json
python3 -B scripts/graphqec_color_plot.py replay/color
python3 -B -m unittest discover -s tests -p test_graphqec_color.py
```

重新采样时取[模型](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/Colorcode.zip)、首发布包和 GitHub v2 CSV，解压到不同目录。以下从 qec 目录运行，src 指向干净的作者仓库，data 指向放置解压内容和 PDF 的目录。脚本检查输入摘要，Stim 的固定种子仍可能随平台指令集产生不同的样本。

```sh
src=./graphqec-paper
data=./inputs
out=./replay/independent
git clone https://github.com/Fadelis98/graphqec-paper.git "$src"
git -C "$src" checkout 51c40743d9cb83a468c4512e34752ea807f1ce21
python3 -m pip install torch==2.5.1 numpy==1.26.4 stim==1.15.0 ldpc==2.3.6 pymatching==2.2.2 scipy==1.12.0 einops==0.8.1 safetensors==0.8.0 matplotlib==3.11.2
python3 -B scripts/sample_graphqec_color.py --upstream "$src" --checkpoint "$data/TCd3/pretrain_latest/model.safetensors" --initial "$data/initial/full_acc_results.csv" --updated "$data/v2/full_acc_results.csv" --output "$out/counts.json"
python3 -B scripts/graphqec_color_exact.py --upstream "$src" --counts "$out/counts.json" --output "$out/exact.json"
python3 -B scripts/graphqec_color_basis.py --upstream "$src" --counts "$out/counts.json" --output "$out/basis.json"
pdftocairo -svg -f 32 -l 32 "$data/2502.19971v2.pdf" "$out/s1.svg"
python3 -B scripts/graphqec_color_s1.py "$out/s1.svg" "$out/s1.csv"
python3 -B scripts/graphqec_color.py --data "$out" --output "$out/metrics.json"
```

[图 S1 读图程序](scripts/graphqec_color_s1.py)对应 Poppler 26.06.0 和 PDF SHA-256 `e14d4f86d218d0c0047071be88591b00381c945cd0f8fe97e91aea6cd96af0ad`。不同 SVG 导出器可能改变颜色表达和变换矩阵。仅重算时可直接复用归档的 s1.csv。
