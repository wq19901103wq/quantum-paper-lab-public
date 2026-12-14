# 成像、光镊生成与读出：第三方来源与许可

![光镊生成和成像重建分别复用了什么？ 目标光斑图，交给 slmsuite 的迭代投影算法 → 调制器相位，传播后评估焦面光强。另一路从相机图像与点扩散函数，交给重建器或反卷积算法 → 位点亮度，按校准阈值推断各位点占据。](figures/third-party.svg)

优先直接调用固定版库或作者 checkout；不复制上游实现到本仓库。环境锁文件固定传递依赖，以下列出主要算法来源。

- [slmsuite](https://github.com/holodyne/slmsuite)：MIT；版本 `0.4.1`。GS、WGS-Leonardo、WGS-Kim 数值基线已运行。
- [SciPy](https://github.com/scipy/scipy)：BSD-3-Clause；版本 `1.12.0 / 1.13.1`。匹配、脉冲优化与通用优化器基线已运行。
- [scikit-image](https://github.com/scikit-image/scikit-image)：BSD-3-Clause；版本 `0.23.2`。Wiener、无监督 Wiener、Richardson–Lucy 已运行。
- [CAPS Neutral Atom Image Analysis](https://github.com/caps-tum/neutral-atom-image-analysis)：LGPL-3.0（根 LICENSE）；版本 `149c7965b3ce81610ecca57af681e80b834c0df6`。C++ 重建已运行：32 张合成图、512 个位点。

CAPS 根 LICENSE 为 LGPL-3.0，setup.py 的 MIT 标注冲突已记录。其 Eigen / pybind11 子模块保持原许可；构建记录保存准确提交。macOS 构建适配只改编译命令，未改上游算法。已知 PSF 入口中的 isinstance(psf, np.array) 无法正常使用，因此调用固定版内部投影生成函数；自动标定并未运行。

- [ensemble-param-est](https://github.com/amanuelanteneh/ensemble-param-est)：固定提交 `b1affcb7c6033c2c6a18d5e772130c730afae471`；未发现仓库许可。只在本地作者 checkout 中调用其模型与等待时间密度，不将源码复制进本项目。权重和数据来自 Zenodo 17014659/8305509，使用范围见运行记录。
- [ParamEst-NN](https://github.com/CarlosSMWolff/ParamEst-NN)：GPL-3.0；固定提交 `60f6bf5ccb618581c457b64a13b428be915bc654`。从本地作者 Notebook 读取 Fisher/score 函数，对照下界计算；未把完整 Notebook 复制进项目。

- [neutral-atom-imaging-simulation](https://github.com/caps-tum/neutral-atom-imaging-simulation)：`c7e2ab25dd763fb16c3881ffe38c124363991f1c`；根许可 LGPL-2.1、pip 包 MIT 标注冲突。通过本地作者 checkout 调用原光学/qCMOS模型，macOS 使用动态库构建。
- [imaging-sorting-integration](https://github.com/jonaswinklmann/imaging-sorting-integration)：`eab153f2ad5d163ac333f1d7833b5add50adb38a`；采用其公开配置及 Notebook 覆盖项，尚未确认其与2024论文图像数据集相同。
- [state_reconstruction](https://github.com/david-wei/state_reconstruction)：`a4cdc3b3f9cf128344b6cdc99552f848828ba136`；原 Wei NPR 投影器。根 LGPL-3.0 与 setup GPLv3 标注不同，保留上游许可文件。
- [libics](https://github.com/david-wei/libics)：`217173657b784e22bbdc301c1ced375c2d17e2e2`；原投影器依赖。根 LGPL-3.0 与 setup GPLv3 标注不同。本地仅将配置目录改为支持 `LIBICS_CONFIG_DIR`，避免写用户主目录；未更改数学方法。
- [FFTW](https://www.fftw.org/)：3.3.10，GPL-2.0-or-later；作者光学模拟器的FFT依赖，动态库从 pyfftw 0.15.1 的 macOS arm64 wheel 提取到工作区，未从 FFTW 源码本地编译。作者模拟器本身在本机编译；两者来源分别记录。

## 论文图和数据来源

Amanuel Anteneh, *Quantum parameter estimation with uncertainty quantification from continuous measurement data using neural network ensembles*, [arXiv:2509.10756v3](https://arxiv.org/abs/2509.10756v3)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。`paper-*.png` 为论文原图。部分对照图将原图缩放后并排展示，其余按图读数重绘，并加入本地仿真结果与差值。

[Zenodo 17014659](https://doi.org/10.5281/zenodo.17014659) 由 Amanuel Anteneh 发布，[Zenodo 8305509](https://doi.org/10.5281/zenodo.8305509) 由 Carlos Sánchez Muñoz 和 Enrico Rinaldi 发布。两份材料均按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。本目录提供本地预测、统计汇总和比较结果。作者代码与模型权重需从上游另行取得。
