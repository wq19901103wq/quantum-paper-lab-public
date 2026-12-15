# 表 I 的 Shor 码：作者 18 份归档电路在两条逻辑轴下的重算

作者仓库固定提交 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a` 中全部 18 份 Shor 归档电路已按 `references/zen-table1.json` 的目标与 `scripts/zen_table1.py` 的判分重算。8 份全连接电路的目录名（`plus-logical`/`zero-logical`）**支持第 IV 节的 Shor 例外轴**：逻辑 + 取 Z⊗9、逻辑 0 取 X⊗9；表 III/第 VI.B.1 节通用轴（逻辑 0=Z⊗9、逻辑 +=X⊗9）在每条电路上目标逻辑算符期望为 0。10 份无标签 combined 全部给出 ⟨Z⊗9⟩=+1，资源 (11,1)，按约定不给它们贴状态标签。此结果与 [ZEN_TABLE1_COMPARISON](ZEN_TABLE1_COMPARISON.md) 定位的正文冲突一致，并确认作者文件名沿用了第 IV 节而非表 III。[正式版表 I](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=12) · [逐文件指标](results/zen-shor-20261215/metrics.json) · [对照表](results/zen-shor-20261215/comparison.csv)

## 输入与判分

- 电路：`references/zen-shor.json` 的 18 份 stim 文本（全连接 8 份 + combined 10 份），URL/提交见文件字段。
- 目标：`references/zen-table1.json` 表 III 的 8 个 Shor 生成子 + 带符号逻辑算符，两两对易且对偶翻转只改末位期望（负控制）。
- 判分：沿用 `scripts/zen_table1.py`——每门后枚举全部非平凡 Pauli（单比特 3、双比特 15），沿后缀共轭求末态；CSS 计分只选纯轴生成子（第 [V.A](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=10) 节），flag 按相对固定读数翻转计（第 [II](https://doi.org/10.1103/gqpr-dgz7) 节）。
- 引擎：主计算用 Python 3.11 标准库 Clifford Pauli（`i^ph·X^x·Z^z` 位掩码、GF(2) 消元求期望），每条故障用前缀显式插错复核末态期望与读数。
- 交叉验证：附录 M 电路 9 通用轴静默 42、电路 10/11 各 20/22（与既有对照逐字一致），第 IV 节轴下全部 0。

## 资源与表 I

数对为双比特门数与 flag 辅助位数。只按资源和实际输出分组，门序是否相同另见原表对照。全连接为联合 IFT-LSP 目录，combined 为分步 LSP+VCS 目录。

| 分组 | 文件 | 本次资源 | 表 I 行（原文） | 本次减论文 |
| --- | --- | --- | --- | ---: |
| 全连接 `plus-logical` | 4 份 | (11,1) | Shor + LSP+VCS/IFT-LSP (11,1) | (0,0) |
| 全连接 `zero-logical` | 4 份 | (6,0) | Shor 0 LSP+VCS/IFT-LSP (6,0) | (0,0) |
| combined 无标签 | 10 份 | (11,1) | 两行仅供参照 | 对 0 为 (+5,+1)，对 + 为 (0,0) |

## 逻辑轴与理想态

每条电路理想输出对 Z⊗9、X⊗9 的期望只有一个是 +1，另一个是 0（8 个码稳定子恒为 +1），由此确定电路实际制备的逻辑轴。

| 分组 | ⟨Z⊗9⟩ | ⟨X⊗9⟩ | 通过的目标轴 |
| --- | ---: | ---: | --- |
| `plus-logical` 全部 | +1 | 0 | Z（第 IV 节逻辑 +） |
| `zero-logical` 全部 | 0 | +1 | X（第 IV 节逻辑 0） |
| combined 全部 | +1 | 0 | Z（观测值；不按结果贴标签） |

## 报警与静默超重故障

在同一批 2,790 个「门位 × Pauli」上分别按两轴计（每文件每轴 99 或 171 例）。下表按实际制备轴统计。换到相反轴后静默超重数均为正（`plus` 22 或 26、`zero` 42、combined 14），两种计分针对不同的逻辑目标，不能将其相减当作故障率改善。

| 分组（每文件） | 故障数 | 报警(flag 翻转) | 按论文分量有害 | 静默超重(论文计分) | 完整重量静默 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `plus-logical` | 171 | 72 或 80 | 36 | **0** | 4 |
| `zero-logical` | 99 | 0（无 flag） | 0 | **0** | 0 |
| combined | 171 | 80 或 88 | 44 | **0** | 4 |

全部 18 份在电路实际轴上目标期望全 +1、flag 读数 ±1、按论文计分静默超重为 0。每份 11 个双比特门的电路另有 4 例「完整 Pauli 重量超 1 但 CSS 分量在容忍集内」的静默事件，与第 V.A 节分量计分一致（此前附录 M 的 4,557 例对照为完整重量 438、论文计分 0）。

## 表 I 与原冲突复核

- 正文对 Shor 逻辑轴两处相反：第 [IV](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=7) 节写 Shor 例外（逻辑 +=Z⊗9、逻辑 0=X⊗9），表 [III](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=21) 与第 VI.B.1 节按通用 CSS 约定（逻辑 0=Z⊗9、逻辑 +=X⊗9）。
- 附录 M 和 8 份有标签文件均支持第 IV 节。故表 I 的 Shor 两行应在第 IV 节约定下阅读，通用轴下算出的 84 个静默超重是判分轴错配。
- 作者文件来自固定版本的全连接和分步目录，逐份核对 Git 对象编号，随库保留 MIT 许可。

## 限制

- 只对公开 stim 文本重算，未把综合脚本与历史训练配置对应；gate 顺序可能与训练中的中间态不同。
- 完整 Pauli 重量口径只作补充，验收沿用论文 CSS 分量计分。
- combined 文件名不含状态标签，本对照不据结果给它们命名；也判定不了等价变换意义下的电路同一性。
- 测试另用 Stim 1.16.0 与已有的 zen_table1.py 逐文件核对两轴期望值和故障统计，36 组结果相同。未安装 Stim 时仅跳过这项独立复核。

## 从研究目录复算

```sh
python3 directions/qec/scripts/zen_shor.py \
  --output directions/qec/results/zen-shor-20261215/metrics.json
python3 directions/qec/tests/test_zen_shor.py
```

[作者工程](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a) · [归档清单](references/zen-shor.json) · [目标与表 I](references/zen-table1.json) · [运行约定](results/zen-shor-20261215/protocol.md)
