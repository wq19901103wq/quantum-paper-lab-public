# Peters 修订图 4d 单次控制更新运算成本对照协议

按[作者仓库固定提交](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/ad938ca8c7643891f7e21e0e93caba17471b89c9)的控制器结构与算术规则，独立计算微分、仿射、Kalman、两层 MLP（16×16、64×64）和粒子滤波每次控制更新的标量运算数，再与作者 `data/source_data_fig4/operations.json`（`scripts/reproduce_fig4.py` 第 91 行读取，已核 SHA-256 `4cf2053b682bdae27aa92971a8903e58168a0bb7f4e45d5ca2dc5969348882c1`）逐项比较。此前 `CAVITY_COMPARISON.md` 只读出过图值；本次不从这些图值或作者最终数字倒推任何常数。

## 计数口径

- 按作者计数规则：每个标量加、减、乘、除和每个初等函数（exp、sqrt、tanh、sin、cos、min/max）各算一次。每个乘累加（MAC）按一次乘加一次加=2 次；偏置各加一次；`tanh` 一次；每个 LeakyReLU 元按一项分段线性激活计一次（作者 basis 的“32/128 LeakyReLU”口径）。
- `depth_action(x)=2*sqrt(clip(x,0.001,1))-1` 按显式初等运算计 `max`、`min`、乘 2、开方、减 1 共 **5** 次。微分项相差 2 次，作者没有逐步给出截断计数。
- 学习策略共享前处理：归一化计数（减偏置、乘逆尺度，2 次）、两个滑动平均（各“减旧值、乘系数、加旧值”3 次，共 6 次）、两均值之差（1 次），合计 **9** 次。作者只写“约 10”，差额单列，不添加未说明的常数运算。非学习控制器直接读取同一计数。
- 微分控制器按给定 steady update 逐步计数：`filtered=previous+beta*(count-previous)`（3）、`change=filtered-previous`（1）、`depth-gain*change`（2）和深度映射（5）。
- 仿射策略：28 维输入到 1 维输出，28 个 MAC+bias（57）、tanh（1）、共享前处理（9）、深度映射（5）。
- MLP：输入 28，隐层各 16 或各 64，输出 1；逐层统计 MAC、bias、LeakyReLU，输出加 tanh、共享前处理、深度映射。
- Kalman：按给定的 3 状态稠密 Joseph 公式逐项统计矩阵乘、矩阵向量乘、标量内积、逐元素加减、`outer`、标量乘与除；控制读出按 3 项点积、两路幅值 `sqrt(q1²+q2²)`、幅值下限 `max`、归一化除、增益乘加偏移和深度映射。`F`、`Q`、`H`、`R` 为已给常数，不重复构造。作者只给出“约 200 次乘法”，控制归一化及求和是否含零项计数无法从所给材料完全确定；差额如实报告。
- 粒子滤波：使用作者 `operations.json` 的 `particle_basis` 作为结构输入（512 粒子、预测 64 子步/328 次率评估、预报 50 子步/208 次率评估、164,352 个高斯变量、每粒子似然 12 次）。按预测率评估含 drift 107+diffusion 21、预报率评估只含 drift 107 计，子步开销与高斯变量（作者按每个变量 1 次计）分别列出；另加统一输出端深度映射 5 次。107、21、146、80 等内部逐率/子步数来自作者材料，无法从本地公式独立重建，单列限制，不调它们去配总数。

## 比较与本地诊断

- 主对照：六个控制器的运算数与本程序计算值并列，给 `computed-author` 差值、比值和分项构成；不设要求必须相等的验收线，逐项解释失配。
- 图 4a-b 数据沿用 `results/cavity-full-20261102/AuthorFig4.json`，并核对同目录 `Fig4.json` 数值一致；判据沿用 `results/peters-sac-20261212/protocol.json` 的指标定义（546 μs 最终幸存轨迹轴向能量、全部回合存活率），不重新仿真或重抽。帕累托关系只在六种有反馈控制器上作本地诊断：最小化运算数与能量、最大化存活率，报告三目标非支配集以及“运算-能量”“运算-存活”两目标前沿，不作为论文新主指标、因果结论或时延结论。
- 保留已有高温仿射曲线 0、0.0273、1.2285 ms 三个时点超出原同时容限（97/100）的结论，不改写为论文复现成功。`status_scope=execution`，`paper_reproduced=false`。

## 运行与输出

在 `directions/control` 下使用 Python 3 标准库：

```sh
python3 -B scripts/peters_operations.py --output replay/peters-operations/metrics.json
python3 -B -m unittest discover -s tests -p 'test_peters_operations.py' -v
```

输入默认由脚本相对 `directions/control` 定位。`--output` 指定的 `metrics.json` 与同目录 `comparison.csv` 是唯一计算结果输出；另在独立临时目录复跑核对两者逐字节相同。运算数是算法算术工作量估计，不是实测时延、并行后耗时或 FPGA 资源。

## 事后复核

读同版 benchmark_controllers.py 后发现第一版估算里的 Q、R 每步更新。另列 source_update，在稠密矩阵约定下补入噪声更新，并展开稳态观测前处理和粒子积分段数。保留初始估算和原始差值，不按相近程度选择口径。
