# Yan 神经解码 d5/10万 MLP 三种子协议

- 原文网格：ICML 2026 出版版（arXiv:2605.12046）图 3a，rotated surface-code Z memory，r=d=5，p=0.005（Clifford 后、reset 后、每轮数据前、测量前四处噪声），训练样本 100,000，MLP ratio=.5（3,227,649 参数）。
- 作者源码：`tmp/research-all/neural-benchmark`，commit `aeca633b4c30022193dfe1b18a41e860d3496b87`，未修改。
- 重复与测试：seeds 17/29/43，各 100 轮（batch 16384，累积 2 批，CPU microbatch 512），selection 与独立 final 各 50,000 条（data-seed 20261102），同电路 PyMatching MWPM 对照。
- 运行环境：`directions/qec/.venv`（Python 3.11.15、Torch 2.5.1、Stim 1.16.0、Brevitas 0.12.1），2 线程；2026-12-16 完成，`run.json` status=passed。
