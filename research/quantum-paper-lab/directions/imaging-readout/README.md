# 成像、光镊生成与读出

## 一张荧光图像里，哪些位点有原子？

![在已知位点计算荧光图像分数，用校准阈值把测试位点判为有原子或空位。](figures/occupancy-readout.svg)

亮点的位置与强度提供占据信息。图中用九个位点演示判定过程。链接中的高斯成像基线与作者光学模拟器使用不同的成像条件，对照报告分别给出两者的误检与漏检。

[算法源码](scripts/atom_detection.py) · [和原论文的对照](ATOM_DETECTION_COMPARISON.md) · [高斯基线的检测误差](results/local-atom-detection/metrics.json)

## 本方向的实现与运行

[代码目录](CODE_INDEX.md)；总仓库 checkout 内可查看[体系文档](../../docs/README.md)。

`scripts/detection_protocol.py` 共用校准/测试输入、阈值选择与 FP/FN 统计；各重建算法只负责生成分数。光场优化仍使用独立的 slmsuite 接口。

复用已有库和作者工程，已运行的任务见下方各条。[逐篇实现登记](PAPERS.md) · [早期运行记录（节选）](RESULTS.md) · [第三方来源与许可](THIRD_PARTY.md)。

- **五种传统图像检测方法**：16 张校准图、32 张测试图；阈值仅在校准集选择。 固定 PSF 非负线性拟合不是论文迭代 Gauss–Newton；输入不是论文 EMCCD 模拟器。
- **slmsuite GS / WGS**：3 种算法 × 2 种目标阵列，共 6 组相位优化。 128×128 数值演示；未实现 U-Net、相机闭环或 SLM 实验。
- **CAPS 投影与 C++ 重建**：与传统检测同一测试输入：512 位点、0 次误检/漏检。 小型合成数据、已知 PSF/位置；未做自动标定、低间距算法或论文级精度比较。
- **原子检测算法对比**：早期高斯模拟不能复现原文排序；作者光学/qCMOS 模拟器已跑 12 档曝光、1,200 测试帧，并补了 Wei 相位估计分支。完整算法排序仍未重现，Fisher 下界另列。见[原子检测对照](ATOM_DETECTION_COMPARISON.md)。

**其他报告入口**：[集成估计](ENSEMBLE_COMPARISON.md)、[FPGA 投影](FPGA_PROJECTION_COMPARISON.md)、[贝叶斯读出](BAYESIAN_READOUT_COMPARISON.md)、[模糊聚类读出](FUZZY_READOUT_COMPARISON.md)、[U-Net 光镊](UNET_TWEEZERS_COMPARISON.md)。

## 环境与运行

命令在本方向目录执行。已验证 Python 3.11、macOS ARM CPU；锁文件为该平台解析结果，CUDA 或其他平台应单独解析，不能假定完全兼容。

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
```

随后在总仓库运行下列入口，输出目录必须尚不存在：

```sh
python3 scripts/run_experiment.py imaging-detection --output directions/imaging-readout/results/local-imaging-detection
python3 scripts/run_experiment.py imaging-hologram --output directions/imaging-readout/results/local-imaging-hologram
python3 scripts/run_experiment.py imaging-projection --upstream .upstream/imaging-projection --output directions/imaging-readout/results/local-imaging-projection
```

作者 checkout 的克隆地址和精确提交见总仓库 `catalog/experiments.json`。在总仓库的 `.upstream/<实验 ID>` 克隆、checkout 指定提交；上游已跟踪文件必须保持干净。依赖与作者源码均不打包进子仓库。

投影实验还需先构建上游 C++。在总仓库执行（macOS 的 OpenMP 必须与 Python 架构一致）：

```sh
git -C .upstream/imaging-projection submodule update --init --recursive
directions/imaging-readout/.venv/bin/python directions/imaging-readout/scripts/build_projection.py --source .upstream/imaging-projection --omp-prefix /opt/homebrew/opt/libomp
```

Linux 使用有 OpenMP 的 C++ 编译器并省略 `--omp-prefix`。此分支尚未在 Linux 运行验证。构建目录 `.build/projection` 拒绝覆盖；构建失败需先检查日志。自动标定入口存在上游类型判断问题，目前直接复用其固定版内部投影生成函数；不等于自动标定已修复。

`PAPERS.md` 从总仓库目录生成。每个结果保留运行范围与未完成原因；合成数据、作者随仓数据和新运行结果分别记录。
