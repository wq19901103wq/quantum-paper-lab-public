所有模型按[论文仿真复现标准](research/quantum-paper-lab/docs/REPRODUCTION_STANDARD.md)逐篇执行。开工前列出核心主张和判据，交接时按[逐篇模板](research/quantum-paper-lab/docs/REPRODUCTION_STANDARD.md#每篇交付模板)逐条写明支持、矛盾或未决。整篇只看核心仿真结论是否全部得到实算支持，保留次要偏差、失败和未算项。批量处理和接手旧结果时，按[登记与复核要求](research/quantum-paper-lab/docs/AGENT_GUIDE.md#每篇论文怎样判定完成)逐篇核对代码、结果和报告。经验须附能暴露原错误的例子和适用条件。

每次汇报论文仿真进度，先给[全项目累计进度](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md)，写明截至时间、登记总数、已有成果的去重篇数及完整与部分复现的累计数。再按[完整复现、部分复现、正在运行、缺少条件](research/quantum-paper-lab/docs/AGENT_GUIDE.md#论文复现进度分类)四类列当前篇数和逐篇进展，最后单列本次变化。续跑论文保留既有成果，同一篇在当前四类中只计一次。即使本次没有新增达标论文，也要报累计数。

先读[研究指南](research/quantum-paper-lab/docs/AGENT_GUIDE.md)，按[知识索引](research/quantum-paper-lab/catalog/knowledge.json)的主题、别名与稳定 ID 查找论文、源码和结果。仿真复现范围见[研究协作约定](research/quantum-paper-lab/AGENTS.md)。

论文用约数且未说明取点或舍入方式时，按[近似数和推断设置](research/quantum-paper-lab/docs/AGENT_GUIDE.md#近似数和推断设置)核对整组。满足条件可计入完整复现，须标明推断内容、作者未确认及原判据结果。
