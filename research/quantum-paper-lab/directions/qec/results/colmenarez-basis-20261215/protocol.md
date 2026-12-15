# 逻辑基成对比较约定

先冻结口径，再作离线汇总。主指标为纠错后逻辑错误概率 pL；有向差一律 X−Z，逐态残差为重算−本态原图。固定 layout、scheme、d、index，并核对 p 相同，禁止以行号配对。全部450条件保留，图值缺失留空；旋转UEA另关联全部75个桥接诊断条件。

原文：[正式版](https://doi.org/10.1038/s41534-026-01362-4)图5（Z）及补图S4（X）；读数来自[源包](https://arxiv.org/src/2601.05113)的 fig-5-zero-new.pdf 和 fig5-plus-new.pdf。后者历史报告称“加态图5”，本报告标明为补图S4对应源图，不将文件名当正式版图号。Z保留journal读数，X没有独立期刊读数，不作跨版本一致性推断。作者程序与电路为[Zenodo v1](https://doi.org/10.5281/zenodo.18014961)，来源检索沿用 COLMENAREZ_COMPARISON.md、THIRD_PARTY.md，不重新下载。

物理模型沿用原式(1)–(3)：CX后双比特退极化p，R/RX分别有X/Z复位错误，末端理想读出、症状重建；Stim原电路采样、未分解检测器错误模型交给PyMatching。ME为原文基线，UE/UEA为原方法。额外桥接X仅为本地Z侧诊断，不是作者结果，也不等于X基补噪。

Z采用colmenarez-fig5-20261213/comparison.csv；X采用colmenarez-slice-20261215/full/comparison.csv中combined合计；桥接采用colmenarez-bridge-20261215/comparison.csv。Z每点500万或100万，X两批合计1000万或200万；每批总14.1亿，桥接诊断2.35亿。新增采样0，无训练、后选择、最优种子或点筛选。

各列保留各自原容差 T=3sqrt(h²+q(1−q)/N)+0.002q，q/h来自本态原图。绝对残差大于T才超差。X合计N不同，不能复制Z容差。跨基有向差为描述量，不另设达标阈值或显著性判断。排序按同态同条件比较ME−UE和UEA−ME；保留持平、反向、缺图与低计数，不将诊断列替换正式Z列。不得用未经采样的X补噪预测填表。
