# Yan 附录 D.4 增量推理协议

先固定目标，再计算。来源：[正式版第27–28页表14–16](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=27)，以及[正文4.3第9页](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=9)。按出版版 PDF 逐项转录原表。

条件：d=9，TCN Large，W4A4 QAT，80%全局非结构化幅度剪枝，Vitis HLS 2025.2，VP1902，350 MHz。只重算表14的八层资源之和、表15利用率、表16固定193/28/46及267周期和印刷时间；正文271周期另列。整数周期、资源计数容差0；0.01 μs末位半单位为0.005 μs，利用率0.1个百分点末位半单位为0.05个百分点。BRAM 1.15 Mb以64个18 Kb块、十进制Kb计算，容差0.005 Mb；该容量解释属于明确假设。<1%直接按不等式比较。

共同频率采用精确有理数：印刷时间t、半单位h对应闭时间区间[t-h,t+h]，N周期对应频率区间[N/(t+h),N/(t-h)] MHz。所有行与正文同时求交；边界按闭区间保守处理，若仍无交集则不依赖舍入端点规则。

本地时间推演逐帧串行，默认8帧，每帧193→28→46周期，共267周期，下一帧待上一帧读出后开始。只演示固定服务延迟；不假定模块间跨帧流水、缓存大小、吞吐间隔或空缓存预热。表14的完整层延迟范围与II保留，不串联为增量总周期，不将II=1解释为整帧吞吐。无随机数、训练或选优，预算为所有固定表行和全部8帧。

复用范围：先读研究指南与知识索引，沿已有Yan资源报告、原协议和神经解码器报告的原文及网上实现检索记录；作者仓库固定aeca633b4c30022193dfe1b18a41e860d3496b87。未取得作者HLS源码、增量调度和缓存配置，因此这是公开数据重算及本地时间推演，不是从源码综合或网络数值推理复现。不重跑表2。原文基线仅为印刷值；无新算法基线或训练比较。沿用末位半单位原则，周期容差为0。

Python 3.11标准库，在qec目录复跑：

```sh
python3 -B scripts/yan_incremental.py --output replay/yan-incremental/metrics.json
python3 -B -m unittest discover -s tests -p test_yan_incremental.py
```

脚本同目录生成LF换行comparison.csv；JSON保留原始层表、全部比较、精确频率区间和逐帧时间。本次实际结果与限制见[对照报告](../../YAN_INCREMENTAL_COMPARISON.md)。
