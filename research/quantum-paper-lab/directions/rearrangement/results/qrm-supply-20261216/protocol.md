# 固定协议

- 原文版本：arXiv:2411.12401v1，https://arxiv.org/html/2411.12401v1 ，Fig.1/§V 示例 50×50→30×30、独立50%装载，描述四轮完成；原规划延迟/FPGA资源不在本批测量范围，原无条件填满概率未给出。
- 模型：四象限不互通，反射至右下目标；单象限25×25→15×15；原子到目标仅允许两坐标不减。放宽路径碰撞、前缀动作、同步和四轮预算。因此只算几何最大匹配，不模拟真实调度。
- 方法/基线：新写列计数贪心；独立显式二分图增广路比较最大数；复用既有 qrm_reachable.reachable 的串行可达集合。原文基线与 HLS 未实现；固定使能规则和 QRM_PARALLEL 是本地参照。
- 预算：4×4→2×2 全65536态逐态比较。主例严格10000整板，Python random.Random(20261216)，每板50行、每行50列连续 random()<.5。全部保留，不条件筛选、不重采、不训练、不搜索种子或挑最优。
- 指标：最大填充整数、完整单调匹配率、四象限供给足够率。整板事件分别计算95% Wilson区间，z=1.959963984540054，不用象限率四次方代替。补充各象限率与缺位直方图、初态0/1逐字节SHA256；不保存大数组。
- 容差：贪心与独立最大匹配的整数差为0；串行可达必须单调可满。抽样率仅描述固定新批次，不设置与论文不存在的概率值接近标准；不得认作调度达标。
- 选择：枚举按位掩码递增；若有反例取首个匹配可满但串行不可达态。没有反例时保存null。主批样本顺序固定，无旧档替换。
- 来源沿用 QRM_COMPARISON/QRM_REACHABLE_COMPARISON/QRM_PARALLEL_COMPARISON 所述原文和公开代码检索，本批不重新下载。缺原 HLS/s_en，保持 paper_reproduced=false，无时延外推。

在方向目录，Python3.11标准库离线运行：

```sh
python3 -B -m unittest discover -s tests -p test_qrm_supply.py -v
python3 -B scripts/qrm_supply.py --output replay/qrm-supply/metrics.json
```

后一命令同时生成同目录 comparison.csv。max_fill(rows,target) 可从 scripts/qrm_supply.py 导入；目标为输入单象限右下角，target=0合法。脚本依赖同目录既有 qrm_reachable.py；不依赖 numpy。

### 历史初态的配对

[initial.txt](initial.txt) 依次保存原来 100 次试验的占据，取原记录 initial ≥ 0。
已与 NumPy 1.26.4 的 default_rng([20261102,50,trial]).random((50,50)) < 0.5 逐位比对，trial 为 0 到 99。
每板按行展开，用 np.packbits 的高位在前顺序打包，末尾四位补零，每行 313 字节转十六进制。
脚本检查种子、四个象限的原子数、目标数和末轮填充数，统计同一批初态的配对上界与固定调度差距。
该组与新种子的一万次模拟分列，不合并估计。
