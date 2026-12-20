# Verstraete–Dehaene–De Moor–Verschelde 四比特九类 SLOCC 分类（Phys. Rev. A 65, 052112；arXiv:quant-ph/0109033）判据

## 原文模型与主指标
- 局部幺正不变量（式 1–2）：$R=T\tilde\psi T^\dagger$，$SU(2)\otimes SU(2)\simeq SO(4)$；SLOCC 不变量 $P=\begin{pmatrix}0&R\\R^T&0\end{pmatrix}$（式 5）的复特征值 $(a,b,c,d)$ 在 $\det1$ SLOCC 下不变。
- 主对照：
  1. 定理 2 的 9 个标准族 $G_{abcd},L_{abc2},L_{a2b2},L_{ab3},L_{a4},L_{a2\,0_{3\oplus1}},L_{0_{5\oplus3}},L_{0_{7\oplus1}},L_{0_{3\oplus1}0_{3\oplus1}}$ 的规范态矢量、特征值与代表态归属（如 4 比特 W 态属 $L_{ab3}(a=b=0)$，两对 EPR 属 $G_{abcd}$，3 比特 GHZ+分离比特属 $L_{0_{3\oplus1}0_{3\oplus1}}$）。
  2. 式 (11)–(12) 七参数纠缠单调量 $M_\alpha(\psi)=|\sum_i a_i^\alpha|^{2/\alpha}$：随机生成一般 4 比特纯态，用交替 SL(2,C) 白化滤波使其变为各单比特约化密度矩阵均为 $I/2$ 的局部随机 $G_{abcd}$ 态，核对 $M_1$ 与 $M_4$ 增大（$M_2$ 的变化一并记录），并验证 3-qubit 纯态 3-tangle 的局域幺正不变性。
  3. 原文给出的具体纠缠数值：$L_{a4}(a=0)$ 态 $(|0001\rangle+|0110\rangle+|1000\rangle)/\sqrt3$ 在对 2、3 比特取偏迹后并发度为 $2/3$，$L_{ab3}(a=b=0)$ 的 $W_4$ 态任意两比特并发度为 $1/2$，3 比特 GHZ+分离比特的 3-tangle 归一化为 1。

## 允许偏差
- 9 个标准态的特征值与 SLOCC 不变性误差 $\le 10^{-10}$；最优滤波后单比特约化矩阵与 $I/2$ 最大差 $\le 10^{-8}$；代表态并发度/3-tangle 与原文差 $\le 10^{-10}$。
