# BB72 固定样本比较

沿用[作者代码检索](../../GRAPHQEC_COMPARISON.md)和[九点统计约定](../graphqec-locked-20261215/protocol.md)。ETHBBCode [[72,12,6]]，Z 检查，五轮，BP 最多 3000 次，minimum sum、OSD-CS 10 阶。使用原配置种子 424242 至 424249，逐流只初始化一次 Stim 采样器，每次取 10000 次，连取到各流可用的最大批数。每 25 条调用作者的批处理，同一流顺序处理以免重复建进程池。用 p=0.003 第一流前 250 次和原 BPOSD.decode 的 3000 个预测位逐一核对。固定样本，不因失败数不足或结果偏差丢弃任何点。没有神经网络训练或模型筛选。

记每次出错的位数为 K，q=ΣK/(12N)。按作者实现取 L=[1−(1−2q)^(1/6)]/2。由 K 的样本方差作一阶传播。作者固定总错误块数和位数，错误块内 K 尽量均分或向 1 与 12 聚集，分别给出平方和下界和上界。绝对差小于较窄三倍合并标准误为范围内，大于较宽值为超差，其他未定。这是逐点的近似比较，不保证整条曲线的联合覆盖率。

在 qec 目录使用 Python 3.11 标准库离线复算。

```sh
r=results/graphqec-multichunk-20261215
python3 -B scripts/graphqec_multichunk.py --raw "$r/chunks.json" --locked results/graphqec-locked-20261215/metrics.json --output replay/bb72/metrics.json
python3 -B -m unittest discover -s tests -p 'test_graphqec*.py'
```

如需重新解码，准备[作者项目](https://github.com/Fadelis98/graphqec-paper/tree/51c40743d9cb83a468c4512e34752ea807f1ce21)及其依赖，固定 Stim 1.15.0、ldpc 2.3.6、NumPy 1.26.4。将 G 和 CSV 分别指向该版本干净工作树和[发布包](https://github.com/Fadelis98/graphqec-paper/releases/download/initial_submission/benchmark_result_data.zip)中的 full_acc_results.csv。沿用同一输入与环境才可复用缓存。CPU 指令集与库版本可能影响样本。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/sample_graphqec_multichunk.py --upstream "$G" --author-csv "$CSV" --workers 8 --cache replay/bb72/cache --output replay/bb72/chunks.json
python3 -B scripts/graphqec_multichunk.py --raw replay/bb72/chunks.json --locked results/graphqec-locked-20261215/metrics.json --output replay/bb72/fresh/metrics.json
```
