# Zen 通道归属扫描协议（运行前）

目标是正式版图8e/9a的图9b噪声性能，不是重新训练。来源：[arXiv:2402.17761](https://arxiv.org/abs/2402.17761)、[正式版图9](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=14)、references/zen-fig9.json 与 zen-table1.json。知识索引稳定ID arxiv:2402.17761、zen-surface17-comparison、zen-fault-orders-comparison。沿用已有作者代码检索：remmyzen/rlftqc 固定提交849341f5d7cf9051a721f5beb3bb4a6618e43e2a，公开Surface-17候选为全连接，不能替代图示二维线路。现有材料未提供图9逐项解码表。

主指标Q为接受且经固定最低重量X恢复后逻辑翻转的条件概率，A为接受率；flag四辅助位全零才接受，msmt全部接受。门序、四个Z检查及全数据逻辑Z沿用zen_fault_orders和zen_surface17。原规则为每个H后3种、CX后15种非平凡Pauli等权，故障总概率p（式1），独立传播，不改p。基线原图两组各20点及保存的精确解。原图拟合系数2.98、15.1；低噪声倍率约5。

容差不变：paper位于[q/10^0.06−4σ,q*10^0.06+4σ]，σ=sqrt(q(1−q)/(10^7*A))。每条20点全部通过，p=1e−6、1e−5之间的幂指数均在2±0.05，p=1e−6的msmt/flag倍率在[4.5,5.5]才同时通过。保留未通过项，不逐点选模型。

预先固定32组全局规则：起始H取after、before、ideal、prep（H前以p施加X，等价H后Z）；末端辅助H取after、before、ideal、readout（H后以p翻转测量位）；CX取joint（15种等权，式1）或legs（每条腿独立3种等权、各概率p）。每种规则同时用于两电路、全部20点和两个低噪声探针。before/after对各向同性H通道物理等价，保留作实现检查。ideal意味着将相应H视作理想准备/测量的一部分；prep/readout是准备或读出翻转的替代约定。legs改变双比特通道且门故障概率变为2p−p²，不能称为式1原模型。除全after/joint外，其余是归属或模型敏感性诊断，过关也不能直接认定原方法复现。

预算：32×2×22次确定性精确签名分布传播；零训练、零抽样、无拟合或缩放。输出全部结果及通过布尔值，不按分数择优。代码仅使用 Python 3 标准库。本轮未重新取得原文在线全文，原文模型和图示采用已保存转录及既有阅读记录；该限制在报告保留。
