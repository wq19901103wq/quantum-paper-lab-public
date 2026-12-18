# Smith–Smolin CatCodeProbs 联合分布协议

## 原文、模型与比较目标

Smith 与 Smolin, “Degenerate quantum codes for Pauli channels,” arXiv:quant-ph/0604107v2，第 2 页 `CatCodeProbs` 式：[原文 PDF 第 2 页](https://arxiv.org/pdf/quant-ph/0604107v2#page=2)，稳定来源 ID `arxiv:quant-ph/0604107`。物理模型是任意单比特 Pauli 分布 `(pI,pX,pY,pZ)` 的逐位独立同分布扩展；不要求 X、Z 分量独立。长度 m 的串用 `r_i=x_1 xor x_(i+1)`、`u=x_1`、`v=⊕_i z_i` 标记，保持原定义，不按最小重量重标。

逐个枚举 `4^m` 个物理 Pauli 字符串，按 `I/X/Y/Z` 次数形成多项式概率，汇总到每个具体 `(r,u,v)`。与原式逐项比较：

`P(r,u,v)=1/2[(pX+pY)^k(pI+pZ)^(m-k)+(-1)^v(pX-pY)^k(pI-pZ)^(m-k)]`, `k=u(m−2|r|)+|r|`。

长度 `m=1..7` 全部测试，含偶数。原文未报告逐分支误差、比较数、熵或零概率分支；这些都是本地诊断。精确判据为按定义生成相同键集合，且逐项绝对差不超过 `2e-15`（浮点累加容差）；汇总最大差和 L1 差逐长列出。每长比较数为 `2^(m+1)`。

## 噪声样例、指标与基线

固定三个归一化通道：非对称相关 `(0.43,0.11,0.19,0.27)`、退极化 `(0.55,0.15,0.15,0.15)`、独立 X/Z `(0.72,0.18,0.02,0.08)`，顺序均为 `(I,X,Y,Z)`。第一组显式有 `pI*pY != pX*pZ`，用于检查相关分布；后两组分别检查对称退极化与乘积分解通道。基线是原文 `CatCodeProbs` 闭式联合分布，不是 `SMITH_DUAL_AXES` 的独立轴速率，也不是 `SMITH_RATES` 的阈值曲线。图 2 的原始基线判定不在本任务范围内且保持原样。

主指标是每个 `(r,u,v)` 联合概率的逐项差。逐项核对二项展开的整数系数，要求完全一致。另算 (1−H(U,V|R))/m，逐串与按重量汇总差须不超过 2e−15。独立样例须通过 pI·pY=pX·pZ。首稿独立分布和未编码速率的修正见报告。

## 搜索、复用、预算及选取规则

先读 `docs/AGENT_GUIDE.md` 和 `catalog/knowledge.json`；按稳定 ID 回到本地 `SMITH_DUAL_AXES_COMPARISON.md`、`SMITH_RATES_COMPARISON.md`、图 2 前作与原文入口。既有记录未确认同版作者程序；已核对源包中 RevisedSP4.tex 的 CatCodeRate 和 CatCodeProbs。可复用前作的来源定位和 Python 标准库结果写法；前作独立轴解析式及图 2 权重合并核都不适用于这里要求的逐串全 Pauli 联合检验，故另写短枚举程序。确定性穷举，无抽样、训练或搜索预算；固定上述三个通道及 m=1..7，不按结果择优。

## 复跑

在 `research/quantum-paper-lab/directions/qec/` 执行；仅用 Python 标准库。JSON 和 LF `comparison.csv` 写在同一临时输出目录：

```sh
outdir="$(mktemp -d)"
python3 -B scripts/smith_joint_law.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_smith_joint_law.py
```
