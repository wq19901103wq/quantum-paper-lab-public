# Yan 等表 18 的两种经典解码基线

**两个码距共 30 万次测试，四项逻辑错误率均低于论文值，超出描述性范围。BP+OSD 的剩余综合征全部为零。**

[计算约定](results/yan-bp-20261215/protocol.md) · [逐项对照](results/yan-bp-20261215/comparison.csv) · [完整指标](results/yan-bp-20261215/metrics.json) · [运行记录](results/yan-bp-20261215/run.json) · [程序](scripts/yan_bp.py) · [测试](tests/test_yan_bp.py)

## 对照条件

[Yan 等出版版表 18](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=32)给出 d=3、5 时置信传播 BP 的逻辑错误率 9.96%、23.64%，增加有序统计解码后 BP+OSD 为 2.05%、1.59%。按[附录 D.1](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=24)和[作者电路](https://github.com/GrahamYan/QEC-neural-decoder-benchmark/blob/aeca633b4c30022193dfe1b18a41e860d3496b87/qec_decoder/data.py#L36-L49)使用旋转表面码 Z 存储，轮数等于码距，Clifford 门后、复位后、每轮数据空闲和测量前四处概率均为 0.005。沿用[作者程序检索](NEURAL_DECODERS_COMPARISON.md)，该版本未找到 BP 配置。

每个码距三个种子，各 50,000 次测试。两种基线用同一批观测，逻辑翻转预测与实际不同计错，未收敛样本也计入。主指标为三次逻辑错误率的均值。差值以百分点计，本地减论文。以 0.005+300√[q(1−q)/150000] 个百分点作描述性比较范围，q 为本地错误比例，未估计作者抽样误差。残余综合征和配对差异另列。

本地使用未拆解的探测器错误模型，包括超边。BP 用并行乘积和更新，至多 2d 次，OSD 选组合搜索、阶数 2。作者没有给出这几项经典解码参数，文中的 d 和 2d 是神经网络的轮数。两种经典方法不需要训练，不择优。表 18 的神经网络训练及其 500 万样本预算不在本次比较内。

## 逻辑错误与剩余综合征

| 码距 | 算法 | 论文 | 仿真 | 差值，百分点 | 允许差，百分点 | 剩余综合征非零 |
|---:|---|---:|---:|---:|---:|---:|
| 3 | BP | 9.96% | 2.53600% | -7.42400 | 0.12678 | 6.42667% |
| 3 | BP+OSD | 2.05% | 1.57267% | -0.47733 | 0.10137 | 0.00000% |
| 5 | BP | 23.64% | 7.23600% | -16.40400 | 0.20568 | 33.33533% |
| 5 | BP+OSD | 1.59% | 1.01400% | -0.57600 | 0.08260 | 0.00000% |

码距 3 和 5 的检查矩阵分别有 219 和 1677 列。对未分解的错误模型按检测事件分组，同一组没有发现不同的逻辑翻转标签。BP 有 9640 和 50003 次未收敛，与纠错后仍有非零综合征逐次一致。OSD 使综合征归零，仍可能选错逻辑类。

码距 3 时，仅 BP 错 1931 次，仅 BP+OSD 错 486 次。码距 5 时分别为 10000 和 667 次。不能把表中较低的错误率当作原文基线复现成功，也没有据此比较神经网络优劣。

## 复算

从本方向目录运行，输出到新目录。使用 Python 3.11.15 和 numpy 1.26.4、scipy 1.12.0、ldpc 2.4.1、stim 1.16.0、torch 2.5.1。需按作者仓库说明安装其导入依赖，并保留固定版本。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
git clone https://github.com/GrahamYan/QEC-neural-decoder-benchmark.git yan-source
YAN="$PWD/yan-source"
git -C "$YAN" checkout --detach aeca633b4c30022193dfe1b18a41e860d3496b87
export YAN_BP_DEPENDENCY_TESTS=1
python3 -B scripts/yan_bp.py --source "$YAN" --output results/yan-bp-replay/metrics.json
python3 -B -m unittest discover -s tests -p test_yan_bp.py
```
