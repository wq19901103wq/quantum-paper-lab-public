# 成像、光镊生成与读出：逐篇实现状态

46 项运行记录；完整复现 0 篇。共享基线运行不代表论文方法已实现。

![成像、光镊生成与读出的论文任务与评测路径](figures/papers.svg)

由总仓库 scripts/render_catalog.py 生成；修改 catalog/papers.json 后重新生成。
清单 SHA256：`9e5acd4f7bf6d73448487af1b45b49e89a208fe74d120c4de21838c1dbcb28f8`

## Creation of a tweezer array for cold atoms utilizing a generative neural network

[论文](https://arxiv.org/abs/2401.06014) · `arxiv:2401.06014`

平台：中性原子锶阵列；全息光镊。材料：正文摘录。收录：参考库。角色：method。

当前状态：**配套基线已运行**。已复用 slmsuite 跑通 GS/WGS 传统对照。

运行记录：

- [slmsuite GS / WGS](results/hologram-20261027/metrics.json)：3 种算法 × 2 种目标阵列，共 6 组相位优化。 限制：128×128 数值演示；未实现 U-Net、相机闭环或 SLM 实验。

可复用源码：

- [slmsuite](https://github.com/holodyne/slmsuite)（可借用工具；许可：MIT）：可学习从目标光斑阵列计算 SLM 全息图，以及相机标定和波前校正，衔接论文的光镊成形环节；不包含该生成神经网络或锶原子实验配置。

可实现部分：复用 slmsuite 全息图生成和标定流程，作为论文生成模型的对照。

缺少的条件：未取得 2000 组 CCD/GS 相位训练对、校准数据、完整残差连接及空间尺寸；已知 Fig.2 通道为 64/128/256/512，SLM/相机型号和部分光学参数已公布。slmsuite 不含作者网络。

比较方式与限制：原文报告吸收成像 SNR 约 14 dB、网络计算 0.16 s 对 GS 约 6 s；光学均匀性是补充量，不能替代 SNR。详见 UNET_TWEEZERS_COMPARISON.md。

来源与版本：

- [arXiv:2401.06014 归档 HTML；缓存未保留具体版本号，以下数字按此次正文记录](https://arxiv.org/html/2401.06014)：Introduction；General idea；Hologram dataset of the atomic array
- [arXiv:2401.06014 归档 HTML；缓存未保留具体版本号，以下数字按此次正文记录](https://arxiv.org/html/2401.06014)：Generative neural network based on the U-net model
- [arXiv:2401.06014 归档 HTML；缓存未保留具体版本号，以下数字按此次正文记录](https://arxiv.org/html/2401.06014)：Generative neural network based on the U-net model；Loading strontium atoms into the tweezer array
- [arXiv:2401.06014 归档 HTML；缓存未保留具体版本号，以下数字按此次正文记录](https://arxiv.org/html/2401.06014)：Experimental analysis
- [arXiv:2401.06014 归档 HTML；缓存未保留具体版本号，以下数字按此次正文记录](https://arxiv.org/html/2401.06014)：Generative neural network based on the U-net model；Experimental analysis；Data Availability
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2401.06014)：Abstract（归档文本）

## Neural-Network-Assisted Bayesian Qubit Readout at the Single-Photon Level for Scalable Atomic Quantum Processors

[论文](https://journals.aps.org/prl/abstract/10.1103/y222-kfxl) · `https://journals.aps.org/prl/abstract/10.1103/y222-kfxl`

平台：原子量子比特荧光读出。材料：全文。收录：参考库。角色：method。

当前状态：**参考实现已运行**。已按图 3 作者数据运行独立参考实现。按图注取六个时点，25、12.5 和 6 ms 的平均保真度分别为 99.7766%、99.1400% 和 98.8748%，均达到印刷精度。11 列后验最大总变差为 4.56×10⁻⁹。

运行记录：

- [Zhou 等图 3 的单光子贝叶斯读出](results/zhou-em-20261216/metrics.json)：按图注取六个时点，25、12.5 和 6 ms 的平均保真度分别为 99.7766%、99.1400% 和 98.8748%，均达到印刷精度。11 列后验最大总变差为 4.56×10⁻⁹。 限制：按图 3c–e 的计数推得的末轮布居比图 3a 低 0.004299。只重算公开数据，未训练神经网络。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：图 3 的公开光子计数、后验、参数与用时表可独立复算。

缺少的条件：图 3e 只有一组计数，表中非空数与正文样本数不同。还缺完整标定、精确的分布和更新规则、神经网络配置与训练预算。按图 3c–e 的计数推得的末轮布居比图 3a 低 0.004299。只重算公开数据，未训练神经网络。

比较方式与限制：公开测量记录的离线重算单列，不计为新仿真成果。

来源与版本：

- [归档摘要；未必与正文摘录版本一致](https://journals.aps.org/prl/abstract/10.1103/y222-kfxl)：Abstract（归档文本）
- [Harvard Dataverse V1, CC0](https://doi.org/10.7910/DVN/L9YIYC)：Fig. 3a, 3c–3f

## Deep learning for optical tweezers

[论文](https://onlinelibrary.wiley.com/doi/10.1515/nanoph-2024-0013) · `https://onlinelibrary.wiley.com/doi/10.1515/nanoph-2024-0013`

平台：光镊综述；包含非原子对象。材料：正文摘录。收录：参考库。角色：review。

当前状态：**背景与综述**。保留为综述与方法索引。

运行记录：

- 背景条目，不作为单一算法复现任务。

可复用源码：

- [slmsuite](https://github.com/holodyne/slmsuite)（可借用工具；许可：MIT）：可动手学习综述涉及的全息光镊设计与标定环节；它不是综述中各项深度学习方法的统一实现，也不覆盖所有微粒跟踪和生物实验任务。

可实现部分：以 slmsuite 复用全息光镊、相机标定和波前校正；按综述追溯具体原论文。

缺少的条件：综述没有单一可复现算法；细胞/微粒任务不能直接归入中性原子量子计算。

比较方式与限制：每个被选原论文另设任务和指标；不设整篇综述复现率。

来源与版本：

- [arXiv:2401.02321v1，2024-01-04；API 明确关联 DOI 10.1515/nanoph-2024-0013，未核对出版版差异](https://arxiv.org/html/2401.02321v1)：综述 定位与跟踪
- [arXiv:2401.02321v1，2024-01-04；API 明确关联 DOI 10.1515/nanoph-2024-0013，未核对出版版差异](https://arxiv.org/html/2401.02321v1)：综述 标定与光力
- [arXiv:2401.02321v1，2024-01-04；API 明确关联 DOI 10.1515/nanoph-2024-0013，未核对出版版差异](https://arxiv.org/html/2401.02321v1)：综述 控制与设计
- [arXiv:2401.02321v1，2024-01-04；API 明确关联 DOI 10.1515/nanoph-2024-0013，未核对出版版差异](https://arxiv.org/html/2401.02321v1)：综述 问题与数据
- [arXiv:2401.02321v1，2024-01-04；API 明确关联 DOI 10.1515/nanoph-2024-0013，未核对出版版差异](https://arxiv.org/html/2401.02321v1)：综述 架构与验收

## Comparison of Atom Detection Algorithms for Neutral Atom Quantum Computing

[论文](https://arxiv.org/abs/2409.16856) · `arxiv:2409.16856`

平台：中性原子占据检测；模拟图像。材料：正文摘录。收录：参考库。角色：benchmark。

当前状态：**作者工程部分已运行**。作者光学/qCMOS模拟器、Wei NPR及本地全局GN完成12档曝光、1200测试帧比较；另用同一批帧补跑Wei相位估计分支，50ms起与已知相位一致，低曝光时少数帧偏半格。Fisher矩阵另行重建。曝光增加时误差下降，但完整算法排序尚未重现。在 60 个电子的剂量下，SN 占据方差的论文拟合为 195.568，本次为 185.170，低 10.398 平方电子。低剂量的相对差距更大。用本地方差预测的误差率在图 5 的 47 个可见点全部偏低。把原文拟合代入高斯尾概率公式，部分邻位占据时的漏报率 8/8 在半线宽内。联合求解时，9 和 10 e⁻ 无正解。9 种配置各比较 8 档曝光。误报和漏报各有 4/72 项落在线条半宽内，没有一条完整曲线达标。图 6–10 有 192 个原图读数。两种 GN 权重分别比较，216 项中 47 项落在原图半线宽内。18 条曲线各自调整固定增益，也都无法同时覆盖 12 档曝光。图 11 的 72 组误报与漏报仅 16 组存在共同可行阈值。图 10 的 12 张留存测试图上，窗口扩大后光电子率从 2731 变为 2898，原文约 2881。1,440 帧全部按原种子重建。81² 窗口的光电子率 2886.71 e⁻/s，原文约 2881。图 10 方差通过 7/24，补齐 ROI 半径 2 和三档 Wiener 仿真。20 ms 的 GN 81² 漏报率为 1.3218%，原图 1.3000%，差 +0.0218 个百分点。高斯模型只在 6/64 组中有可行阈值。72 组中，固定校准阈值通过 2 组，事后挑选单个阈值可解释 16 组，允许随机阈值也只能解释 29 组。空位和占据各 8 万时，80 个读数都可表示。按本地分母只能表示 69 个，余下 11 个集中在 35 和 40 ms。给定原表方差，图 5 六条理论曲线 48/48 点通过。用本地相机模型计算方差，0/48 点通过。固定背景加杂散光，按理论收集速率换算曝光，图 4 方差 72/72 与原表相差不超过 0.005，图 5 错误率 48/48 通过。81×81 窗口的空位方差通过 11/12 点，原为 1/12。图 11 共少错 1,026 次。81×81 窗口下的空位方差可以用同一常数校正，但要同时解释占据方差，最小偏差仍达原图半线宽的 2.213 倍。

运行记录：

- [五种传统图像检测方法](results/detection-20261027/metrics.json)：16 张校准图、32 张测试图；阈值仅在校准集选择。 限制：固定 PSF 非负线性拟合不是论文迭代 Gauss–Newton；输入不是论文 EMCCD 模拟器。
- [CAPS 投影与 C++ 重建](results/projection-20261027/metrics.json)：与传统检测同一测试输入：512 位点、0 次误检/漏检。 限制：小型合成数据、已知 PSF/位置；未做自动标定、低间距算法或论文级精度比较。
- [原子检测算法对比（本地模拟）](results/local-atom-detection/metrics.json)：历史高斯模拟已运行：80ms总错误率GN/Wiener/RL/ROI为0.66%/0.86%/1.11%/1.56%；这是简化模型结果，不构成论文Fig.11复现。 限制：17px PSF与20px间距不重叠；本地相机常数、8校准/12测试图；缺SR和类别分母，旧CR参照公式未对齐原文；计时为均值。
- [作者成像模型全尺寸短跑](results/author-detection-grid40-smoke-20261102/metrics.json)：1024²像素、40²位点，5/20/80ms，每点2校准加3测试；包含条件FP/FN、振幅与成本。 限制：小样本；公开配置未确认与论文相同，GN本地重建，SR使用已知相位。
- [作者PSF与图像生成响应比较](results/author-psf-diagnostic-20261102/metrics.json)：无噪声比较41/81窗口、完整光学响应与GN振幅偏差。 限制：诊断本地运行条件，不构成论文算法排名或作者代码错误判定。
- [成像模拟器遍历优化比较](results/author-simulator-equivalence-20261102/bounded.json)：两种图像尺寸同种子图像及占据标签逐位一致；保留原始与优化耗时。 限制：仅本次两个配置；浮点下溢范围外省略循环，不更换物理模型。
- [原子检测完整Fisher矩阵重建](results/author-fisher-refined-20261102/metrics.json)：240剂量、NN/SN/AN与中心空/占据；公开光学配置下重建25参数Fisher矩阵。 限制：公开配置未确认原论文一致；高斯分类近似不等于普遍错误率下界。
- [作者成像模型完整曝光比较](results/author-detection-full-20261102/metrics.json)：12档曝光、240校准帧和1200测试帧，完成八方法条件FP/FN、振幅、方差与耗时比较。 限制：公开配置未确认为原文配置；GN本地重建，NPR使用已知相位；论文完整算法排序尚未重现。
- [作者帧上的 Wei 相位估计对照](results/author-phase-detection-full-20261102/metrics.json)：12档曝光、同一批帧，比较图像定相SR与已知相位NPR；50ms起两者一致，低曝光少数帧偏半格。 限制：参考点、搜索范围与阈值为本地设置；公开相机配置未确认；CPU耗时不能与原文SR时间直接比较。
- [Winklmann 等的原子检测阈值](results/fisher-curves-20261215/metrics.json)：在 60 个电子的剂量下，SN 占据方差的论文拟合为 195.568，本次为 185.170，低 10.398 平方电子。低剂量的相对差距更大。 限制：原相机参数未确认，阈值换算假定两类均为高斯分布。
- [Winklmann 等图 5 的方差与阈值联合对照](results/fisher-joint-20261215/metrics.json)：用本地方差预测的误差率在图 5 的 47 个可见点全部偏低。把原文拟合代入高斯尾概率公式，部分邻位占据时的漏报率 8/8 在半线宽内。联合求解时，9 和 10 e⁻ 无正解。 限制：两条近似拟合无法唯一确定空位方差。尚未确认原相机配置，读图值不能代替原始数组。
- [Winklmann 等图 11 的误报和漏报](results/detection-fig11-20261215/metrics.json)：9 种配置各比较 8 档曝光。误报和漏报各有 4/72 项落在线条半宽内，没有一条完整曲线达标。 限制：同一算法的不同设置分别统计，论文的相机、阈值与配置选择仍未完全对齐。
- [Winklmann 等图 6–10 的原子检测方差](results/detection-variance-20261215/metrics.json)：图 6–10 有 192 个原图读数。两种 GN 权重分别比较，216 项中 47 项落在原图半线宽内。18 条曲线各自调整固定增益，也都无法同时覆盖 12 档曝光。 限制：作者未说明每种算法的方差换算细节。ROI 半径 2 和另三种 Wiener 配置没有本地全规模数据。
- [Winklmann 等图 10 和图 11](results/detection-threshold-20261215/metrics.json)：图 11 的 72 组误报与漏报仅 16 组存在共同可行阈值。图 10 的 12 张留存测试图上，窗口扩大后光电子率从 2731 变为 2898，原文约 2881。 限制：大窗口只试了每档一帧。穷举阈值的结果只用于判断可行性。
- [Winklmann 等的全尺寸成像仿真](results/detection-replay-20261215/metrics.json)：1,440 帧全部按原种子重建。81² 窗口的光电子率 2886.71 e⁻/s，原文约 2881。图 10 方差通过 7/24，补齐 ROI 半径 2 和三档 Wiener 仿真。 限制：新增十条方差曲线均未全部吻合。参数 15 比 10 少错 38 次，尚不能判定优劣。
- [Winklmann 等图 11 的误报与漏报](results/detection-joint-20261215/metrics.json)：20 ms 的 GN 81² 漏报率为 1.3218%，原图 1.3000%，差 +0.0218 个百分点。高斯模型只在 6/64 组中有可行阈值。 限制：原阈值规则仍缺失，高斯近似无法解释全部曝光。
- [Winklmann 等图 11 的阈值波动](results/detection-mixture-20261216/metrics.json)：72 组中，固定校准阈值通过 2 组，事后挑选单个阈值可解释 16 组，允许随机阈值也只能解释 29 组。 限制：其余 43 组的期望误差无法由同一组内与类别及位置无关的阈值波动解释。
- [Winklmann 图 11 的误报和漏报](results/detection-counts-20261216/metrics.json)：空位和占据各 8 万时，80 个读数都可表示。按本地分母只能表示 69 个，余下 11 个集中在 35 和 40 ms。 限制：这是分母的必要条件，作者真实占据数未知。算法仿真仍未达标。
- [Winklmann 图 5–11 的理论界与图像分类](results/detection-half-20261216/metrics.json)：给定原表方差，图 5 六条理论曲线 48/48 点通过。用本地相机模型计算方差，0/48 点通过。 限制：图 6–10 的七种配置在 50% 装载下通过 60/168 点。图 11 两率同时通过 1/40 组，相机配置和实际阈值程序仍缺。
- [Winklmann 图 4、5 的背景光与剂量换算](results/detection-background-20261216/metrics.json)：固定背景加杂散光，按理论收集速率换算曝光，图 4 方差 72/72 与原表相差不超过 0.005，图 5 错误率 48/48 通过。 限制：背景处理和时间换算是根据残差提出的假设，尚未确认作者实现。公开成像器的规则保持原样，图 6–11 仍有差异。
- [Winklmann 图 10、11 的拟合窗口与分类误差](results/detection-aperture-20261216/metrics.json)：81×81 窗口的空位方差通过 11/12 点，原为 1/12。图 11 共少错 1,026 次。 限制：占据方差仍为 0/12，15 ms 至 80 ms 的两类方差不能用同一档的共同倍数对齐。
- [Winklmann 图 6、7、10 的成像方差](results/detection-excess-20261216/metrics.json)：81×81 窗口下的空位方差可以用同一常数校正，但要同时解释占据方差，最小偏差仍达原图半线宽的 2.213 倍。 限制：三类残差模型均未解释全部曝光档，未确认原相机和拟合配置。

可复用源码：

- [CAPS Neutral Atom Image Analysis](https://github.com/caps-tum/neutral-atom-image-analysis)（可借用工具；许可：LGPL-3.0（根 LICENSE））：后续C++投影/重建模块已运行；与本文原Wei库结果分别记录。
- [scikit-image](https://github.com/scikit-image/scikit-image)（可借用工具；许可：BSD-3-Clause）：复用现成反卷积函数并统一校准和评估。
- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：复用稀疏矩阵与CG实现本地全局PSF拟合；不是作者完整GN程序。
- [Neutral atom imaging simulation](https://github.com/caps-tum/neutral-atom-imaging-simulation)（作者源码；许可：根目录LGPL-2.1；pip元数据MIT，存在不一致）：复用范围与版本见ATOM_DETECTION_COMPARISON.md。
- [Imaging sorting integration](https://github.com/jonaswinklmann/imaging-sorting-integration)（可借用工具；许可：尚未确认）：复用范围与版本见ATOM_DETECTION_COMPARISON.md。
- [Wei State Reconstruction](https://github.com/david-wei/state_reconstruction)（可借用工具；许可：根目录LGPL-3.0；setup GPLv3，存在不一致）：复用范围与版本见ATOM_DETECTION_COMPARISON.md。
- [libics](https://github.com/david-wei/libics)（可借用工具；许可：根目录LGPL-3.0；setup GPLv3，存在不一致）：复用范围与版本见ATOM_DETECTION_COMPARISON.md。

可实现部分：复用CAPS模拟器、公开integration配置与Wei State Reconstruction NPR；GN仍为本地全局加权拟合。历史阈值与统计工具继续复用。

缺少的条件：已取得图 5–11 的作图表，原相机参数和逐帧输入仍不全。SR 相位搜索范围与参考点使用本地配置。图 5 的高斯近似无法唯一确定空位方差。作者未说明每种算法的方差换算细节。穷举阈值的结果只用于判断可行性。新增十条方差曲线均未全部吻合。参数 15 比 10 少错 38 次，尚不能判定优劣。原阈值规则仍缺失，高斯近似无法解释全部曝光。其余 43 组的期望误差无法由同一组内与类别及位置无关的阈值波动解释。这是分母的必要条件，已缩小后几档占据位范围。图 6–10 的七种配置在 50% 装载下通过 60/168 点。图 11 两率同时通过 1/40 组，相机配置和实际阈值程序仍缺。背景处理和时间换算是根据残差提出的假设，尚未确认作者实现。公开成像器的规则保持原样，图 6–11 仍有差异。占据方差仍为 0/12，15 ms 至 80 ms 的两类方差不能用同一档的共同倍数对齐。三类残差模型均未解释全部曝光档，未确认原相机和拟合配置。

比较方式与限制：旧总错误率不是条件FP/FN，旧计时为均值而非中位数，未保存Wilson区间；旧CR参照公式与原文不一致。新入口保留类别分母及逐帧中间量。见ATOM_DETECTION_COMPARISON.md。

来源与版本：

- [arXiv:2409.16856v1；本次静态归档正文](https://arxiv.org/html/2409.16856v1)：归档段 1、归档段 2、归档段 3、归档段 4、归档段 9、归档段 10、归档段 12、归档段 30、归档段 31、归档段 32、归档段 33、归档段 36、归档段 59
- [arXiv:2409.16856v1；本次静态归档正文](https://arxiv.org/html/2409.16856v1)：归档段 62、归档段 65、归档段 67、归档段 68、归档段 69、归档段 72、归档段 73、归档段 74、归档段 75、归档段 77、归档段 78、归档段 79、归档段 81、归档段 82、归档段 83、归档段 84、归档段 85
- [arXiv:2409.16856v1；本次静态归档正文](https://arxiv.org/html/2409.16856v1)：归档段 87、归档段 89、归档段 96、归档段 97、归档段 103、归档段 109、归档段 110
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2409.16856)：Abstract（归档文本）

## Efficient Image Reconstruction Architecture for Neutral Atom Quantum Computing

[论文](https://arxiv.org/abs/2603.03149) · `arxiv:2603.03149`

平台：中性原子图像重建硬件。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。相关作者 HLS 功能仿真已完成：8 归档目录含 7 组独立输入，5372 个独立位点，与原 CPU-opt 相对 L2 为 4.98e-8–2.87e-6；未复现原文时序与资源。原文仅定性说明舍入差异。按两份输入去重后，7 组中有 5 组的归档缩放消除了 99.76%–99.96% 的误差能量。16×16 组反而增加 231.31%。

运行记录：

- [CAPS 投影与 C++ 重建](results/projection-20261027/metrics.json)：与传统检测同一测试输入：512 位点、0 次误检/漏检。 限制：小型合成数据、已知 PSF/位置；未做自动标定、低间距算法或论文级精度比较。
- [相关作者 HLS 图像重建功能仿真](results/hls-projection-author-20261102/metrics.json)：7 组独立归档输入、5372 位点与原 CPU-opt 一致到约百万分之几；归档投影和舍入另作诊断。 限制：源码指向后续 DAC 版本；没有占据真值，未复现 FPGA 时序/资源。40x40 两目录重复；本地误差容限不是论文标准。
- [图像重建亮度的归一化偏差](results/projection-rounding-20261215/metrics.json)：原文仅定性说明舍入差异。按两份输入去重后，7 组中有 5 组的归档缩放消除了 99.76%–99.96% 的误差能量。16×16 组反而增加 231.31%。 限制：现有代码对应后续版本。误差分解无法确定全部舍入来源，未复现原文周期时序。

可复用源码：

- [CAPS Neutral Atom Image Analysis](https://github.com/caps-tum/neutral-atom-image-analysis)（可借用工具；许可：LGPL-3.0（根 LICENSE））：已运行独立软件投影/重建配套模块，未验证本文完整流程或 FPGA 实现。
- [AtomFlow](https://github.com/caps-tum/ATOMFLOW/tree/main/Image_analysis)（可借用工具；许可：整仓许可未注明）：复用同团队后续 DAC 论文 HLS 图像重建源码；尚未确认与本篇 DATE 版本完全对应。

可实现部分：已调用同组后续 DAC 论文的原 HLS reconstruct 与原 CPU-opt，复用全部归档输入；Image_analysis 子目录许可明确。

缺少的条件：现有源码 README 指向 arXiv:2604.00816，尚未确认与 DATE 2603.03149 的版本对应；缺原图完整输入、占据阈值和周期时序仿真。当前源码是 float32 而非定点；不要求板卡实测。现有代码对应后续版本。误差分解无法确定全部舍入来源，未复现原文周期时序。

比较方式与限制：帧大小、阵列大小、图像处理时间、资源；不把 115 微秒等同完整组装时间。

来源与版本：

- [arXiv:2603.03149v1；本次静态归档正文](https://arxiv.org/html/2603.03149v1)：归档段 6、归档段 9、归档段 10、归档段 11、归档段 12
- [arXiv:2603.03149v1；本次静态归档正文](https://arxiv.org/html/2603.03149v1)：归档段 14、归档段 18、归档段 20、归档段 22、归档段 23
- [arXiv:2603.03149v1；本次静态归档正文](https://arxiv.org/html/2603.03149v1)：归档段 25、归档段 27
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2603.03149)：Abstract（归档文本）

## Quantum parameter estimation with uncertainty quantification from continuous measurement data using neural network ensembles

[论文](https://doi.org/10.1088/1361-6455/aeb055) · `doi:10.1088/1361-6455/aeb055`

平台：两能级系统连续测量；数值轨迹。材料：正文摘录。收录：候选，未升级。角色：method。

当前状态：**作者工程部分已运行**。作者权重在原40万测试上的无噪声、标签噪声、时间抖动、对抗训练结果已计算；前三项吻合原日志。Bayes、有偏下界、后验示例及五档不确定性/PIT分析已补齐。 INT8精度/存储及光机械20000条ABC已完成；作者量化统计漏计打包权重，ABC原误差定义接近MAE。 图 7a 按论文规模独立模拟 200 万条轨迹，196 个可读点的平均绝对差为 0.000230。图 7b 将已有抖动仿真与原图对照，191 个可读点的平均绝对差为 0.000008。 图 10 已按 16 万条训练轨迹重训十网络集成，并在 1,600 万条独立测试轨迹上逐点对照论文热图。图 3 已按原预算重训无噪声一维网络，单网络与十网络集成的平均 RMSE 分别为 0.183926、0.176080，作者日志为 0.174796、0.172143。 图 4、5 已独立重训。时间抖动及标签噪声下，集成平均 RMSE 分别为 0.246266、0.212879，均高于本次单网络。图 5a 两种网络的 RMSE 在全部 40 点均低于 0.52。 图 6 的 10 个对抗训练网络均完成 146 轮。集成在全部 40 个失谐点上优于普通单网络，平均误差降幅为 30.66%（论文约 29.54%）。零失谐处集成误差比原图高 0.15917。 图 11 已完成 100 个失谐点的独立重训对照。CNN 的 100 点平均 RMSE 为 1.31707，原图约为 1.31808，差 −0.00102。统一在同一批轨迹上比较 RMSE 后，CNN 在 80/100 点低于 ABC。 图 12b 的三种方法已按 9 个批量实测。9 条轨迹时，量化网络相对 ABC 和 NUTS 分别快 556 和 17,012 倍，论文原图约为 467 和 23,255 倍。统一每分量 RMSE 后，外侧五层网络减贝叶斯的均值，原图约为 0.030950，本地重训与缓存为 0.029748，差 −0.001202。两者均为贝叶斯误差较低。

运行记录：

- [连续测量集成网络作者验证集推理](results/ensemble-author-validation-20261102/metrics.json)：作者 8000 条验证轨迹与原权重；验证集参与作者模型选择，独立测试另行运行。 限制：不能代替独立测试或全部论文任务；单网络与集成的参数误差、区间与选择条件见报告。
- [连续测量集成估计原独立测试](results/ensemble-author-test-20261102/metrics.json)：作者40万测试轨迹、single/ensemble权重与Bayes基线。 限制：原权重推理；统计下界另有运行，未重训或完成其他噪声任务。
- [连续测量估计的有偏统计下界](results/ensemble-author-crb-20261102/metrics.json)：复用作者40万测试轨迹及旧Notebook的Fisher和偏差梯度过程。 限制：标准差下界与RMSE下界分列；零失谐不可辨识，未重训。
- [标签噪声训练权重原测试](results/ensemble-label-noise-20261102/metrics.json)：作者标签噪声权重在40万干净测试轨迹上的误差，与作者日志及干净Bayes比较。 限制：冻结权重；未重训，Bayes未使用噪声标签；其余任务另列。
- [双参数Bayes原缓存与RMSE口径](results/ensemble-bayes-2d-cache-20261102/metrics.json)：重算作者1600万条双参数Bayes预测，原向量误差与每分量误差并列。 限制：未重跑UltraNest；公开代码网络/Bayes分母不同，缺少匹配网络权重，不能判断方法排名。
- [时间抖动训练权重原测试](results/ensemble-feature-noise-20261102/metrics.json)：原40万含噪轨迹、作者含噪训练权重；网络误差与日志吻合。 限制：冻结权重；Bayes沿用无噪声似然，100/500积分分别保留，未重训。
- [集成与Bayes后验分布对照](results/ensemble-posterior-20261102/metrics.json)：原示例后验重叠系数及每失谐前100条的完整曲线。 限制：前100条对应Notebook；论文随机选择未给种子，整条曲线无作者数值缓存，未重训。
- [对抗训练集成原含噪测试](results/ensemble-adversarial-20261102/metrics.json)：原40万条含噪轨迹上比较干净训练single、FGSM集成及同输入Bayes。 限制：作者权重推理，未重训；缺原Fig.6数值，Bayes使用无噪声似然。
- [集成不确定性分解与PIT校准](results/ensemble-uncertainty-20261102/metrics.json)：五档抖动各40万轨迹，分开预测方差与估计误差，并重算干净PIT分布。 限制：作者交互随机状态未知，无原分布外/校准数组；PIT不是中心区间覆盖率，未重训。
- [集成网络INT8精度与存储对照](results/ensemble-quantization-20261102/metrics.json)：作者40万条测试上运行动态INT8，分开张量载荷、序列化体积与推理时间。 限制：作者统计遗漏打包权重；本机qnnpack更慢，不能外推论文机器性能；未重训。
- [光机械原轨迹ABC估计](results/ensemble-optomech-abc-20261102/metrics.json)：作者算法在原20000条测试上运行；MAE与RMSE分别统计，保留原直方图边界行为。 限制：本地显式随机种子；光机械CNN权重缺失、训练标签符号不一致，不能完成方法排名。
- [图 7 驱动频率漂移与时间抖动的预测方差](results/ensemble-rabi-shift-20261210/metrics.json)：图 7a 五档驱动各 40 个失谐点、每点 1 万条新轨迹，196 个可读点的平均绝对差为 0.000230。图 7b 将已有结果与论文图的 191 个可读点逐一比较，平均绝对差为 0.000008。 限制：图 7a 四档缺作者原批次轨迹，采用同一两能级模型独立抽样。图 7a、7b 各有 4、9 个重叠点，论文值按 v3 原图读数。使用冻结权重。
- [图 10 双参数估计的集成重训与贝叶斯对照](results/ensemble-two-parameter-20261210/metrics.json)：按论文规模训练十个网络，测试 1,600 万条独立轨迹。网络热图的平均 RMSE 比论文估读高 0.00073。统一两分量误差分母后，平滑热图的所有参数点均为贝叶斯误差较低。 限制：论文值来自 v3 图 10 色带。未取得对应的原网络权重，网络用独立样本在 CPU 上训练。贝叶斯沿用原预测缓存，网络与贝叶斯仅按相同参数点比较。
- [图 3 无噪声一维网络的原预算重训与论文对照](results/ensemble-one-parameter-20261210/metrics.json)：重训 20 个候选及 10 个集成成员，在 40 万条原轨迹上测试。单网络与集成的平均 RMSE 分别比论文日志高 0.009130、0.003937。集成在 34/40 个失谐点优于单网络，作者原权重为 30/40。 限制：按作者记录重跑候选配置与停止轮数，使用独立种子和 CPU float32。主表固定作者入选配置，本地按验证集另选的结果单列。贝叶斯沿用原轨迹上的既有重算。
- [图 4 时间抖动下一维网络的独立重训](results/ensemble-feature-retrain-20261211/metrics.json)：单网络与集成平均 RMSE 为 0.241181、0.246266，相比作者日志分别为 −0.001685、+0.007557。集成在 26/40 个失谐点误差较低，低失谐处的差距使平均误差排序反转。 限制：按作者日志重跑 20 个候选及实际停止轮数，固定作者入选配置。每组独立重训一次，使用独立初始化和 CPU float32。本地验证集另选的单网络单列。
- [图 5 标签噪声下一维网络的独立重训](results/ensemble-label-retrain-20261211/metrics.json)：单网络与集成平均 RMSE 为 0.205841、0.212879，相比作者日志分别为 −0.019503、+0.001003。两者在全部 40 点均低于论文的 0.52 门槛。集成方差在 22/40 点较低，但 40 点平均方差高于单网络。 限制：按作者日志重跑 20 个候选及实际停止轮数，固定作者入选配置。每组独立重训一次，使用独立初始化和 CPU float32。本地验证集另选的单网络单列。
- [图 6 对抗集成的独立重训与论文逐点对照](results/ensemble-adversarial-retrain-20261211/metrics.json)：普通单网络和对抗集成的平均 RMSE/γ 在原图约为 0.35822、0.25240，本次为 0.38734、0.26859，差值为 +0.02912、+0.01619。集成在全部 40 点优于单网络，零失谐处集成误差比原图高 0.15917。 限制：论文值从原图读出。每个成员独立训练 146 轮，共训练一组 10 个成员。单网络复用图 3 的独立重训权重。本地使用 CPU float32，作者使用 GPU 混合精度。
- [图 11 光机械腔失谐的 CNN 独立重训与 ABC 逐点对照](results/ensemble-optomech-fig11-20261211/metrics.json)：图 11 已完成 100 个失谐点的独立重训对照。CNN 的 100 点平均 RMSE 为 1.31707，原图约为 1.31808，差 −0.00102。统一在同一批轨迹上比较 RMSE 后，CNN 在 80/100 点低于 ABC。 限制：论文两条曲线均来自读图。CNN 与 ABC 原指标和测试轨迹数不同。CNN 仅独立训练一组十成员集成，本地使用 Apple GPU float32，作者使用 CUDA 混合精度，两份 Notebook 指向的原权重均未取得。
- [图 12b 量化网络与 ABC、NUTS 的推理用时](results/ensemble-fig12b-20261211/metrics.json)：9 条轨迹时，量化网络相对 ABC 和 NUTS 分别快 556 和 17,012 倍，论文原图约为 467 和 23,255 倍。 限制：本机与原图使用不同 CPU，论文参照由图上标记读取。ABC 将两能级输入与光机械候选库匹配，三法在相同估计精度下的速度比仍未知。
- [Anteneh 等图 10 的边界误差](results/ensemble-edges-20261215/metrics.json)：统一每分量 RMSE 后，外侧五层网络减贝叶斯的均值，原图约为 0.030950，本地重训与缓存为 0.029748，差 −0.001202。两者均为贝叶斯误差较低。 限制：放宽读图误差后部分边带无法区分。作者二维权重与具体训练批次仍缺失。

可复用源码：

- [ensemble-param-est](https://github.com/amanuelanteneh/ensemble-param-est)（作者源码；许可：代码未声明；Zenodo 数据 CC-BY-4.0）：复用作者前向网络与似然，采用 Zenodo 作者权重及测试数据。

可实现部分：作者 HistDense 单网络、10 模型集成及等待时间似然；Zenodo 权重和独立轨迹。

缺少的条件：图 10 原网络的具体训练批次未确认，本次测试与贝叶斯缓存按参数点对齐，轨迹独立抽样。双参数网络和 Bayes 的 RMSE 分母不同，图 11 已按物理符号修正训练标签，训练和绘图 Notebook 各自指向的光机械原权重均未取得，原曲线只能读图。图 7 有重叠点，四个驱动漂移档缺作者原始轨迹，随机执行顺序未公开。图 12b 原始逐次计时和量化后端未公开，本次与论文使用不同的 CPU。放宽读图误差后部分边带无法区分。作者二维权重与具体训练批次仍缺失。

比较方式与限制：图 3 的平均 RMSE 对照作者 MLflow 日志，逐点 RMSE、偏差与点数对照作者原权重在同一测试集上的结果。图 7 按失谐逐点对照论文 v3 的平均总预测方差，论文图上可读的点与同条件本地结果配对。估计误差和校准另列。 图 10 汇报原图两面板各自的 RMSE，并将贝叶斯换为与网络相同的每分量 RMSE 后单列格点及边界比较。 图 4、5a 的平均 RMSE 对照作者 MLflow 日志。两图的逐点 RMSE 及图 5b 的估计量方差对照公开权重在同一测试轨迹上的结果。 图 6 逐点对照论文原图、作者公开权重和独立重训在同一批含抖动轨迹上的 RMSE/γ。 图 11 按 CNN 与 ABC 各自的原图指标逐点对照，并在同一批 20,000 条轨迹上比较普通 RMSE。 图 12b 按正文及作者代码，每批 20 次取算术均值，分别对照原图整批耗时和贝叶斯用时除以 INT8 用时的倍数。

来源与版本：

- [arXiv:2509.10756v1](https://arxiv.org/html/2509.10756v1)：物理问题与数据
- [arXiv:2509.10756v1](https://arxiv.org/html/2509.10756v1)：网络与训练
- [arXiv:2509.10756v1](https://arxiv.org/html/2509.10756v1)：精度与噪声
- [arXiv:2509.10756v1](https://arxiv.org/html/2509.10756v1)：漂移与速度
- [归档摘要；未必与正文摘录版本一致](https://doi.org/10.1088/1361-6455/aeb055)：Abstract（归档文本）

## Qubit Readout Discrimination through Fuzzy Clustering

[论文](https://doi.org/10.1145/3847660) · `doi:10.1145/3847660`

平台：IBM 超导量子比特读出；四台设备。材料：仅摘要。收录：候选，未升级。角色：method。

当前状态：**尚缺实现条件**。仅摘要，缺原始读出数据与聚类配置；候选状态未变。

运行记录：

- 本条目尚无可报告的算法运行。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：先取得正文和数据；若确认可用，复用现成 fuzzy c-means 实现。

缺少的条件：目前可用摘要，OpenAlex 仅列出版位置。缺 I/Q 数据或读出生成模型、标签划分、FCM 参数和置信阈值。GHZ/W 指标还需相应电路测量记录。

比较方式与限制：FCM 加置信度过滤包含后选择；assignment fidelity、接受比例和 GHZ/W 态保真度需分别报告，不能把后选择提升当成无条件准确率。详见 FUZZY_READOUT_COMPARISON.md。

来源与版本：

- [归档摘要；未必与正文摘录版本一致](https://doi.org/10.1145/3847660)：Abstract（归档文本）
