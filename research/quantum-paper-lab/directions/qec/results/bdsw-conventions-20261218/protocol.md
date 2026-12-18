# BDSW 统一逻辑约定对照协议

来源固定为 Bennett、DiVincenzo、Smolin、Wootters，*Mixed State Entanglement and Quantum Error Correction*，arXiv:quant-ph/9604024v2（1996-08-08）。按 catalog 稳定 ID `arxiv:quant-ph/9604024`；沿用本地既有 v2 PDF/TeX 定位、图18与表3转录及作者代码检索记录：此前按论文编号检索未确认作者代码。复用五对门序、精确码字与恢复实现；不联网、不下载、不安装。

模型固定为图18五对理想编码/解码，逻辑位在左，辅助0000，图18转置编码；比较式(91)/(92)两列时只允许共同整体相位，禁止单列相位、交换标签或把算符与态分开变换。逐一枚举24个单比特 Clifford（忽略整体相位的 proper signed permutations），同一个逻辑变换同时作用于两列态、Pauli错误和恢复算符。直接穷举无错及15个单比特 Pauli 错误，按表3测量和恢复、再按表1的00/01/10/11→I/X/Z/Y判成功；平行计算式(73)所列相反X/Z顺序。无训练、抽样或选优。

主指标为固定列振幅差（精确整数振幅分母8）、表3+表1单错恢复数、式73顺序恢复数、以及24种共享约定中同时消除差异者数量。原始基下的前三项目标为 0、16、16。最后检查是否至少有一种变换可以使三项同时成立。相对迹用于共同相位检验，固定相位的最大振幅差只在各基下单列。精确比较容差0。论文明确给出列振幅和恢复标签；统一Clifford枚举是本地诊断，不声称为论文新增性能目标。固定基下差值直接沿用本地原对照，不以新坐标重写论文基线。

选择规则：全部24个群元素及全部16个错误均纳入；不得逐处另选基。作者原方法、表1、表3为唯一原文基线；既有逐门实现为本地固定参照，不引入扩展模型。复跑命令（qec目录）：

```sh
python3 -B scripts/bdsw_conventions.py --output results/bdsw-conventions-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_bdsw_conventions.py
```

程序直接读取路径见 metrics.json 的 `provenance`。comparison.csv 为精简 LF 格式。