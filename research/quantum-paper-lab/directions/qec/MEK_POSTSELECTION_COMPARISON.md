# MEK 图8b放回图4后，第三块仍不成立

使用[原文v1](https://arxiv.org/pdf/1204.4221v1) §III、图2、图4与末页图8b。两份真实H魔态编码后，前后施加图4的辅助控制H，接受辅助X+且XXXX、ZZZZ均为+1，再解码。本次没有重做全空间矩阵比较。

|两输入模型|图4及b1、b2、b4|印刷b3|b3减图4|
|---|---:|---:|---:|
|理想输入联合接受率|1|1/4|−3/4|
|理想输入条件错误率|0|0|0|
|仅一份输入Y错的联合接受率|0|1/4|+1/4|
|两份都Y错的联合接受率|1|1/4|−3/4|
|独立Y率p的联合接受率|(1−p)²+p²|1/4|1/4−[(1−p)²+p²]|
|每个输出条件错误率|p²/[(1−p)²+p²]|p|p−p²/[(1−p)²+p²]|
|任一输出条件错误率|p²/[(1−p)²+p²]|2p−p²|2p−p²−p²/[(1−p)²+p²]|

这里的图4两输入模型是从论文电路限制到其余八份资源理想的本地推算，论文未单列这些数值，不冒称论文表值。p=0.01时接受率为0.9802与0.25，每输出错误率为0.0001020199959192与0.01。印刷b3的辅助X+概率为1/2，之后码空间检查再拒绝一半，不能把1/2当联合接受率。

理想输入后选择得到的归一输出态确实相同（保真度1），但这不足以恢复原等式。仅一份输入错误时b3接受错误输出，而图4完全拒绝。因此原链不能解释为“只在实际后选择成立”；它在理想态上有条件态巧合，成功概率与噪声检测均不同。b1=b2、b2=b4在本任务范围通过；b2=b3、b3=b4失败。修订b3控制相位端点后恢复结果，修订单列，不替换原图。

对图4、b1、b2、b4及修订版各枚举1024种十资源输入错误。全部模式的未归一接受/错误概率一致到1e-12内。p=0、0.001、0.01、0.05与§III的接受率及条件错误率比较，最大绝对差1.88738e-15（Python 3.11）；逐指标论文值、本次值和差值在[comparison.csv](results/mek-postselection-20261216/comparison.csv)。十输入原b3因两输入已不对应而未扩展。所有两输入模式、按重量聚合的十输入结果见[metrics.json](results/mek-postselection-20261216/metrics.json)。

噪声沿既有图3b/图4注入等效模型：编码前两份Y错；每个外层受控H的两份资源错分别等效为门后的Z辅助×Y目标、Y目标。图8b内部块视为理想门。不能据此推出不同内部物理受控H实现具有相同门噪声，也不覆盖相干、相关、Clifford或测量噪声。四外层受控H与八资源的成本沿图4固定，未以图8b重排新增资源定义。

确切依赖：运行只导入 scripts/mek_identities.py（B、G、R、code_basis）；独立图4门序及错误位置转写自 scripts/bravyi_haah.py::mek_projection，不导入其numpy依赖。§III系数沿 scripts/mek_compare.py::PAPER 和 results/mek-20261214/metrics.json；检索与端点定位沿 MEK_IDENTITIES_COMPARISON.md、results/mek-identities-20261216/protocol.md。catalog稳定ID为 arxiv:1204.4221、mek-comparison、mek-identities-comparison。离线沿用既有公开实现搜索：未确认作者代码。原文源包定位 C4DistillationX.tex 997–1062行由旧记录提供，本次未重新下载或读取源包。

在qec目录使用Python3.11标准库：
```sh
python3 -B scripts/mek_postselection.py --output results/mek-postselection-20261216/metrics.json
python3 -B -m unittest discover -s tests -p test_mek_postselection.py -v
python3 -B -m unittest discover -s tests -p test_mek_identities.py -v
```
Python 3.11 下测试覆盖全部十输入模式及第 III 节的多项式系数。

可迁移经验：依次保留辅助分支概率、码空间保留概率与解码错误分子；只有归一态相同不能说明操作或蒸馏收益相同。实施时曾把旧小端数组的位序误当物理线编号反转，导致单输入错误不拒绝；由§III系数对照发现，已恢复相同物理线名称，全部1024模式及系数通过。图8b原第三块的问题则仍保留为原文差异。

本次达标范围是实际后选择与输入Y模型的仿真诊断及图4/§III对应；原文印刷等式未达标。整篇既有表I/成本选择差异不因此解决。
