# 表面码制备逻辑零态，去掉辅助位能降低错误率吗？

Luis Colmenarez、Remmy Zen、Jan Olle、Florian Marquardt、Markus Müller，[Unitary fault-tolerant encoding of Pauli states in surface codes](https://doi.org/10.1038/s41534-026-01362-4)，npj Quantum Information 12, 159 (2026)。本次选读[正式版](https://www.nature.com/articles/s41534-026-01362-4.pdf)第 4–7 页，复现表 1 和图 5a–d。另查补充材料的仿真条件，未跑补图 S4 的逻辑加态。

**原文的主要排序得到支持，图 5a 的数值仍有系统偏差。** 在图 5c、d 能成对读数的 111 组里，无辅助位幺正编码（UE）的逻辑错误率全部低于测量编码（ME）。图 5a、b 中，原图 126 组都是 ME 优于带桥接辅助位的幺正编码（UEA），本次 125 组同向、1 组持平。450 组输入里能直接读图比较的有 370 组，306 组落在[事前约定](results/colmenarez-fig5-20261213/protocol.md)的容限内。64 个超差点有 63 个集中在旋转布局的 UEA。

![图 5 对照。上下两行分别为旋转和非旋转布局，各列依次是 UE、ME、UEA。曲线是论文读图值，空心圆为作者原电路重新采样的结果。右上格的圆点系统性偏低。](results/colmenarez-fig5-20261213/fig5.png)

[逐点对照和容限](results/colmenarez-fig5-20261213/comparison.csv) · [原始错误次数和种子](results/colmenarez-fig5-20261213/metrics.json) · [分图统计](results/colmenarez-fig5-20261213/panels.json) · [表 1 逐项对照](results/colmenarez-fig5-20261213/table1.csv)

## 按论文指标比较

主指标是纠错后的逻辑错误概率 pL，越低越好。下面取码距 d = 5、物理错误率 p = 1% 的完整切片。数值是概率，论文一列为图 5 的近似读数，差值按本次减论文计算。

| 布局 | 方案 | 图 5 约值 | 本次 | 差值 | 落在容限内 |
|---|---|---:|---:|---:|---|
| 旋转 | ME 基线 | 0.00237258 | 0.0023282 | −0.00004438 | 是 |
| 旋转 | UE | 0.00039871 | 0.0003952 | −0.00000351 | 是 |
| 旋转 | UEA | 0.00563656 | 0.0033096 | −0.00232696 | 否 |
| 非旋转 | ME 基线 | 0.00196690 | 0.0019458 | −0.00002110 | 是 |
| 非旋转 | UE | 0.00028212 | 0.0002848 | +0.00000268 | 是 |
| 非旋转 | UEA | 0.00756510 | 0.0075934 | +0.00002830 | 是 |

| 图 5 | 比较 | 可读点数（含 ME） | 超差 | 原图成对可读 | 本次同向 / 平 / 反向 |
|---|---|---:|---:|---:|---:|
| a | 旋转 ME < UEA | 131 | 63 | 64 | 63 / 1 / 0 |
| b | 非旋转 ME < UEA | 128 | 1 | 62 | 62 / 0 / 0 |
| c | 旋转 UE < ME | 122 | 0 | 58 | 58 / 0 / 0 |
| d | 非旋转 UE < ME | 115 | 0 | 53 | 53 / 0 / 0 |

- 两对分图共用 126 个 ME 点，去重后 ME 126/126、UE 111/111、旋转 UEA 4/67、非旋转 UEA 65/66 在容限内。另有 80 组无法从图中读取，只列本次结果。唯一成对持平的点为旋转 d = 7、索引 2，ME 和 UEA 均错 12 次。
- 在预选的 p = 1% 和 10%，两种布局各五码距的本地结果均为 UE < ME < UEA。其中非旋转 d = 11、p = 1% 的 UE 缺图值，不能说该点也与论文数值一致。
- **补充看改善倍数。** 只在两条曲线都可读且本次两边各至少错 100 次时计算 ME / UE，降低小分母的影响。旋转 46 对的中位数从图上约 5.025 到本次 4.997（−0.028），非旋转 43 对从约 4.496 到 4.502（+0.006）。d = 11 时，旋转 p = 0.019307 为 28.88 对 30.90，非旋转 p = 0.026827 为 33.22 对 34.47。低计数组曾出现 61 倍，分母只有 1 次错误，不能据此宣称稳定改善 61 倍。

## 表 1 的层数怎么算

[计数脚本](scripts/colmenarez_fig5.py)按 `TICK` 分段，段内只要有 CX 就算一层，检查同层不复用量子位。每对 CX 算一个双比特门，编码期间的 MX 决定有无测量。初始化和最后用于评估的理想读出不计入表中深度。450 个文件、30 种设计的双比特门数、层数和测量有无都符合表 1。以 d = 5 为例，下表各组依次为 ME / UE / UEA。

| 项目 | 论文表 1 | 电路实数 | 差值 |
|---|---|---|---|
| 旋转 CX 数 | 40 / 28 / 52 | 40 / 28 / 52 | 0 / 0 / 0 |
| 非旋转 CX 数 | 72 / 52 / 92 | 72 / 52 / 92 | 0 / 0 / 0 |
| 两种布局的 CX 层数 | 4 / 12 / 20 | 4 / 12 / 20 | 0 / 0 / 0 |
| 编码测量 | 有 / 无 / 无 | 有 / 无 / 无 | 全相同 |

第 6 页正文举例把非旋转 d = 5 的 UE 写成 **44** 个门。表 1 的 (3d−2)(d−1) 和原电路都是 **52**，与正文相差 +8。图 3、4 把初始化也作为第一步，故旋转 UEA / UE 分别是 21 / 13 步。[按 Lahiri 与 Marquardt 的门集重算 ME](LAHIRI_SURFACE_COMPARISON.md)时，四层 CX 前后各有一层 H，最后一层测 Z。若用软件跟踪纠正，合计 7 层，若显式执行条件 Z，合计 8 层。

## 原电路如何运行

本次沿用此前对照 Lahiri 基线时取得的[作者 Zenodo v1](https://doi.org/10.5281/zenodo.18014961)，从其中的 `noisy_circuits` 读取全部 Z 态电路。之前使用的七条无噪声电路不提供图 5 的逻辑错误率。作者 `plot_main.py` 第 69–96 行给出采样和解码方法，第 100–104 行默认选 X、示例次数为 10 万。按图 5 图注选 Z。这里不训练模型，不做前置搜索、后选择或最优种子筛选，没有加入本地替代基线。

- 物理模型见第 4–5 页式 (1)–(3)。CX 后以概率 p 施加双比特退极化，零态和加态复位分别引入概率 p 的 X 和 Z 错误。ME 测一轮 X 稳定子。末端无噪声读出并重建症状。原运行保留文件内的实际操作顺序和重复次数。
- 用 Stim 采样检测事件和逻辑翻转，以未分解的检测器错误模型构造 PyMatching 匹配器，批量解码。沿用项目的 [decoder_metrics.py](scripts/decoder_metrics.py) 统计预测与实际逻辑翻转不符的次数，除以全部试次，保留 Wilson 95% 区间。56 组零计数保留在表中，对数图不画零。
- 旋转和非旋转两种布局，三种方案，d = 3、5、7、9、11，按 `np.logspace(-3, -1, 15)` 的索引读电路内的 p。p ≤ 0.01 每点 500 万次，其余每点 100 万次。种子为 20261213000 加输入键的排序索引，每批 10 万次。共 **14.1 亿次**，7 个进程用时 144.1 秒。试跑各 1 万次，旋转 ME d = 3 索引 7 错 50 次，非旋转 UE d = 11 索引 14 错 2207 次，均未并入。
- 令 q 为读图中心，h 为原图误差棒在线性概率上的半长，N 为本次试次。事先约定允许绝对差 `3√(h² + q(1−q)/N) + 0.002q`。该尺度用于发现偏差。论文没有明确说明误差棒含义，不能把它解释为显著性检验。

## 为什么旋转 UEA 偏低

主运行的 67 个可读旋转 UEA 点全部低于原图。以下为发现偏差后另定的[诊断约定](results/colmenarez-fig5-20261213/diagnosis.md)，共另采 2.85 亿次，使用独立种子，未替换主运行。

1. **排除电路错配和噪声顺序。** 忽略绘图坐标后，450 条电路去噪均与对应的无噪声原件相同。R、RX、CX 与相应噪声的目标和出现次数一一对应。75 条旋转 UEA 把复位噪声放在首层 CX 之后，但 Z 只作用于控制位或空闲位，X 只作用于目标位或空闲位，均可与该层交换。前移后 75 个检测器错误模型都在绝对容差 10⁻¹² 内相同。
2. **比较桥接位出现次数。** 在非旋转 UEA 中，参与 CX 的非数据位在 R 和 X_ERROR 目标列表各出现两次，旋转布局只出现一次。相同位置的两次独立 X 错误等效概率为 2p(1−p)。只给旋转 UEA 的桥接位再施加一次同概率 X_ERROR，重采全部 75 点。**可读的 67 点全部进入原容限**。这说明该差异足以解释偏差。缺少作图时的实际电路或原始计数，无法断定作者采用了这种改动。
3. **单独复查低计数。** 非旋转 UEA 唯一超差点为 d = 9、p = 0.0026827。图上约 1.50×10⁻⁶，主运行错 20/500 万，得 4.00×10⁻⁶，差 +2.50×10⁻⁶。保持原电路，另取十个种子合计错 93/5000 万，得 1.86×10⁻⁶，差 +0.36×10⁻⁶，落在新样本量对应的容限内。2026-12-16 又用[独立种子正式追加 5,000 万次](results/colmenarez-highcount-20261216/metrics.json)（错 99 次），与主运行合并为 119/5,500 万 = 2.164×10⁻⁶，差 +6.637×10⁻⁷，小于容限 1.266×10⁻⁶。该点符合低计数波动的解释。

| 旋转 UEA，p = 1% | 论文图 5a 约值 | 原电路 | 原差值 | 另加一次桥接位噪声 | 诊断差值 |
|---|---:|---:|---:|---:|---:|
| d = 3 | 0.01074130 | 0.0072824 | −0.00345890 | 0.0107494 | +0.00000810 |
| d = 5 | 0.00563656 | 0.0033096 | −0.00232696 | 0.0056256 | −0.00001096 |

[诊断脚本](scripts/colmenarez_diagnose.py) · [各次计数](results/colmenarez-fig5-20261213/diagnostic.json) · [独立对照表](results/colmenarez-fig5-20261213/diagnostic.csv)

## 怎样找到原值和运行条件

- 从正式版第 7 页数据声明定位 v1，[来源、存档和哈希](THIRD_PARTY.md#表面码编码电路)可核对文件。[DataCite 总 DOI](https://api.datacite.org/dois/10.5281/zenodo.18014960) 还列出 [2026-01-12 的另一版本](https://doi.org/10.5281/zenodo.18219737)。此前访问第二版返回 403，12 月 19 日从 Zenodo 的文件接口取得两版原包，比较见下节。GitHub 按题名和 `"2601.05113" in:readme` 找到的 [fast-surface-code](https://github.com/lsschmid/fast-surface-code) 研究存储，不用于编码对照。
- 正式版将笔画转为轮廓。[OpenAlex](https://api.openalex.org/works/https://doi.org/10.1038/s41534-026-01362-4) 关联到 [arXiv:2601.05113](https://arxiv.org/abs/2601.05113)，从[源码包](https://arxiv.org/src/2601.05113)的 `main.tex` 定位 `fig-5-zero-new.pdf`。按双对数坐标恢复曲线顶点和误差棒，先转回线性概率再配对同色曲线。按分图、标记、码距和横坐标逐点核对期刊图的 496 个标记，最大相对差 0.0282%，低于预留的 0.2%。相同 ME 的中心和误差棒完全一致才合并。CSV 中 `figure` 来自源图，`journal` 来自正式版，均为读图约值。
- **作者示例不能确定作图次数。** 原文未给逐点预算。对 q < 10⁻⁵ 的 36 个可读点，按二项标准误反推 `q(1−q)/h²` 得 999.33 万至 1000.79 万次，且 q × 10⁷ 距整数最多 0.00371。按示例脚本第 139、142 行的 `h = q(1−q)/√N` 反推只有 11–97 次，无法解释这些低概率点。每点约 1000 万次是与低错误率数据相容的推测，未用它重定主运行预算或容限。[误差棒计算](results/colmenarez-fig5-20261213/bar_check.json)
- 正式版 PDF 的 SHA-256 为 `ec39199d784f56c8abb2fd7908bd3f943097e815aca257e2cabc583caed286d7`，源图为 `d55e06e788191793ee97d11ebdb72f118fb2859dc3c1e71cc495c692e193454f`。图表读取使用 Poppler 26.06.0。原始图点计数、作图程序的确切版本和运行参数仍待核实。

## 两版电路是否相同

2026-12-19 从作者 [Zenodo 版本清单](https://zenodo.org/api/records/18014961/versions)取得[第一版](https://zenodo.org/api/records/18014961/files/surface_code_encodings.zip/content)和[第二版](https://zenodo.org/api/records/18219737/files/surface_code_encodings.zip/content)。作者为 Luis Andrés Colmenárez Gómez，两版均为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。第二版的 MD5 为 `7a2e4629c08834143a55ada996ac0d85`，与 Zenodo 一致。

两版各有 60 条无噪声和 900 条含噪声电路。470 个文件的内容有变动，去掉量子位绘图坐标后，960 对指令逐行相同。再保留全部坐标，用 Stim 1.16.0 比较 900 对未分解的检测器错误模型，差异为 0。两版 `plot_main.py` 默认态由 X 改成 Z，解码和计数函数相同。本项目一直按目标图显式选态。

第二版没有给旋转布局的桥接位加第二次 X 错误。原条件下图 5a 旋转 UEA 的 4/67 和[补图 S4 的逐点比较](COLMENAREZ_S4_REPEAT_COMPARISON.md)保持原结果。这个对照复用了已有仿真，不增加采样次数，未把额外噪声改作作者方案。

将上面两份压缩包依次存为 `encodings1.zip` 和 `encodings2.zip`，在同一目录使用 Python 3.11 运行以下代码。期望输出为 `1.16.0 960 470 900`。

```python
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import stim

def circuits(path, sha):
    assert sha256(Path(path).read_bytes()).hexdigest() == sha
    with ZipFile(path) as z:
        data = {k: z.read(k) for k in z.namelist()
                if k.startswith("surface_code_encodings/") and k.endswith(".stim")}
    assert len(data) == 960
    return data

v1 = circuits("encodings1.zip", "c9f3d465ee495d51e403725b28a0dcfb68d2a085a57734a0dfd2b657c5a7bd25")
v2 = circuits("encodings2.zip", "bd656740b1f7464cdbfee7e3a8bbc5e275a7a282e07275511c5bfeab224ac920")
assert v1.keys() == v2.keys()
changed = noisy = 0
for name, old in v1.items():
    new = v2[name]
    changed += old != new
    x, y = [[s for s in b.splitlines() if not s.startswith(b"QUBIT_COORDS(")] for b in (old, new)]
    assert x == y, name
    if "/noisy_circuits/" in name:
        a, b = (stim.Circuit(raw.decode()).detector_error_model() for raw in (old, new))
        assert a == b, name
        noisy += 1
assert (changed, noisy) == (470, 900)
print(stim.__version__, len(v1), changed, noisy)
```

## 重算和重跑

从本目录执行，使用 [requirements.lock](requirements.lock) 中的 Python 3.11 环境。本次为 macOS arm64、Python 3.11.15、NumPy 1.26.4、Stim 1.16.0、PyMatching 2.4.0、Matplotlib 3.9.4。跨 Stim 版本、处理器或分批方式随机序列可能变化。

本机原有的 `.venv/bin/python` 链接失效，已安装的依赖仍可用。本次直接用 `python3.11` 加载这些依赖。已有正常环境可跳过以下设置。

```sh
export PYTHONPATH="$PWD/.venv/lib/python3.11/site-packages:$PWD/scripts"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
```

只用已保存的计数和读数[重算图表](scripts/colmenarez_compare.py)，无需下载或仿真。

```sh
out=$(mktemp -d)
cp results/colmenarez-fig5-20261213/{metrics,diagnostic}.json "$out/"
python3.11 scripts/colmenarez_compare.py "$out"
```

如需从两份原图重读，在同一终端用下载的源包和正式版替换下面的文件路径。

```sh
tar -xOf arxiv.tar fig-5-zero-new.pdf > "$out/zero.pdf"
pdftocairo -svg "$out/zero.pdf" "$out/zero.svg"
pdftocairo -f 7 -l 7 -svg paper.pdf "$out/p7.svg"
python3.11 scripts/colmenarez_compare.py "$out" --svg "$out/zero.svg" "$out/p7.svg"
```

独立重跑需要把 v1 原包放到 `.upstream/zenodo-18014961/surface_code_encodings.zip`，或给前两个脚本各传 `--archive`。第二步仅做诊断，可省略。

```sh
out=$(mktemp -d)
python3.11 scripts/colmenarez_fig5.py --output "$out/metrics.json"
python3.11 scripts/colmenarez_diagnose.py --output "$out/diagnostic.json"
python3.11 scripts/colmenarez_compare.py "$out"
```
