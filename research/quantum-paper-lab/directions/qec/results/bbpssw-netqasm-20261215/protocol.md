# BBPSSW 单轮提纯的数据和假设

两对独立同分布的 Werner 输入，原式用理想局部门。固定第三方项目提交，只取两端门保真度均为 1 的六档。每档 100 条全取，成功和失败的输入占比都纳入，成功后保真度只取成功条目。将原始字段逐个乘 10⁷ 取最近整数后求和。每组输入均值以及成功后的均值与原式之差限 0.001。成功率与双侧 95% Wilson 区间另列，按二项独立假设作描述。另列误认链路参数以及第二轮重新随机化的预测。无训练、择优或重新仿真，图 1 原判据保留。

在 qec 方向目录使用 Python 3 标准库。归档使用下列原始文件模式，文件 SHA-256 应为 2c0ed06792b73080cb53a47c3db9da1e315351c8dda039af165822d7942bd871。

```sh
mkdir -p inputs/bbpssw
curl -fLsS https://raw.githubusercontent.com/zizzkata/bbpssw-vs-dejmps/72cab77f372ae628f0554dee33f6fdc7a0fd8747/bbpssw/total_combined.json -o inputs/bbpssw/total_combined.json
shasum -a 256 inputs/bbpssw/total_combined.json
python3 -B scripts/bbpssw_netqasm.py --source inputs/bbpssw/total_combined.json --outdir replay/bbpssw-raw
python3 -B scripts/bbpssw_netqasm.py --outdir replay/bbpssw-summary
cmp replay/bbpssw-raw/comparison.csv replay/bbpssw-summary/comparison.csv
python3 -B -m unittest discover -s tests -p test_bbpssw_netqasm.py
```

默认复算使用六行汇总，生成同一张 CSV。原始文件模式另存文件摘要、配置和各档求和差，供核对。
