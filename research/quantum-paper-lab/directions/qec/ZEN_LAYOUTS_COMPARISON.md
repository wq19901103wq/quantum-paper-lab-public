# Zen 等图 10 的 Steane 逻辑零态

**五种网格、三种重六边形布局都找到了与原图一致的电路。** 其中六种来自作者公开程序，另两种来自期刊附录。表中是双比特门数与实际启用的报警辅助位数。原值分别读自[正式版图 10](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=15)的标注和蓝点，按图中从上到下排序，灰色未使用，黑色不可用。

| 布局 | 原图 | 复算 | 差值 | 采用的电路 |
| --- | --- | --- | --- | --- |
| a1 中央报警，右下灰 | 11，1 | 11，1 | 0，0 | 8-14/7_3 |
| a2 中左报警，右下灰 | 12，1 | 12，1 | 0，0 | 9-14/7_5 |
| a3 下中报警，左下灰 | 13，1 | 13，1 | 0，0 | 15-16/7_3 |
| a4 中左报警，中右灰 | 14，1 | 14，1 | 0，0 | 附录 P 第四种 |
| a5 右下报警，上中灰 | 14，1 | 14，1 | 0，0 | 附录 P 第五种 |
| b1 报警位 1、7 | 22，2 | 22，2 | 0，0 | 目录 2 和 5 的最小值 |
| b2 报警位 8、12 | 27，2 | 27，2 | 0，0 | 3/7_7 |
| b3 报警位 1、7、12 | 28，3 | 28，3 | 0，0 | 4/7_7 |

## 为什么两条 14 门电路要回到附录

[作者仓库](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/circuits/integrated-ft-logical-state-preparation/2d-grid/7-1-3)的目录名表示两个候选辅助位。首次读图把最后一排计为两个报警位。按位置核对失败后放大原图，发现最后两排各一个蓝点、一个灰点。[附录 P 第 32 页](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=32)两张电路的 q7 都空置，只有 q8 被使用。现按附录逐门转录，保持原标号和门序，原先读错的记录留在[计算约定](results/zen-layouts-20261215/protocol.md)中。

依据[作者设备图](https://github.com/remmyzen/rlftqc/blob/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/circuits/integrated-ft-logical-state-preparation/2d-grid/connectivity.png)和附录第二、三种布置，九格按行对应 4、3、2 / 9、8、7 / 16、15、14。仓库的 2-3 目录同时启用两个辅助位，2-9 目录空出右上角，均不能替代附录这两行。附录和作者仓库的电路在[逐项表](results/zen-layouts-20261215/comparison.csv)中分开标记。

IBM 部分按数据与辅助位的物理位置分组，在同一布局内取最少门数。目录 2 和 5 只是数据位排序不同。目录 1 含物理位 16、18，超出 16 位设备范围。按 [FakeGuadalupe 的双向耦合表](https://github.com/Qiskit/qiskit-ibm-runtime/blob/main/qiskit_ibm_runtime/fake_provider/backends/guadalupe/conf_guadalupe.json)核对每道双比特门，目录 1 的两份不能在该图上实现。其余 10 份均通过。读取的配置 SHA-256 为 `b03d0ee9768a9dd2926ce290fa818c75feae5077ab77063e2fd53ca06e3ef886`。

## 逐门仿真

[原始 20 份电路与 10 份位置表](references/zen-layouts.json)和两份附录电路全数纳入。按 Steane 六个生成元和逻辑 Z 检验理想输出。枚举每个单比特门后的三种、双比特门后的十五种非恒等 Pauli 故障，共 6,723 例，其中 3,452 例触发报警。按作者 CSS 投影规则，未报警且超过单错可纠范围的有 0 例。标准库的逐门传播与 Stim 1.16.0 的独立计算一致。是否可映射到指定设备另判，逻辑正确不能保证物理连线合法。

此处复现已找到的电路，未重新训练 36 种布局，也不推断全局最优性。图 13 的遮挡点和 Shor 轴定义等仍待解决。见[完整数值](results/zen-layouts-20261215/metrics.json)。

在 qec 目录运行，安装 Stim 后会额外执行独立测试。

```sh
python3.11 -B scripts/zen_layouts.py --output replay/zen-layouts/metrics.json
python3.11 -B -m unittest discover -s tests -p test_zen_layouts.py
```
