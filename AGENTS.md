整篇仿真按核心结论判定。先从原文摘要、研究问题和结论明确要检验的主张，再按原条件实算。核心结论一致即可计为完整复现。保留数值偏差、漏项和失败，不影响核心判断的差异不阻止达标。核心主张未验证或与结果矛盾时说明具体分歧。

所有模型逐篇执行[论文完成判定规范](research/quantum-paper-lab/docs/AGENT_GUIDE.md#每篇论文怎样判定完成)。先列原文主目标，实算与引用分开，保留所有超差和未算项。单测、脚本退出或局部公式通过不能代替整篇。批量交付也要逐篇核对判定代码、归档和报告。经验须附能暴露原错误的例子和适用条件。

每次汇报论文仿真进度，先给[全项目累计进度](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md)，写明截至时间、登记总数、已有成果的去重篇数及完整与部分复现的累计数。再按[完整复现、部分复现、正在运行、缺少条件](research/quantum-paper-lab/docs/AGENT_GUIDE.md#论文复现进度分类)四类列当前篇数和逐篇进展，最后单列本次变化。续跑论文保留既有成果，同一篇在当前四类中只计一次。即使本次没有新增达标论文，也要报累计数。

先读[研究指南](research/quantum-paper-lab/docs/AGENT_GUIDE.md)，按[知识索引](research/quantum-paper-lab/catalog/knowledge.json)的主题、别名与稳定 ID 查找论文、源码和结果。仿真复现范围见[研究协作约定](research/quantum-paper-lab/AGENTS.md)。

论文用约数且未说明取点或舍入方式时，按[近似数和推断设置](research/quantum-paper-lab/docs/AGENT_GUIDE.md#近似数和推断设置)核对整组。满足条件可计入完整复现，须标明推断内容、作者未确认及原判据结果。
