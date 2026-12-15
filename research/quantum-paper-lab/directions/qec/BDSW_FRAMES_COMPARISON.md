# BDSW 五对码的坐标与逻辑基

公开稳定子与图18在固定物理位置下精确等价：**C=H⊗5**，无需换位、无需额外 Pauli。四个正稳定子和全部1024个错误的综合征、成功判定及映射逻辑轴均吻合，差异为0。这说明先前固定坐标下的360个成功集合差异来自局域轴不同；原坐标比较仍成立，不覆盖旧记录。原论文矩阵及码字列序的差异也仍存在。

原文为 [quant-ph/9604024v2 图18、表3](https://arxiv.org/pdf/quant-ph/9604024v2#page=58)及[式(91)/(92)](https://arxiv.org/pdf/quant-ph/9604024v2#page=67)。按知识索引 arxiv:quant-ph/9604024 回查已有[原文与作者代码检索](BDSW_HASHING_COMPARISON.md)、[逐门转录](BDSW_FIVE_COMPARISON.md)和[固定坐标比较](BDSW_RECOVERY_COMPARISON.md)。此前未找到对应作者实现，本次不新增作者源码认定。公开参照是 [scott-kirila/5-Qubit-QEC 固定版本 notebook](https://github.com/scott-kirila/5-Qubit-QEC/blob/5e54a4fe0a48e7c46b443b4ce4b48904a0b5b17d/513qec_code.ipynb)，不是作者代码。使用已回查的 cell4 四个稳定子及 cell8 的 q0左端、首校验低位；文件指纹见[协议](results/bdsw-frames-20261216/protocol.md)。按 arXiv 编号搜索 GitHub README 找到这一实现。下载后只读取单元源码，未运行其中的 Qiskit 电路。

令图18正生成元依次为 t1=XZIZX、t2=IXYYX、t3=ZIZXX、t4=IZXXZ。公开生成元 g1=XZZXI、g2=IXZZX、g3=XIXZZ、g4=ZXIXZ 满足：

|公开生成元|C g C†|图18群中对应|
|---|---|---|
|g1|+ZXXZI|+t2 t3|
|g2|+IZXXZ|+t4|
|g3|+ZIZXX|+t3|
|g4|+XZIZX|+t1|

均是厄米 Pauli 的正号，不能忽略 Y 的相位；程序也检查 H Y H=−Y。先枚举固定位置的局域轴排列，第 1556 个候选首次对应；首个符号修正为恒等。因已找到解，不进入换位搜索。不存在性能选优。

令 s 为公开四校验的翻转位，t 为图18四生成元翻转位，都是依生成元次序书写，则
s=(t2⊕t3,t4,t3,t1)，
t=(s4,s1⊕s3,s3,s2)。
按首位低位打包，S=s1+2s2+4s3+8s4。
图18表3测量位 m=t⊕0001，须保留无错偏移。程序对1024个错误逐项检查这两层关系，不把偏移当稳定子负号。

外部规范选取 +g 的投影 |00000>，归一化后记为 e0，e1=XXXXX e0，逻辑 Z=ZZZZZ；取定规范后，另查第 5、6 号单元。按 Qiskit 的 q0 低位次序换算后，两列的 64 个带符号振幅与第 5 号单元逐个相同。第 6 号单元也采用稳定子投影和全位翻转。令原文式(91)/(92)两列为 p0,p1，完整精确结果为：

C e0=(p0+p1)/√2，C e1=(p0−p1)/√2。

没有额外整体相位。映射后的外部逻辑 X 是 +ZZZZZ，在 p 基中是逻辑 Z；外部逻辑 Z 是 +XXXXX，在 p 基中是逻辑 X，逻辑 Y 因而映为 −Y。这是逻辑 H 的轴变换。图18原编码两列仍严格为 (p1,p0)，相对原文是逻辑 X，不能用外部规范的 H 消除。

|原文目标/比较对象|原文或精确目标|本次|差值|
|---|---:|---:|---:|
|表3全部末态逐行符合|16|16|0|
|坐标对应后综合征/测量逐错误不符|0|0/1024|0|
|坐标对应后成功判定不符|0|0/1024|0|
|对应逻辑轴逐错误不符|0|0/1024|0|
|含符号稳定子不符|0|0|0|
|式(91)/(92)固定列最大振幅差|0|1/4|+1/4|
|图18与原文码空间投影差|0|0|0|
|原矩阵配固定表3的无错及单错恢复|16|14|−2|

坐标等价的零差异是本次代数比较目标，原文没有给出这份外部实现或1024行数据。没有重报旧的重量计数。原式(77)矩阵相对图18仍在第8行第2列、第9行第2列不符，且已有非辛结论仍有效；局域 Clifford 变换不能把非辛矩阵变成物理 Clifford。表中14是固定表3结果，不是冲突综合征不作决定时的12。

[程序](scripts/bdsw_frames.py)复用 bdsw_recovery.py 的整数码字读取和 bdsw_five.py 的门序列、表3、矩阵；只用 Python 3.11 标准库。还需 bdsw_codewords.py 的两个字符串常量（仅 AST 读取，不导入 NumPy）及 results/bdsw-five-20261214/reference.csv。高斯整数计算的幅值均为小整数，归一化单独保存为精确分母平方，无浮点近似容差。CSV 保留全部1024行的输入对应、综合征、测量、成功与逻辑标签。

复跑命令（qec目录）：

```sh
python3 -B scripts/bdsw_frames.py --output results/bdsw-frames-20261216/metrics.json
python3 -B -m unittest discover -s tests -p test_bdsw_frames.py
```

[6项测试](tests/test_bdsw_frames.py)覆盖映射、Y符号、全错误及表3、两列的精确相位与逻辑轴、保留原文差异，以及输出重复运行逐字节一致。运行结果：6项通过。零容差只确认上述代数对应，不代表整篇论文或公开 notebook 的全部编码、恢复电路已复现。

正式结果入口：[metrics.json](results/bdsw-frames-20261216/metrics.json)、[comparison.csv](results/bdsw-frames-20261216/comparison.csv)、[run.json](results/bdsw-frames-20261216/run.json)、[protocol.md](results/bdsw-frames-20261216/protocol.md)。
