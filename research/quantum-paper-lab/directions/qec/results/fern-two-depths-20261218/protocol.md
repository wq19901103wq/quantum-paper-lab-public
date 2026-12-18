# Jesse Fern 第 IX 节五位码双 Pauli 高层阈值协议

## 固定目标与来源

原文为 Jesse Fern, “Correctable noise of quantum error correcting codes under adaptive concatenation,” arXiv:quant-ph/0703258v3（2008-02-27），第 5 页第 IX 节；知识索引稳定 ID 为 `arxiv:quant-ph/0703258`，本地阅读记录为该版本 PDF 五页，SHA-256 `130d10b0f7868fdf5469e84bccae78abd52acf45024139aab4b2da0d8baddda0`。原文报告五位码在双 Pauli 物理熵约 0.993 bit 处逻辑条件熵可达到 1 bit。该数值只精确到 0.001 bit。

作者代码检索沿用该稳定 ID 下已有记录：未确认同版作者计算程序。复用 `scripts/fern_five_mc.cpp` 的五位稳定子 `combine` 和 `first` 逻辑四元分布构造；适配后的本次 C++17 代码单独保存在 `scripts/fern_two_depths.cpp`。低层精确参考沿用 `scripts/fern_five_two.py`，它调用 `scripts/fern_adaptive.py`。既有 `fern-five-two-20261217` 没有 `batches.json`，因此没有旧抽样组可重放；其 0–2 级精确结果保留并直接回归。

## 模型、基线、指标与门槛

- 物理模型：iid Pauli 通道 `(I,X,Y,Z)=(1−2p,p,0,p)`，五位 `[[5,1,3]]` 完美码按 Fern 自适应综合征保留规则逐级合成；目标为第 3–7 级。每棵树有 `5^L` 个物理位。
- 主指标：`H(logical | syndrome)=1 bit` 的低噪声根 `p`；在根处计算物理四元 Shannon 熵 `H(1−2p,p,0,p)`，与原文 0.993 bit 比较。
- 论文基线：第 IX 节 0.993 bit；无该噪声下逐层阈值表。不得把本地精确 0–2 级参照说成原文基线。
- 预算及选择：固定 `p0=0.11230`。每组独立抽取完整物理树；所有 p 都对同一组树重加权，权重为 `(p/p0)^m ((1−2p)/(1−2p0))^(5^L−m)`，`m` 是 X/Z 的非 I 总位数。每个 p 都重新构造第一层后验并递归，根在固定的 21 点 `p0 + k·1e−5` 网格（`k=−10…10`）上作相邻夹根线性插值。无动态改判、拟合阶数选择或挑种子。整组删除后分别重求根，使用 delete-one jackknife SE。
- 比较门槛：绝对熵差 `|Hphysical−0.993|≤0.0005 bit` 且 `3×SE(Hphysical)≤0.0005 bit`，两项同时满足才达标。SE 由根 jackknife SE 乘物理熵导数绝对值计算。级别只作有限深度结论，不外推无穷级。
- 默认开发预算：16 组×每组 256 棵树/层。此预算是固定运行配置，不保证达到门槛；失败或误差过大照实报告。命令行可指定 `--groups --per-group --level`，随机种子按 `seed+level` 固定。

## 运行、依赖与限制

从 `research/quantum-paper-lab/directions/qec/` 运行：

```sh
python3 -B scripts/fern_two_depths.py --output results/fern-two-depths-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_two_depths.py
python3 -B scripts/fern_two_depths.py --groups 64 --per-group 4096 --level 7 --output /tmp/fern-l7.json
```

执行脚本依赖仅为 Python 标准库、C++17 编译器及 `scripts/fern_two_depths.cpp`。汇总输出另导入 `scripts/fern_five_two.py`，它依赖 `scripts/fern_adaptive.py` 完成 0–2 级精确回归。测试编译同一 C++ 源并调用 Python 汇总函数。结果只写 JSON 和同目录 LF 换行 `comparison.csv`。低层不需要额外输入文件；高层随机树由固定 seed 即时生成。C++ 内核复用了旧版 `combine`/`first` 的稳定子陪集公式，但修改了抽样类别和似然比。

有限预算下可能发生高层权重退化；ESS、组删除波动及门槛均需逐级查看。固定网格夹根失败时脚本会报错，不自动扩网格或更换 `p0`。线性插值和有限组 jackknife 都是统计估计，不等同确定性精确根。

## 正式抽样预算

开发环境未能编译，在主工作区首次运行前固定正式预算。第 3 至 7 级各 32 组，每组依次为 65,536、32,768、16,384、8,192、4,096 棵。独立种子取 20261218 加级数，全部纳入。用全部组的加权均值求点估计，用删组根求标准误。保留分组统计，默认从该文件复算，直接生成方式见报告。
