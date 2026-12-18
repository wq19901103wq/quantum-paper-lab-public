# Yan 图 3a Large MLP：轮次范围对照协议

## 固定目标、方法与判据

对象为 Yan 等 *Rethink the Role of Neural Decoders in Quantum Error Correction*，arXiv:2605.12046v1，出版版图 3a（PDF 第 7 页）中 d=3、d=5 两个 100k Large MLP 点。模型、Stim memory-Z 旋转表面码、每码距 d 轮、四处 p=0.005 噪声、1024 隐藏宽度、6 残差块及训练配置沿用 `results/yan-mlp-large-d{3,5}-100k-20261217/protocol.md`。作者代码检索与复用版本 `aeca633b4c30022193dfe1b18a41e860d3496b87` 见 `YAN_COVERAGE_COMPARISON.md`。本次仅离线重读归档，不下载或训练。

主指标为每次初始化 50,000 条选模样本的逻辑错误率，错误数按整数读取，率严格为 `errors/50000`。原文规则是验证准确率最优轮选模，至少 100 轮、准确率改善阈值 1e-5、连续 10 轮无改善停止、最多 150 轮。现有三次训练都恰有完整 100 轮，原选中轮须与逐轮最小错数一致（并列取最先轮次）。另枚举每种子任取一轮的全部 1,000,000 个组合，仅作轮次替换诊断，绝不将枚举的事后最佳称作原文结果。

论文均值、两端及 MWPM 读数沿用 d3/d5 原协议中的 PDF 矢量坐标和对数轴换算，不调整允差。均值及 MWPM 容差是半个纵坐标单位读图误差，加 `3√(2q(100−q)/50000)`；三组共用同一分母。min/max 两端各用半个纵坐标单位传播为逐种子范围。MWPM 错数固定为同批实际数 d3=835、d5=679，不随网络轮次变化。报告顺序只置换三项，不会改变均值、极值或可行性。

原文基线为同批 MWPM；本地固定参照是归档选中轮及其 MWPM；任意轮次替换是本地诊断扩展。整数改动下界逐种子取所有历史轮中最靠近原图端点读数带的错数，再夹到该带的最近整数端点并求和。它仅为独立逐种子范围的必要下界，尚未加均值约束。

## 实际读取的输入

脚本实际读取且仅依赖以下六个逐轮文件：

- `results/yan-mlp-large-d3-100k-20261217/mlp-seed17/history.json`
- `results/yan-mlp-large-d3-100k-20261217/mlp-seed29/history.json`
- `results/yan-mlp-large-d3-100k-20261217/mlp-seed43/history.json`
- `results/yan-mlp-large-d5-100k-20261217/mlp-seed17/history.json`
- `results/yan-mlp-large-d5-100k-20261217/mlp-seed29/history.json`
- `results/yan-mlp-large-d5-100k-20261217/mlp-seed43/history.json`

复跑（Python 3 标准库）：

```sh
python3 -B scripts/yan_selection_bound.py --output results/yan-selection-bound-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_yan_selection_bound.py
```

第一条同时写出 UTF-8、LF 的 `comparison.csv`。
