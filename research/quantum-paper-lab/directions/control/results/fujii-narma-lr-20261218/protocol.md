# Fujii 与 Nakajima 表 I：LR 起点与时间戳诊断

## 目标、原值和来源

范围是表 I 的五个 LR 项，不重新运行六自旋量子储备池。论文为 Fujii 与 Nakajima, *Harnessing Disordered-Ensemble Quantum Dynamics for Machine Learning*, arXiv:1602.08159v2，附录 A2 表 I（[PDF 第 14 页](https://arxiv.org/pdf/1602.08159v2#page=14)）。论文原值 N2、N5、N10、N15、N20 依次为 1.7e-5、3e-3、2.6e-3、2.7e-3、2.3e-3；同一来源在既有报告的 `PAPER_TABLE` 中录入，正文式 (17)、(18) 位于[PDF 第 7 页](https://arxiv.org/pdf/1602.08159v2#page=7)。

知识索引稳定 ID `fujii-narma-comparison` 指向本地原报告。报告记载已检索论文完整题名与 NARMA，发现 QDaria/tqrc，但其 NARMA10 定义及 NRMSE 口径不同，故不适合作为这五项表 I 基线实现；未找到作者生成表 I 的程序。沿用原报告已核对的信号、递推目标、LR 任务和评分框架，仅将信号起点及目标数组时间对齐作为诊断变量。

## 模型、基线、预算与评分

- 信号为附录 A2：`s_k=0.1*(1+sin(2π*2.11*k/100)*sin(2π*3.73*k/100)*sin(2π*4.11*k/100))`。N2 使用式 (17)，其余任务使用式 (18)，负时间输入与缺失目标历史均取零。
- 起点为 o 时，信号数组 samples[i] 对应物理输入 s(o+i)，目标数组 yy[i+1] 对应 y(o+i)。用全零历史预热一次，yy[0] 为 0，yy[1] 为 0.1。输入 samples[0] 后得到 yy[2]。在 o=0 和 1 两种情形下都保持相对时间不变。
- 同步读出用 `yy[1:5001]`，一步预测用 `yy[2:5002]`。这两种时间对齐分别与两个起点组合。独立测试检查首步及旧序列。
- 基线是当前单一输入数值到标量目标的闭式最小二乘线性回归，含截距，不含未来特征、量子态或虚拟节点。
- 每个起点使用 5000 个连续样本；按数组位置洗出/训练/测试为 1000/3000/1000，训练位置 [1000:4000)，测试位置 [4000:5000)。主指标为测试目标上的残差平方和除以目标平方和。
- 逐格容差沿用本地原报告约定：按论文两位有效数字末位的一半判定，N2 为 5e-7，其余四项为 5e-5；使用未舍入差值 `本次 NMSE − 论文 NMSE`。半末位容差是沿用本地约定，并非论文报告的统计置信区间或作者明确给出的误差范围。
- 四种起点/对齐组合全都报告五格及共同通过数，不从不同组合逐项挑选最佳值。k=1、预测 `y_(k+1)` 的五个原本地 LR 值和通过项从 `results/fujii-narma-20261215/comparison.csv` 读取并作回归比较。

## 复跑

工作目录：`research/quantum-paper-lab/directions/control/`。只用 Python 3 标准库：

```sh
python3 -B scripts/fujii_narma_lr.py --output "$TMPDIR/fujii-narma-lr/metrics.json"
python3 -B -m unittest discover -s tests -p test_fujii_narma_lr.py
```

脚本写出指定 JSON 及旁边的 UTF-8、LF `comparison.csv`。单测直接读取既有 CSV 的五个 LR 行，核对逐项差值、容差结果及共同通过数；另测 k=0 的物理时间映射和零历史首步。
