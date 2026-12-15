# BDSW 坐标对应协议

固定 quant-ph/9604024v2 图18、表3、式(91)/(92)，沿用逐门转录和原文码字；理想五比特 Pauli 模型，无训练和随机采样。公开参照为 scott-kirila/5-Qubit-QEC 提交 5e54a4fe0a48e7c46b443b4ce4b48904a0b5b17d 的 513qec_code.ipynb，SHA256 c1554036e7c1d195998c4d6c28ffe95e14650b544b0b733da94d3353c64f9732；采用已回查 cell4 四个正稳定子与 cell8 的 q0 左端、首校验低位约定。不是作者代码。

先固定物理位置，按 I,H,S,HS,SH,HSH 的确定顺序枚举 6^5 个局域轴排列；找到首个群对应后，按十位 Pauli 整数顺序修正符号。固定位置无解才允许按字典序排列物理位置。搜索预算上限 120×6^5；不以性能或逻辑基吻合选解。保留找到的映射及群生成关系。

主指标：含符号稳定子对应、综合征线性变换、1024 个错误的对应成功集合及逻辑轴逐项差异、表3逐行对应、式(91)/(92)固定相位和逻辑基关系。全部精确整数/有理数，容差0；历史浮点振幅容差1e-12不沿用为本次放宽。外部未给定的逻辑规范采用正 XXXXX、ZZZZZ 和投影 |00000> 的规范，并明确不声称这是 notebook 的编码器。原作者矩阵非辛及图18固定列交换分别保留，不能用坐标重标修复。原文未给高重量逐错误结果，不伪造原文差值。

程序输出确定性 metrics.json 和 comparison.csv，UTF-8 LF。复跑：在 qec 目录运行 python3 -B scripts/bdsw_frames.py --output replay/frames/metrics.json；python3 -B -m unittest discover -s tests -p test_bdsw_frames.py。仅 Python 3.11 标准库。

补充核对采用固定版本第 5 号单元写明的两列振幅，不改变预设的逻辑规范及搜索顺序。
