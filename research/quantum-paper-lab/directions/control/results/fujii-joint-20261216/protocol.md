# 图14 ESN 联合假设诊断协议

固定 [1602.08159v2 IV A与附录4、图14](https://arxiv.org/pdf/1602.08159v2#page=17)，回查[已有原文、作者及公开实现检索](../../FUJII_ESN_COMPARISON.md)：tqrc任务不同，ReservoirPy不能提供本文完整配置。复用 fujii_background.py 的逐样本容量分解及区间求解、fujii_order.py 的最大匹配，不新增训练或网络。

模型沿用 tanh ESN，权重均匀[-1,1]并缩放谱半径；I为±1、II为0/1；读出含偏置、SVD截断10^-15。洗出/训练/测试1000/3000/1000；800网络，每点100样本，16系列各40点，全数纳入。论文精确权重、输入及谱半径点序未知。主指标STM与PC容量，原图均值和标准差来自已有comparison.csv。

A两轴求和0…500，原背景次数501；B仅PC改1…500，原次数500，是本地诊断。对每个样本用X+(n-c)b，所有系列和两轴共用c∈[0,501]。各系列允许独立一对一重排，不跨系列。两轴各要求 |模拟均值−原图均值|≤0.3 hypot(模拟样本标准差,原图标准差)+余量，STM余量0.02、PC余量0.005。两轴同时通过才计一点，标准差本身仍需另行解释。

先对每条候选边求两轴闭区间交集，再忽略共同c求最大匹配，作为宽松上限。全域初分32个闭区间，每区间连所有可能边求上界，端点及中点固定c求可达下界。按最高未解决上界优先二分，最多128次；平局按左端点选取。端点重叠不相加，只取区间上界最大值。上下界相等即可停止，否则报告剩余差距及区间。系数候选和预算固定，不择种子，不将上界视作实得。

输出确定性metrics.json及comparison.csv，保留最佳固定c的匹配、逐边原文/本次/差值和容差、各区间及各系列的上界。若640全部匹配，给出完整可重放置换和c；仍仅是离线假设诊断，不认定论文复现。正式运行目录还应保存run.json。

在control目录运行 `python3 -B scripts/fujii_joint.py --output results/fujii-joint-20261216/metrics.json` 与 `python3 -B -m unittest discover -s tests -p test_fujii_joint.py`。仅Python3.11兼容标准库，依赖既有results/fujii-esn-20261215/{trials.npz,comparison.csv}及两个复用脚本。
