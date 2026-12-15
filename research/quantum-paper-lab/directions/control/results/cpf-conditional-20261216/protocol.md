# 图2b逐输入条件平均：固定协议

目标为 quant-ph/0309187v1 第3–4页图2b，T=100、120、150、180、240。原图读数及原容差沿用 ../kimble-crosscheck-20261214/original.csv：F容差±0.0006，不调整。

先读研究AGENT_GUIDE，回查CPF_ENSEMBLE、CPF_SURVIVAL及其原文、作者实现和公开项目检索记录：既有题名、DOI、编号与GitHub关键词检索未找到专用作者数值实现；本轮沿用该结果，未新增联网检索。复用cpf_survival.solve及cpf_modes、cpf_inputs，不另造物理模型。

κ=1，Δ=0，g=3，γ=1；输入Gaussian宽度T/5，截于[0,T]归一，尾部80。ċ=−c/2−gB−f，Ḃ=gc−aγB，r=f+c。三种衰减a=1（主）、.5/.25（诊断）分别分析。光子等权，原子p∈[0,1]。模式不逐支归一，各输入按物理存活D(p)归一后取E[N(p)/D(p)]；投影与时间偏迹分开。同一分布必须用于五个T，不采用E[N]/E[D]。

原图为目标；固定p=.5与Haar原子纯态（p均匀）单列为本地参照。任意共同分布为本地扩展，不声称作者使用。无训练、随机搜索、拟合或按T换分布。细/粗步长.0125/.025，各15物理条件；固定256段弦线，均匀积分用梯形值及二阶导数积分误差界。

设N=A+Bp+Cp²，D=d+ep>0。F″=2(Cd²−Bed+Ae²)/(d+ep)³，区间绝对上界取分母最小端点。每段弦线误差≤MΔp²/8。对单T用cpf_survival.value_range排除；否则枚举两T采样曲线凸包边的法向，以全网格支持值加上述误差覆盖连续曲线及所有概率分布。若矩形最小支持值严格大于曲线支持上界（另加1e−12浮点余量），记录不可行。未找到分离只记未决，不能宣称可行。若有共同离散分布须直接回放五点才认定可行。

先完成波形计算，再读取原图。粗细网格逐输入F最大差须≤1e−7，能量残差≤1e−7、末端能量≤1e−8；记录分离裕量，数值ODE非区间算术，结论限于收敛后的本地模型。Haar界不作为任意分布排除依据。图2c与正文Pe不扩展本轮目标。

运行：python3 -B scripts/cpf_conditional.py --output <输出目录>/metrics.json；python3 -B -m unittest discover -s tests -p test_cpf_conditional.py。Python3.11兼容标准库；UTF8 LF，输出metrics.json及comparison.csv。
