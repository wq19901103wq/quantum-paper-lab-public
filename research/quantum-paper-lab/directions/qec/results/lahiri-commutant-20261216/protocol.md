# 精确平移交换子诊断条件

原始目标：[Lahiri v2 表 I](https://arxiv.org/pdf/2611.18504v2#page=6) 的 010101000000；物理输入：[第 21 页](https://arxiv.org/pdf/2611.18504v2#page=21)的 30 位 X 翻转；独立基：[Bravyi v2 式 (16)、表 7](https://arxiv.org/pdf/2308.07915v2)。复用 scripts/lahiri_gross_basis.py，不重新训练或搜索论文电路。

固定 [[144,12,12]] 无噪声 CSS 模型。编号 q=72b+6i+j；两块共同平移，x:+i mod12，y:+j mod6；逻辑未加撇六位后接加撇六位，字符串左端为位 0。先确认检查秩、对易、对偶和翻转，再提取物理平移在逻辑陪集上的作用。

待判定条件是 M∈GL(12,2)，MTₓ=TₓM，MTᵧ=TᵧM，Ms=t。对偶基按 M⁻ᵀ 变换。接受标准：目标十二位逐位相等，所有 GF(2) 等式精确成立，偏差为零。单纯满足线性方程但不可逆不能接受。

固定预算：144 个二元未知数、288 条交换方程、12 条向量映射方程；72 个平移单项式用于循环子模；穷举映射方程全部 4096 个解并逐一验证。无随机数、训练、后选择或按结果调整模型。确定性消元按从低位到高位选择枢轴，枚举按零空间系数整数递增；本次无可逆候选，无择优结果。

固定 Bravyi 基是本地参照，交换子诊断是本地扩展，论文没有该约束下的竞争基线。原文电路资源与故障代价不在此项重新计算。标签仍相差五位，保持标准平移的可逆换基不存在，原文作者约定仍未确定。状态维持 diagnostic-only，不升级论文复现等级。

实际复跑从本方向目录执行：

```sh
python3 -B scripts/lahiri_commutant.py --output replay/lahiri-commutant/metrics.json
python3 -B -m unittest discover -s tests -p test_lahiri_commutant.py
```

来源与适用边界详见 [科学报告](../../LAHIRI_COMMUTANT_COMPARISON.md)。结果不保存完整交换子基或 4096 个矩阵，由确定性脚本重建，只保存摘要和秩分布。
