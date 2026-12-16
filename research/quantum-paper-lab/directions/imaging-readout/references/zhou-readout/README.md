# Zhou 等，单光子贝叶斯读出图 3、4 作图数据

[Harvard Dataverse V1](https://doi.org/10.7910/DVN/L9YIYC)，2026-06-09，CC0 1.0。[原压缩包](https://dataverse.harvard.edu/api/access/datafile/13987213)名为 NeuralNetwork_source_data.zip。文件 MD5 与仓库登记值 `868b96efb1c8feb939301a994b0837b7` 一致，SHA256 为 `8da5130c1c5c4d89d6764b547c67a68b2f9be558d9ddff5d4eec423d397a19a7`。提取图 3 的五份及图 4 的三份 CSV，换行统一为 LF，数值和顺序不变。

[论文](https://doi.org/10.1103/y222-kfxl)及[预印本](https://arxiv.org/abs/2512.20919)。以题名片段 “Bayesian Qubit Readout” 在 [DataCite](https://api.datacite.org/dois?query=%22Bayesian%20Qubit%20Readout%22) 检索，按完整题名回到作者数据页，再用 Dataverse 数据集接口查版本、许可与文件号。数据中 fig3e 的两列分别有 500 和 196 个非空计数。空字段不能补成零。图 3c、3d 用来对照后验与参数轨迹，图 3a、3f 分别给出布居及用时。数据包没有训练器或网络权重。

图 4a–c 的每张表都含布居、跨感兴趣区域的标准差和作者拟合结果。重拟合时只读 data_point 行，保留 fit_parameter 行作独立对照。
