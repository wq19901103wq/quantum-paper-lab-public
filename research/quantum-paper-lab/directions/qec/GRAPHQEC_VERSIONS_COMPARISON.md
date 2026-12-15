# GraphQEC 表 1 的码距 3 颜色码三项均通过

[Hu 等表 1](https://arxiv.org/pdf/2502.19971v2#page=15)中 [[7,1,3]] 的三种解码器按论文的均匀噪声模型和首发权重复现，排序一致。新增 112 万次 BP-OSD 采样。神经网络和 Concat-Matching 沿用[前次的同条件结果](GRAPHQEC_COLOR_COMPARISON.md)。这里的结论限于这一行的推理和基线，未复现完整训练、其他码族和速度。

![两条线为两种电路的穷举值，圆圈为两版作者计数换算的每轮错误率。](results/graphqec-versions-20261216/comparison.png)

## 表 1 的逐项对照

物理错误率为 0.005。每组 80,000 次，按[式 S11](https://arxiv.org/pdf/2502.19971v2#page=26)换算为每轮逻辑位错误率。差值为本次减参照。判定按首发未舍入计数，沿用[三倍合并标准误](results/graphqec-versions-20261216/protocol.md)。

| 方法 | 论文印数 | 首发计数换算 | 本次 | 相对印数 | 相对首发 | 允许差值 |
|---|---:|---:|---:|---:|---:|---:|
| GraphQEC | 0.0252 | 0.02515240 | 0.02596688 | +0.00076688 | +0.00081448 | 0.00144304 |
| Concat-Matching | 0.0364 | 0.03638811 | 0.03626699 | −0.00013301 | −0.00012113 | 0.00175396 |
| BP-OSD | 0.0384 | 0.03844728 | 0.03867721 | +0.00027721 | +0.00022993 | 0.00181465 |

BP-OSD 的首发计数是 8,536。按发布代码直接运行曾得到 8,164，偏低 3.042 个合并标准误。仅恢复遗漏的空闲噪声后得到 8,583，偏高 0.380 个合并标准误。14 个噪声点与首发计数的采样比较从 7/14 提升到 **14/14**，最大绝对偏差 2.081 个合并标准误以内。保留原结果，修正是发现超差后的物理模型复查。

## 从哪里找到差异

1. 查[首发代码的依赖表](https://github.com/Fadelis98/graphqec-paper/blob/93466f4a79ae7596a570ddb54bd7947a0ed9f09b/pyproject.toml)时，发现 ldpc 没有指定版本。按 [PyPI 发行时间](https://pypi.org/pypi/ldpc/json)选 2.2.8、2.3.4、2.3.6，分别运行[解码类](https://github.com/Fadelis98/graphqec-paper/blob/51c40743d9cb83a468c4512e34752ea807f1ce21/graphqec/decoder/bposd.py)默认上限 1000 次和发布配置的 3000 次。每种上限下三个版本在 14 × 4096 个综合征上的输出逐位相同。表 1 处改上限只改变 60 个预测，占输入概率 0.04229%，每轮错误率从 0.03648584 变为 0.03650524。两种上限都只能解释首发 4/14 个点。
2. [补充材料 S5](https://arxiv.org/pdf/2502.19971v2#page=26)规定每个空闲量子位受到退极化噪声。沿[电路代码](https://github.com/Fadelis98/graphqec-paper/blob/51c40743d9cb83a468c4512e34752ea807f1ce21/graphqec/qecc/color_code/sydney_color_code.py#L170-L230)往上查，Z 检查的节点数是 7+3，实际门却使用 7+3+3 个物理位。用检查节点数生成的空闲位列表漏掉编号 10、11、12。三个周期分别累计少加 9、9、15 次单比特噪声。
3. 逐个 CNOT 层取实际物理位全集减本层操作位，保持门、复位、读出、概率、解码器不变。另从 ZX 电路只删除 X 探测声明，得到完全相同的电路。解码仍只读 12 个 Z 位。前次直接喂给解码器全部 18 位的尝试也改变了输入信息，不能单独检验噪声。
4. 从[首发表](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip)和[后来公布的表](https://github.com/Fadelis98/graphqec-paper/releases/download/v2/full_acc_results.csv)分别取参考计数。每个噪声点对 59 个错误机制做异或卷积，按 4,096 个综合征逐项求错判概率。穷举结果没有抽样误差，分别用每张表自身的三倍标准误检验。

| 电路 | p=0.005 穷举值 | 首发相容点数 | GitHub v2 相容点数 |
|---|---:|---:|---:|
| 直接按 Z 节点数生成空闲位集合 | 0.03648584 | 4/14 | 12/12 |
| 完整电路只读 Z | 0.03832782 | 14/14 | 0/12 |

这能解释两版数据的系统偏差，无法仅凭相容性确定作者当时运行的代码。GitHub v2 缺两个噪声点。不同噪声点复用了种子，逐点判断不等于联合置信结论。

## 复跑

[全部数值](results/graphqec-versions-20261216/comparison.csv) · [指标](results/graphqec-versions-20261216/metrics.json) · [归档版本与依赖](results/graphqec-versions-20261216/run.json) · [逐层检查与采样](scripts/sample_graphqec_idle.py) · [解码表](scripts/sample_graphqec_versions.py) · [测试](tests/test_graphqec_versions.py)

在 qec 目录用 Python 3.11 标准库重算，绘图另用 Matplotlib 3.11.2。含 Stim 的单元测试需要下方仿真环境。

~~~sh
python3 -B scripts/graphqec_versions.py --output replay/versions/metrics.json
python3 -B -m unittest discover -s tests -p test_graphqec_versions.py
python3 -B scripts/plot_graphqec_versions.py replay/versions
~~~

从头生成时，沿用[原配置](GRAPHQEC_COLOR_COMPARISON.md#模型与复跑)的干净作者仓库与 Python 包。三个 ldpc 版本在独立目录运行。原始输出保留每个机制的掩码、概率和按高位优先打包的预测表。Stim 固定种子仍可能受平台指令集影响。

~~~sh
src=./graphqec-paper
out=./replay/generated
git clone https://github.com/Fadelis98/graphqec-paper.git "$src"
git -C "$src" checkout 51c40743d9cb83a468c4512e34752ea807f1ce21
python3 -m pip install torch==2.5.1 numpy==1.26.4 stim==1.15.0 ldpc==2.3.6 pymatching==2.2.2 scipy==1.12.0 einops==0.8.1 safetensors==0.8.0
for v in 2.2.8 2.3.4 2.3.6; do
  python3 -m pip install --target "$out/pkg-$v" --no-deps "ldpc==$v"
  for k in 1000 3000; do
    PYTHONPATH="$out/pkg-$v" python3 -B scripts/sample_graphqec_versions.py --upstream "$src" --limit "$k" --output "$out/$v-$k.json"
  done
done
python3 -B scripts/sample_graphqec_idle.py --upstream "$src" --output "$out/idle.json"
python3 -B scripts/graphqec_versions.py --data "$out" --output "$out/metrics.json"
~~~
