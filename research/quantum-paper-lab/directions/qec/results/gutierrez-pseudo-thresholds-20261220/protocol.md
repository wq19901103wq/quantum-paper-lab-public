# Gutiérrez 等 Steane 码伪阈值（arXiv:1605.03604）仿真判据

## 原文模型与主指标
- 电路：完美编码 Steane $[[7,1,3]]$ 码 → 7 个物理比特各自独立经历噪声信道 → 带噪声的综合征测量与纠错（faulty EC）→ 一轮完美纠错投影回编码空间 → 逻辑单比特过程矩阵 $\chi$（4×4，基 $\{I,X,Y,Z\}/\sqrt2$）。
- 噪声模型：振幅阻尼（ADC，强度 $\gamma$）、XY 面非 Clifford $\pi/8$ 轴去极化（Pol$_{\pi/8}$C，强度 $p$）、绕 $Z$ 轴相干过转（RZC，角 $\theta$）、绕 $H=(X+Z)/\sqrt2$ 轴相干过转（RHC，角 $\theta$）。
- 近似信道（仅用于逻辑层）：Pauli twirl（PCa）、满足物理迹距离约束的诚实 Pauli（PCw）、Clifford+测量信道（CMCa/CMCw）与去极化（DC）；物理层均用精确信道求伪阈值交叉。
- 误差度量：平均保真度误差 $r=1-\langle F\rangle$、平均迹距离 $\langle D_{\rm tr}\rangle$、钻石距离 $D_\diamond$。
- 主对照：
  1. 表 II、IV、VI、VIII 物理层与逻辑层 $\chi$ 的首阶系数与幂次。
  2. 表 III、V、VII、IX 三种误差度量的首阶系数与标准差（150 个 Bloch 球面采样点或解析积分）。
  3. 表 X–XIII 一级伪阈值（如 ADC：$4.8,7.7,9.10\times10^{-4}$；RZC：$7.92,39.8,39.8\times10^{-3}$；RHC：$4.3,28.5,27.7\times10^{-3}$）及图 1–6 标度律。

## 允许偏差
- 逻辑层完美纠错极限下对角项 $\gamma^2$/$\theta^4$ 系数与原文差 $\le 2\%$（原文 150 点数值拟合），含 faulty EC 时系数差 $\le 5\%$；伪阈值数量级与排序全符，数值相对差 $\le 10\%$。
