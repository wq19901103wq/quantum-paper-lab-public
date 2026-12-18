# Yan 图 3 的四个码距与匹配解码基线

图 3a 四条 MWPM 灰虚线均在预定的描述性范围内。码距 7 的差最大，逻辑错误率比图中高 0.1180 个百分点。码距 9 的结果按图中精度同为 0.64%。这两档共新模拟 10 万次，码距 3、5 沿用已存的 10 万次。图 3b 和插图再次画出相同基线。

|码距|图 3a 读数 %|错数 / 50,000|本次 %|本次减图 3a，百分点|允许差，百分点|图 3b 读数 %|本次减图 3b，百分点|
|---|---:|---:|---:|---:|---:|---:|---:|
|3|1.660000|835|1.670|+0.010000|0.245549|1.660000|+0.010000|
|5|1.369998|679|1.358|−0.011998|0.235672|1.370001|−0.012001|
|7|0.930003|524|1.048|+0.117997|0.190056|0.930001|+0.117999|
|9|0.640001|320|0.640|−0.000001|0.164654|0.639999|+0.000001|

[出版版第 7 页](https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=7)的图 3a、3b 主轴均为对数轴。用 Poppler 渲染后核对刻度，并用 pdftocairo 导出本页 SVG，按灰色虚线与刻度线的变换矩阵读取纵坐标。[脚本](scripts/yan_figure3_mwpm.py)列出各面板校准点。码距 9 的主图最低一条标示刻度是 0.5%，下方仍有留白。其插图使用等距线性刻度，读为 0.639999%，差 +0.000001 个百分点。各面板的图值末位变化来自读取，不能区分为不同实验。出版版文件的 SHA256 为 930c8df103c25a4106249a14161a41537187518dbc3483c99b2e5c295c4ec00a。

按[协议](results/yan-figure3-mwpm-20261218/protocol.md)生成的四条 Stim 电路逐一与作者 aeca633 版本的 make_surface_code_circuit(d) 相等，探测器分别为 24、120、336、720 个。码距 3、5 的三次初始化各自共用一个选模集。码距 7、9 在相同噪声与测试规模下分别算一批。没有公布原始随机种子，Stim 的随机序列可能随版本、指令集和分批方式而改变。图 3a 的大网络 MLP 码距 5 仍为 8.928%，比原图高 1.411314 个百分点。[此前的网络对照](NEURAL_DECODERS_COMPARISON.md)保留。神经网络训练和全图结论不在本项范围内。

复跑时在 qec 目录使用 Python 3.11、Stim 1.16.0、PyMatching 2.4.0、NumPy 1.26.4。每批一次性生成 50,000 条。

```sh
python3 -B scripts/yan_figure3_mwpm.py --output replay/yan-figure3-mwpm/metrics.json
python3 -B -m unittest discover -s tests -p test_yan_figure3_mwpm.py
```

[九处读数与允差](results/yan-figure3-mwpm-20261218/comparison.csv) · [运行记录](results/yan-figure3-mwpm-20261218/run.json) · [测试](tests/test_yan_figure3_mwpm.py)
