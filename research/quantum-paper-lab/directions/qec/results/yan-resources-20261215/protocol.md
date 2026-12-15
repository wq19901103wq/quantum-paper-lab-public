# Yan 等表 2 的 TCN 计算量

比较出版版第 8 页表 2 的全部四行 TCN。主条件用作者发布版电路，d=r=3、5、7、9，四处噪声 p=0.005，小、小、大、大四个模型。按附录 D.2 全局剪枝 80%、70%、80%、80%，末层不剪。按表 6 对卷积和线性层计乘加次数，包含填充位置，按剪枝掩码保留的权重计数。嵌入按查表处理，忽略归一化、激活、偏置、掩码外的量化零和稀疏索引开销。每个模型注入一条全零输入读取形状。一次初始化，种子 17，只用于核实形状和剪枝总量，不训练、不按精度选模型。

乘加数按末位半格判断（983K 为 ±500，其余为 ±50,000）。按正文第 3.3 节、表 13 的并行度和 10% 开销，逐层向上取整，总周期按半周期比较。缺训练后逐层掩码时只判必要范围，范围重叠不能认定复现。另用表 6 的 r 层代替实际时间维度，空间尺寸保持不变。该项只用于定位差异。结论限于软件估算。

在 qec 目录使用 Python 3.11、PyTorch 2.5.1、Stim 1.16.0、NumPy 1.26.4 和 Brevitas 0.12.1。默认复算从归档层形状读取，使用标准库。重新测量需要独立的作者源码目录。

```sh
python3 -B scripts/yan_resources.py --outdir replay/yan-counts
git clone https://github.com/GrahamYan/QEC-neural-decoder-benchmark.git inputs/yan
git -C inputs/yan checkout --detach aeca633b4c30022193dfe1b18a41e860d3496b87
python3 -B scripts/yan_resources.py --source inputs/yan --outdir replay/yan-shapes
python3 -B -m unittest discover -s tests -p test_yan_resources.py
```

两种方式都会写出完整结果。作者程序的四行乘加数均超出表值容差，因此对照脚本返回 1。周期范围有交集只表示相容。
