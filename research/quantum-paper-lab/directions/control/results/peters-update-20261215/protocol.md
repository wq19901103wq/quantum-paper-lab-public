# 冻结策略复算

在 control 目录下使用 Python 3.10.20 与作者 requirements.txt，主机 arm64，限制 BLAS 和 Torch 各一线程。先准备全新的作者副本，保留 outputs/Fig4.json 和原始数据文件。小网络四倍更新组沿用作者最终发布的图 4 权重。散粒噪声组用各自最终权重。摩擦组使用原版的验证集选中策略和滤波参数。选取、测试种子与判据见[对照表](../../PETERS_UPDATE_COMPARISON.md)。

```sh
git clone https://github.com/math2peters/deep_RL_cavity_feedback_cooling.git inputs/peters-af85637
repo="$PWD/inputs/peters-af85637"
git -C "$repo" checkout --detach af8563734883c9922476a176fb42d72713aafc60
python -m pip install -r "$repo/requirements.txt"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
(
  cd "$repo" || exit 1
  python scripts/evaluate_reward_noise.py --workers 4
  python scripts/reproduce_reward_noise.py --data outputs/reward_noise/reward_noise.npz
  python scripts/evaluate_fig4.py --controller mlp_4x --workers 2
  python scripts/evaluate_friction.py --workers 5
)
python scripts/peters_update.py --source "$repo" --outdir replay/peters
```

本次三组仿真均正常结束。对照脚本先写结果，若任一原始数组不等或汇总超差则返回 1。本机摩擦组触发该返回值，不能将整组写成通过。可单独运行下列测试。三个异常回合另在 Python 3.11.15、NumPy 1.26.4、Numba 0.59.1、Torch 2.5.1 的已有环境下检查。

```sh
python -m unittest discover -s tests -p test_peters_update.py
python scripts/peters_crossing_cases.py --source "$repo" --output replay/peters/cases.csv
```

[比较脚本](../../scripts/peters_update.py) · [重放脚本](../../scripts/peters_crossing_cases.py) · [测试](../../tests/test_peters_update.py) · [运行记录](run.json)
