# BDSW 去掉 twirl 后的精确可纠错空间

按式(91)、(92)原码字构造同一个32维恢复变换后，全部16×16错误交叉项、四个逻辑矩阵单位共1024项输出都符合 `δ_ab |i><j|`，最大残差 **0**。五个位置的幅度阻尼和相干转动，连同Pauli twirl及Werner参照共90个条件，恢复后的完整逻辑通道与恒等通道最大差 **6.67×10⁻¹⁶**，满足预设10⁻¹²。六项unittest通过。这里只认定有限错误空间的通道结论，不认定整篇论文完成。

## 原文、模型与本次范围

来源：[quant-ph/9604024v2 附录第75–77页图19](https://arxiv.org/pdf/quant-ph/9604024v2#page=75)，以及式(81)、(89)–(92)。附录第 76 页写道 “the purification protocol works on the original non-Werner errors, even if Tom and his twirling is completely removed”。本次沿用[已有检索与原文记录](BDSW_HASHING_COMPARISON.md)、[完整Pauli恢复报告](BDSW_RECOVERY_COMPARISON.md)。本次无训练、优化、随机样本或选优；参数及容差已先写入[协议](results/bdsw-coherent-20261215/protocol.md)。

原文的正确性要求是任意逻辑纯态在可纠正错误集下保持保真度1。式(89)、(90)是等范数与正交条件；本次没有停留在这些内积。设V的两列为原码字，E_s为I及15个厄米单比特Pauli，固定

`R = Σ_(l,s) |l>⊗|s><E_s v_l|`。

32个基向量正交完备，R是整个五比特空间到逻辑比特×16维syndrome的酉等距变换。程序实际编码、作用E_a与E_b、分别经R，再求 `Tr_s[R E_a V |i><j| V† E_b† R†]`。全部交叉项输出为`δ_ab|i><j|`，因此任意该错误空间中的CPTP Kraus组合都恢复原逻辑通道，不需要先消除相干项。该实现是由原码字构造的恢复存在性实例，并非重建图19中所有Alice/Bob操作的门级电路。

式(81)的逐纯态保真度由完整通道恒等保证。Fe另指与参考比特最大纠缠态的纠缠保真度，平均纯态保真度为(2Fe+1)/3；六个Pauli本征态的最小值只是补充，不是全Bloch球最坏值搜索。

|原文目标及出处|原文|本次|差值|
|---|---:|---:|---:|
|式(89)、(90)可纠正条件残差|0|0|0|
|图19去twirl：1024个交叉通道元素比较的最大残差|0（由正确性推得）|0|0|
|式(81)可纠正空间保真度|1|90条件Fe=1，浮点误差≤6.67×10⁻¹⁶|≤6.67×10⁻¹⁶|
|本地恢复酉性残差|无数表|0|不适用|

## 非Pauli噪声与Werner参照

逐位置q=0,…,4施加幅度阻尼γ=0.1、0.5、1；或绕(X+2Y+3Z)/√14转θ=0.2、0.7、1.3。每个条件有无twirl、Pauli twirl、Werner三种模式。幅度阻尼含非幺正和非unital成分；转动含不同Pauli之间相干项。这些都是本地固定测试，不是原文给出的数值参数。

Pauli twirl明确计算四个P下的K→PKP/2，Werner参照则采用单比特Fe相同的概率(F,(1−F)/3,(1−F)/3,(1−F)/3)。这里F_AD=(1+√(1−γ))²/4，F_rotation=cos²(θ/2)。它们不是把五位置都施加独立噪声：单位置参照仍只有该位置含噪，其他位置保持I；双位置参照才在两个位置独立作用。metrics保存每个单位置条件的输入F、Werner概率以及输出四矩阵单位的复数元素。物理Kraus与逻辑输出TP均通过10⁻¹²；这也说明本结论不依赖输入已经是Werner分布。

## 双位置反例与标签问题

同一恢复作用在X0X1上，Fe=0、平均纯态保真度1/3、六态范围0–1。两个位置均施加γ=0.5幅度阻尼时，无twirl Fe=0.9263167382415926，平均纯态保真度0.9508778254943951；Pauli twirl及Werner参照的Fe在浮点精度内相同，但Werner的六态分布均匀，不能据此认定通道相同。这些值没有论文给出的逐项数字，差值不填；它们限定了单错空间的适用范围。

全部16个错误的线性组合允许跨位置的相干叠加，但不包含两个非I位置的Pauli乘积。不能把“任意非Werner错误”推广到任意五位置CPTP通道，更不能把五个位置各自单独正确推广为五个位置同时正确。

原[码字标签问题](BDSW_RECOVERY_COMPARISON.md)仍保留：图18两列与式(91)、(92)互换。本程序严格使用原列，并一致构造恢复；若只换恢复逻辑标签，恒等噪声就留下逻辑X，测试明确抓住此问题。式(77)、(78)的矩阵差异与式(73)的X/Z顺序也没有在这里修正。

## 复跑、运行文件与有效经验

在方向目录执行：

```sh
python3 -B scripts/bdsw_coherent.py --output replay/bdsw-coherent/metrics.json
python3 -B -m unittest discover -s tests -p test_bdsw_coherent.py
```

脚本passed=true，恢复酉性与交叉项最大残差0，6项测试全部通过。CSV为UTF-8、LF，1120行数据（1024项交叉检查、96项噪声条件）。仅用Python标准库，复用既有paper_vectors与AST读取原码字，未重跑旧实验。

[程序](scripts/bdsw_coherent.py)、[测试](tests/test_bdsw_coherent.py)、[协议](results/bdsw-coherent-20261215/protocol.md)。详见[metrics.json](results/bdsw-coherent-20261215/metrics.json)、[comparison.csv](results/bdsw-coherent-20261215/comparison.csv)、[run.json](results/bdsw-coherent-20261215/run.json)。

有效经验：用可纠错错误态组成完整恢复基，固定一次恢复后逐矩阵单位传播，能把KL必要结构落实为实际输出通道，并覆盖任意相干交叉项；适用于错误像构成完备正交基的非简并完美码。失误防范：整体相位可在单个Pauli概率中消失，却不能随意在交叉项中省略；这里使用厄米Y的±i。只比较Fe会漏掉双位置噪声输出各向异性，因此保留完整通道及六态范围。已确认的原标签不一致没有通过自动拟合列置换掩盖。
