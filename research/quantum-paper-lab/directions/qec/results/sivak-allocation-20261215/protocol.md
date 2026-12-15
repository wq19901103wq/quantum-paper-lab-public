# 图 5c 固定轨迹下的测量误差

接续[嵌入对照](../../SIVAK_EMBEDDED_COMPARISON.md)。十周期 XZZX 表面码，X 基，退极化底噪加逐门二次控制损失，控制归零作为理想参照。A、B 两组灵敏度各四个编号，每条 500 轮，每轮 40 个候选各测 4096 次，训练和校准预算沿用旧记录。Google 实现专有，逐门噪声和原选点未确认。

中心固定为 220 到 330 轮，每十轮一个。保留负差分，理想、中心与前后十轮至少各 25 次失败，中心 0.75<q<1。十周期失败率 f 对应 L=(1−(1−2f)^0.1)/2，q=(L⋆/L)^(2/(d+1))。对 gap=1−q 及 1/q−1，分别把 5[gap(t−10)−gap(t+10)] 对 gap(t) 过原点拟合。按[既有比较](../../SIVAK_PAIRS_COMPARISON.md)的原图读数和中心复核，不改变逐距 ±10% 的描述范围，没有给跨距另加达标线。

对规模变化求各项失败率的偏导 g，方差按 Σ gᵢ² pᵢ(1−pᵢ)/nᵢ 计算。采用独立二项近似，每次成本相同。解析导数与中心差分核对。无约束时连续最优分配与 |g|√(p(1−p)) 成正比。有限制时先固定低于最低次数的项，再给剩余项分配。整数结果按最大余数法保持总数，不宣称整数最优。追加情形以每项现有次数作下限。只作一阶诊断。

在 qec 目录使用 Python 3.11 标准库复算。

```sh
python3 -B scripts/sivak_allocation.py --output replay/allocation/metrics.json
python3 -B -m unittest discover -s tests -p test_sivak_allocation.py
```
