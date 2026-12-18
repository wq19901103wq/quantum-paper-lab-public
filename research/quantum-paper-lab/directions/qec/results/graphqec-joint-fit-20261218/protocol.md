# GraphQEC 图 S1 四十点共同阈值波动诊断

## 目标与范围

比较胡等 GraphQEC 补充图 S1 的 Concat-Matching 40 点阈值：原始首发计数与本地计数的差异，在“相同真实逐点错误率、各格首发与本地结果是独立二项抽样、不同格之间也独立”的诊断假设下有多常见。计数和分母沿用 `scripts/graphqec_pooled_fit.py` 的 `grids`；阈值拟合沿用 `scripts/graphqec_d5.py` 的 `fit`。另外复算 d=7、p=0.0045 的追加批与合并批阈值作为单格追加样本的对照，不把它们算作新的 40 点数据。

## 来源与方法

- 原文：Hu et al., *GraphQEC*, arXiv:2502.19971v2（2025-03-04），[正文第 7 页](https://arxiv.org/pdf/2502.19971v2#page=7)报告颜色码 Concat-Matching 阈值 0.005299；补充材料 [S11](https://arxiv.org/pdf/2502.19971v2#page=27)将总逻辑错误转换为每轮错误率，[S15](https://arxiv.org/pdf/2502.19971v2#page=28)给出阈值的有限尺寸拟合形式。网格为 d=5,7,9,11、p=0.001 至 0.0075，拟合 40 点采用 p≤0.0055，每格等权；阈值是固定指数网格搜索后连续一维最小化所得交点。
- 作者实现：`GRAPHQEC_POOLED_FIT_COMPARISON.md` 固定的 `graphqec-paper` 提交 `121405599013db25a669f3c9b7f48da10484ddff` 的 `legacy_fit` 结果已在归档中；本任务复用该拟合范围和函数验证，不重新训练或运行作者软件。
- 本地计数：首发、本地 80,000 shots 计数及 d=7、p=0.0045 新增 320,000 shots 见 `scripts/graphqec_pooled_fit.py` 所读归档；后者按 S11 聚合为追加批与 400,000 shots 合并批。旧的 pooled-fit 报告记录了来源及具体计数。
- 物理模型：沿用 GraphQEC 原有 Concat-Matching 每格逻辑错误计数及码距；统计诊断将每格错误视为二项计数。对两侧实际 shots 数条件化后，给定每格首发与本地错误总数，首发计数服从超几何分布。逐格相互独立是额外诊断假设，非原文给出的联合随机流模型。
- 基线：原文公布阈值 0.005299 是比较锚点；“首发计数阈值”是离线重算参照，“本地首发阈值”是本地仿真计数，二者不互相替代。追加批单列敏感性。另把该格合并至 400000 次，保留首发 80000 次，按两侧不同分母做同样 2000 次条件抽样，用相同种子便于比较，不把两组诊断当作独立实验。

## 预算、抽样和判定

- 使用 Python 3.11 标准库，不重跑 BB144，不生成新物理 shots、不重训、不调用网络。固定随机种子，默认 2,000 次全局条件重分配（可用命令行增加）；每次在 40 格独立抽样，保留每格合并错误总数及两侧各自实际分母，随后分别用 S11 和原 S15 拟合首发、本地两条曲线。
- 报告观测阈值差、双侧经验尾数及比例、差值分布分位数、Monte Carlo 标准误；尾数以 `|模拟差| >= |观测差|` 计，使用加一修正，误差为该比例的二项标准误。无效拟合单独计数，不截断、不重抽；其比例和原因一并报告，有效样本仍用已完成的固定次数抽样。
- 容差：此为统计相容性诊断，不设“复现达标”阈值。原文显示精度为 0.000001，±0.0000005 仅用于描述点估计是否落入印数舍入范围；不得把蒙特卡洛相容性解释成达到原文精度或重训结果。

## 复跑与依赖

在 `research/quantum-paper-lab/directions/qec/` 下运行：

```sh
python3 -B scripts/graphqec_joint_fit.py --output "replay/graphqec-joint-fit/metrics.json"
python3 -B -m unittest discover -s tests -p test_graphqec_joint_fit.py
```

脚本在 JSON 同目录自动写 LF 格式的 `comparison.csv`。运行依赖 Python 3.11 标准库及仓库既有计数归档、`scripts/graphqec_pooled_fit.py`、`scripts/graphqec_d5.py`；没有第三方运行依赖。
